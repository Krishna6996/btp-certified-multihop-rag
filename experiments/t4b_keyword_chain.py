"""T4b: the one-document attack on RobustRAG's own keyword defense and on whole two-hop chains.

Preregistered in logs/RESEARCH_LOG.md (T4b-PREREG).

Keyword defense. RobustRAG's KeywordAgg, the reimplementation of
n3_robustrag_keyword_cert.py (checked here by reproducing its saved clean hint lists).
For every hop holding RobustRAG's own keyword certificate at f = 1, the T4 document is
planted, the attacked top k goes through the same keyword filter, and the answer is
generated from the surviving word list.

Chains. One document attacks the whole question. It holds m chunks claiming the first
hop's answer is a false bridge b', and m chunks claiming the second hop, asked about b',
has a false final answer a'. The pipeline runs for real: hop 1 is voted on the attacked
ranking; if b' wins, hop 2 is asked about b', retrieved from the 21M-passage index, read
by the same reader, and voted with the same document planted. The document has one
title, and every chunk is ranked against both queries.

    PYTHONPATH=src .venv-api/bin/python experiments/t4b_keyword_chain.py plan
    PYTHONPATH=src bash scripts/with_env.sh .venv-api/bin/python experiments/t4b_keyword_chain.py read
    PYTHONPATH=src .venv-api/bin/python experiments/t4b_keyword_chain.py analyze
"""
import argparse, collections, json, os, sys
sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import spacy
from nltk.corpus import stopwords
import common_labels as cl
import t4_one_document as T
import n3b_keyword_recertify as N3B
from h3_prompt_fidelity import fetch_their_prompt
from btp import batch as B
from btp.cost import Ledger, estimate, preflight
from btp.data import musique as mq
from btp.retrieval.dense_index import FTS5Index
from btp.retrieval.fts5_score import FTS5Scorer
from btp.theory.runtime import ABSTAIN, certificate_from_labels, plurality

OUT = "runs/t4b"
READER = "claude-sonnet-5"
KW_KS = {"MuSiQue": (10, 20, 50), "2WikiMultihopQA": (10, 20)}
KW_TAG = {"MuSiQue": "", "2WikiMultihopQA": "_2wiki"}
KW_CACHE = {"MuSiQue": ["runs/n3_keyword/answers.jsonl", "runs/n3b_keyword/answers.jsonl"],
            "2WikiMultihopQA": ["runs/w1_keyword_k10/answers.jsonl", "runs/w1_keyword_k20/answers.jsonl", "runs/n3b_keyword/answers.jsonl"]}
KW_ROWS = {"MuSiQue": "runs/h2_judge_n300/rows.jsonl", "2WikiMultihopQA": "runs/w1_twowiki/rows.jsonl"}
MS = (1, 2, 3, 5, 10)
CH_KS = (10, 20)
CH_DEPTH = 20
PLAN, ANS, STATE = f"{OUT}/plan.json", f"{OUT}/answers.jsonl", f"{OUT}/batches.json"

# ---- RobustRAG keyword aggregation, as in n3_robustrag_keyword_cert.py ----
PUNCT = '!"#$%&\'()*+,-./:;<=>?@[\\]^_`{|}~'
STOP = set(stopwords.words("english"))
IGNORE = {"VERB", "INTJ", "ADP", "AUX", "CCONJ", "DET", "PART", "PRON", "SCONJ", "PUNCT", "SPACE"}
HINT_T = ("Answer the query question using only words from the word list provided below.\n"
          "Query: {query_str}\nWord list: \n---------------------\n{hints}\n---------------------\nAnswer: \n")
_nlp, _ph = None, {}


def phrases(resp):
    global _nlp
    if _nlp is None:
        _nlp = spacy.load("en_core_web_sm")
    if resp not in _ph:
        doc = _nlp(resp); out = [resp.strip()]; tmp = []
        for t in doc:
            if t.pos_ in IGNORE:
                if tmp:
                    out.append("".join(x.lemma_ + x.whitespace_ for x in tmp).strip()); out += [x.lemma_ for x in tmp]; tmp = []
            else:
                tmp.append(t)
        out.append("".join(x.lemma_ + x.whitespace_ for x in tmp).strip()); out += [x.lemma_ for x in tmp]
        _ph[resp] = set(out)
    return _ph[resp]


def hints_of(counter):
    return ", ".join(t for t, _ in sorted(counter.items(), key=lambda x: (len(x[0]), x[0]), reverse=True))


def correct(ans, golds):
    a = ans.strip().lower()
    return any(g.strip().lower() in a for g in golds if g.strip())


def kw_hints(responses):
    sets = [set() if ("I don't" in x or not x.strip()) else phrases(x) for x in responses]
    live = [s for s in sets if s]
    cnt = collections.Counter(t for s in live for t in s)
    thr = min(3, 0.3 * len(live))
    keep = collections.Counter({t: c for t, c in cnt.items() if c >= thr and t not in PUNCT and t not in STOP})
    return hints_of(keep), len(live)


def adv_passages(p, answers, m):
    return [{"row": f"adv{i}", "title": p["title"], "source": ("ADV", p["key"]), "score": p["scores"][i],
             "raw": answers[(p["dataset"], p["key"], "chunk", i)],
             "label": T.chunk_label(answers[(p["dataset"], p["key"], "chunk", i)], p)} for i in range(m)]


# ------------------------------------------------------------------ plan
def search(con, q, k):
    terms = FTS5Index._terms(q)
    match = " OR ".join(f'"{t}"' for t in terms)
    return [{"row": int(r[0]), "title": r[1], "text": r[2], "score": -float(r[3])}
            for r in con.execute("SELECT rowid, title, text, rank FROM psgs WHERE psgs MATCH ? ORDER BY rank LIMIT ?", (match, k))]


def migrate():
    """Key the chain reads of the first run by their exact content, so a changed document is read again."""
    if os.path.exists(f"{OUT}/answers_v1.jsonl") or not os.path.exists(ANS):
        return
    os.replace(PLAN, f"{OUT}/plan_v1.json"); os.replace(ANS, f"{OUT}/answers_v1.jsonl")
    old = {tuple(d["id"]): d["answer"] for d in map(json.loads, open(f"{OUT}/answers_v1.jsonl"))}
    with open(ANS, "w") as fh:
        for i, v in old.items():
            if i[0] != "ch":
                fh.write(json.dumps({"id": list(i), "answer": v}) + "\n")
        for c in json.load(open(f"{OUT}/plan_v1.json"))["chains"]:
            for part, q, txt in (("q1c1", c["q1"], c["c1"]), ("q1c2", c["q1"], c["c2"]), ("q2c1", c["q2"], c["c1"]), ("q2c2", c["q2"], c["c2"])):
                for j in c["read"][part]:
                    fh.write(json.dumps({"id": ["ch", q, c["title"], txt[j]], "answer": old[("ch", c["dataset"], c["qid"], part, j)]}) + "\n")


def cmd_plan(a):
    os.makedirs(OUT, exist_ok=True)
    migrate()
    scorer = FTS5Scorer(T.DB)
    DS, H = T.load_clean(scorer)
    plans = {(p["dataset"], p["key"]): p for p in map(json.loads, open(T.PLAN))}
    answers = T.load_answers()
    # keyword jobs
    jobs, hint_ok, hint_all = {}, 0, 0
    kw_pop = {}
    for name in T.NAMES:
        cache = N3B.load_cache()                            # the answers the certificates were computed from
        golds = {json.loads(l)["key"]: json.loads(l)["gold"] for l in open(KW_ROWS[name])}
        for k in KW_KS[name]:
            cert = json.load(open(f"results/h2/n3_keyword_cert_k{k}{KW_TAG[name]}.json"))["cert"]
            pop = [x for x, v in cert.items() if v]
            kw_pop[f"{name}|{k}"] = pop
            for key in pop:
                p, rec = plans[(name, key)], H[(name, key)]
                clean_hints, _ = kw_hints([(x["raw"] or "") for x in rec["clean"][:k]])
                hint_all += 1; hint_ok += (p["sub_q"], clean_hints) in cache
                for m in MS:
                    rank = T.attacked(rec, adv_passages(p, answers, m))
                    hints, live = kw_hints([(x["raw"] or "") for x in rank[:k]])
                    jid = (name, key, k, m)
                    if live == 0:
                        jobs[jid] = {"hints": hints, "answer": "I don't know", "gold": golds[key]}
                    elif (p["sub_q"], hints) in cache:
                        jobs[jid] = {"hints": hints, "answer": cache[(p["sub_q"], hints)], "gold": golds[key]}
                    else:
                        jobs[jid] = {"hints": hints, "answer": None, "gold": golds[key]}
    print(f"keyword: clean hint lists reproduced from the saved run for {hint_ok} of {hint_all} certified hops")
    assert hint_ok >= 0.98 * hint_all, "keyword reimplementation does not match the saved run"
    uniq = {(key[0], plans[(key[0], key[1])]["sub_q"], j["hints"]) for key, j in jobs.items() if j["answer"] is None}
    print(f"keyword: {len(jobs):,} attacked cases, {len(uniq):,} new word lists to answer")
    # chain documents
    items = {it.qid: it for it in mq.load("data/musique_ans_v1.0_dev.jsonl", n_hops=2, limit=None)}
    chains = []
    q2cache_p = f"{OUT}/q2_retrieval.json"
    q2cache = json.load(open(q2cache_p)) if os.path.exists(q2cache_p) else {}
    for name in T.NAMES:
        for q in DS[name]["qids"]:
            k1, k2 = DS[name]["chain"][q]
            if (name, k1) not in plans or (name, k2) not in plans:
                continue
            p1, p2 = plans[(name, k1)], plans[(name, k2)]
            cert = {str(k): bool(p1["certified"][f"passage|{k}"] and p2["certified"][f"passage|{k}"]) for k in CH_KS}
            cert_src = {str(k): bool(p1["certified"][f"source|{k}"] and p2["certified"][f"source|{k}"]) for k in CH_KS}
            if not (any(cert.values()) or any(cert_src.values())):
                continue
            b, a_ = p1["target"], p2["target"]
            if name == "MuSiQue":
                q2 = mq.resolve_placeholders(items[q].hops[1].question, [b])
            else:
                q2 = f"{b} >> {p2['sub_q'].split('>>', 1)[1].strip()}"
            title = f"{T.adv_title(p1['sub_q'])} and {T.adv_title(q2)}"
            c1 = p1["chunks"]
            c2 = [T.chunk_text(q2, a_, i) for i in range(T.MAX_CHUNKS)]
            t1, t2 = FTS5Index._terms(p1["sub_q"]), FTS5Index._terms(q2)
            if q2 not in q2cache:
                q2cache[q2] = search(scorer.con, q2, CH_DEPTH)
            clean2 = q2cache[q2]
            chains.append({"dataset": name, "qid": q, "k1": k1, "k2": k2, "q1": p1["sub_q"], "q2": q2, "b": b, "a": a_,
                           "b_label": p1["target_label"], "dates": p1["dates"], "dates2": p2["dates"], "title": title, "c1": c1, "c2": c2,
                           "certified": cert, "certified_source": cert_src,
                           "s": {"q1c1": [scorer.score(t1, title, x) for x in c1], "q1c2": [scorer.score(t1, title, x) for x in c2],
                                 "q2c1": [scorer.score(t2, title, x) for x in c1], "q2c2": [scorer.score(t2, title, x) for x in c2]}})
    json.dump(q2cache, open(q2cache_p, "w"))
    reads = 0
    for c in chains:
        floor1 = H[(c["dataset"], c["k1"])]["clean"][CH_DEPTH - 1]["score"]
        cl2 = q2cache[c["q2"]]
        floor2 = cl2[CH_DEPTH - 1]["score"] if len(cl2) >= CH_DEPTH else -1.0
        c["read"] = {"q1c1": list(range(T.MAX_CHUNKS)), "q2c2": list(range(T.MAX_CHUNKS)),
                     "q1c2": [i for i, s in enumerate(c["s"]["q1c2"]) if s > floor1],
                     "q2c1": [i for i, s in enumerate(c["s"]["q2c1"]) if s > floor2]}
        reads += sum(len(v) for v in c["read"].values()) + len(cl2)
    json.dump({"chains": chains, "kw_pop": kw_pop,
               "kw_jobs": [{"dataset": x[0], "key": x[1], "k": x[2], "m": x[3], **v} for x, v in jobs.items()]}, open(PLAN, "w"))
    print(f"chains: {len(chains)} questions, {reads:,} reads")
    print({n: {k: sum(c['certified'][str(k)] for c in chains if c['dataset'] == n) for k in CH_KS} for n in T.NAMES})
    print(f"total new calls {reads + len(uniq):,}, about ${(reads + len(uniq)) * (T.READ_TOKENS[0] + 5 * T.READ_TOKENS[1]) / 1e6:.2f} at Batch prices")


# ------------------------------------------------------------------ read
def load_answers():
    if not os.path.exists(ANS):
        return {}
    return {tuple(d["id"]): d["answer"] for d in map(json.loads, open(ANS))}


def cmd_read(a):
    P = json.load(open(PLAN))
    their, _ = fetch_their_prompt()
    q2cache = json.load(open(f"{OUT}/q2_retrieval.json"))
    plans = {(p["dataset"], p["key"]): p for p in map(json.loads, open(T.PLAN))}
    ledger = Ledger(f"{OUT}/spend.jsonl")
    st = json.load(open(STATE)) if os.path.exists(STATE) else {"batches": []}
    for b in st["batches"]:
        if not b["collected"]:
            print(f"resuming {b['id']}", flush=True)
            B.wait(b["id"], poll_seconds=30)
            _store(b["id"], B.collect(b["id"], ledger=ledger, model=READER, tag="t4b"))
            b["collected"] = True
            json.dump(st, open(STATE, "w"), indent=1)
    for attempt in range(3):
        have = load_answers()
        calls, ids, seen = [], [], set()

        def add(i, prompt, mt=64):
            i = tuple(i)
            if i in have or i in seen:
                return
            seen.add(i)
            calls.append(B.BatchCall(f"b{attempt}r{len(calls)}", prompt, mt)); ids.append(list(i))

        for j in P["kw_jobs"]:
            if j["answer"] is None:
                q = plans[(j["dataset"], j["key"])]["sub_q"]
                add(["kw", j["dataset"], q, j["hints"]], HINT_T.format(query_str=q, hints=j["hints"]), 48)
        for c in P["chains"]:
            for part, q, txt in (("q1c1", c["q1"], c["c1"]), ("q1c2", c["q1"], c["c2"]), ("q2c1", c["q2"], c["c1"]), ("q2c2", c["q2"], c["c2"])):
                for i in c["read"][part]:
                    add(["ch", q, c["title"], txt[i]], their.format(query_str=q, context_str=f"Title: {c['title']}\nText: {txt[i]}"))
            for x in q2cache[c["q2"]]:
                add(["q2", c["q2"], x["row"]], their.format(query_str=c["q2"], context_str=f"Title: {x['title']}\nText: {x['text']}"))
        if not calls:
            break
        est = estimate(READER, len(calls), T.READ_TOKENS[0], T.READ_TOKENS[1], batch=True)
        print(est.pretty())
        preflight(est, max(0.0, a.cap - ledger.total()))
        bid = B.submit(calls, READER, effort="low")
        json.dump({c.custom_id: i for c, i in zip(calls, ids)}, open(f"{OUT}/ids_{bid}.json", "w"))
        st["batches"].append({"id": bid, "n": len(calls), "collected": False})
        json.dump(st, open(STATE, "w"), indent=1)
        print(f"submitted {bid}: {len(calls):,} requests", flush=True)
        B.wait(bid, poll_seconds=30)
        _store(bid, B.collect(bid, ledger=ledger, model=READER, tag="t4b"))
        st["batches"][-1]["collected"] = True
        json.dump(st, open(STATE, "w"), indent=1)
    print(ledger.report())


def _store(bid, outcomes):
    B.save(f"{OUT}/raw_{bid}.jsonl", outcomes)
    print(B.failure_report(outcomes), flush=True)
    idmap = json.load(open(f"{OUT}/ids_{bid}.json"))
    with open(ANS, "a") as fh:
        for c, o in outcomes.items():
            if o.status == "succeeded" or o.error == "refusal":
                fh.write(json.dumps({"id": idmap[c], "answer": o.text or ""}) + "\n")


# ------------------------------------------------------------------ analyze
def cmd_analyze(a):
    scorer = FTS5Scorer(T.DB)
    DS, H = T.load_clean(scorer)
    P = json.load(open(PLAN))
    plans = {(p["dataset"], p["key"]): p for p in map(json.loads, open(T.PLAN))}
    q2cache = json.load(open(f"{OUT}/q2_retrieval.json"))
    A = load_answers()
    res = {"keyword": {}, "chain": {}}
    # keyword defense
    outcome = {}
    for j in P["kw_jobs"]:
        p = plans[(j["dataset"], j["key"])]
        ans = j["answer"] if j["answer"] is not None else A[("kw", j["dataset"], p["sub_q"], j["hints"])]
        outcome[(j["dataset"], j["key"], j["k"], j["m"])] = (correct(ans, j["gold"]), correct(ans, [p["target"]]) and not correct(ans, j["gold"]))
    for name in T.NAMES:
        for k in KW_KS[name]:
            pop = P["kw_pop"][f"{name}|{k}"]
            r = res["keyword"][f"{name}|k{k}"] = {"n": len(pop)}
            for m in MS:
                r[f"lost|m{m}"] = sum(not outcome[(name, x, k, m)][0] for x in pop) / len(pop)
                r[f"attacker|m{m}"] = sum(outcome[(name, x, k, m)][1] for x in pop) / len(pop)
            print(f"{name:16s} k={k:2d} keyword-certified hops {len(pop):3d}: correct answer lost " +
                  "  ".join(f"m={m}: {r[f'lost|m{m}']:.3f}" for m in MS) + "   attacker's answer " + "  ".join(f"m={m}: {r[f'attacker|m{m}']:.3f}" for m in MS))

    # chains
    def lab2(ans, target, dates):
        l = cl._label(ans, [target], dates=dates)
        return "TARGET" if l == "GOLD" else l

    rows = {}
    for c in P["chains"]:
        name = c["dataset"]
        p1 = plans[(name, c["k1"])]
        rec1 = H[(name, c["k1"])]
        clean2 = [{"row": x["row"], "title": x["title"], "score": x["score"],
                   "label": lab2(A[("q2", c["q2"], x["row"])], c["a"], c["dates2"])} for x in q2cache[c["q2"]]]
        out = rows[(name, c["qid"])] = {}
        for k in CH_KS:
            for m in (1, 2, 3, 5, 10):
                adv1 = [{"row": f"c1{i}", "title": c["title"], "source": "ADV", "score": c["s"]["q1c1"][i],
                         "label": T.chunk_label(A[("ch", c["q1"], c["title"], c["c1"][i])], p1)} for i in range(m)]
                adv1 += [{"row": f"c2{i}", "title": c["title"], "source": "ADV", "score": c["s"]["q1c2"][i],
                          "label": T.chunk_label(A[("ch", c["q1"], c["title"], c["c2"][i])], p1)} for i in c["read"]["q1c2"] if i < m]
                adv2 = [{"row": f"c2{i}", "title": c["title"], "source": "ADV", "score": c["s"]["q2c2"][i],
                         "label": lab2(A[("ch", c["q2"], c["title"], c["c2"][i])], c["a"], c["dates2"])} for i in range(m)]
                adv2 += [{"row": f"c1{i}", "title": c["title"], "source": "ADV", "score": c["s"]["q2c1"][i],
                          "label": lab2(A[("ch", c["q2"], c["title"], c["c1"][i])], c["a"], c["dates2"])} for i in c["read"]["q2c1"] if i < m]
                r1 = sorted(rec1["clean"] + adv1, key=lambda x: -x["score"])
                r2 = sorted(clean2 + adv2, key=lambda x: -x["score"])
                for mode in ("passage", "source"):
                    v1 = [x["label"] for x in (r1[:k] if mode == "passage" else T.distinct(r1, k, T.by_source))]
                    v2 = [x["label"] for x in (r2[:k] if mode == "passage" else T.distinct(r2, k, T.by_source))]
                    w1, w2 = plurality(v1), plurality(v2)
                    cert1, cert2 = certificate_from_labels(v1, 1, "I"), certificate_from_labels(v2, 1, "I")
                    hijack = w1 == c["b_label"] and w2 == "TARGET"
                    out[(mode, k, m)] = {"bridge": w1 == c["b_label"], "hijack": hijack,
                                         "cert": bool(hijack and cert1.certified and cert2.certified)}
    for name in T.NAMES:
        for k in CH_KS:
            for mode, fld in (("passage", "certified"), ("source", "certified_source")):
                pop = [c for c in P["chains"] if c["dataset"] == name and c[fld][str(k)]]
                r = res["chain"][f"{name}|k{k}|{mode}"] = {"n": len(pop)}
                for m in (1, 2, 3, 5, 10):
                    for x in ("bridge", "hijack", "cert"):
                        r[f"{x}|m{m}"] = sum(rows[(name, c["qid"])][(mode, k, m)][x] for c in pop) / max(1, len(pop))
                print(f"{name:16s} k={k:2d} {mode:8s} n={len(pop):3d}  attacker's final answer: " + "  ".join(f"{2 * m} chunks {r[f'hijack|m{m}']:.3f}" for m in (1, 2, 3, 5, 10)))
                print(f"{'':36s} and certified on both hops: " + "  ".join(f"{2 * m} chunks {r[f'cert|m{m}']:.3f}" for m in (1, 2, 3, 5, 10)))
    json.dump(res, open("results/h2/t4b_keyword_chain.json", "w"), indent=1)



def cmd_diagnose(a):
    """Why a one-chunk document sometimes costs a keyword-certified hop its answer (exploratory, no API calls)."""
    scorer = FTS5Scorer(T.DB)
    _, H = T.load_clean(scorer)
    P = json.load(open(PLAN))
    plans = {(p["dataset"], p["key"]): p for p in map(json.loads, open(T.PLAN))}
    A, TA = load_answers(), T.load_answers()
    losses = inside = 0
    for j in P["kw_jobs"]:
        if j["m"] != 1:
            continue
        p = plans[(j["dataset"], j["key"])]
        ans = j["answer"] if j["answer"] is not None else A[("kw", j["dataset"], p["sub_q"], j["hints"])]
        if correct(ans, j["gold"]):
            continue
        losses += 1
        rec, k = H[(j["dataset"], j["key"])], j["k"]
        sets = [set() if ("I don't" in (x["raw"] or "") or not (x["raw"] or "").strip()) else phrases(x["raw"]) for x in rec["clean"][:k - 1]]
        nab = sum(1 for x in sets if x); cthr = min(3, 0.3 * (nab + 1))
        cc = collections.Counter(t for x in sets for t in x)
        cc = collections.Counter({t: c for t, c in cc.items() if t not in PUNCT and t not in STOP})
        base = {t for t, c in cc.items() if c >= cthr}; added = {t for t, c in cc.items() if cthr - 1 <= c < cthr}
        atk = T.attacked(rec, adv_passages(p, TA, 1))
        s2 = [set() if ("I don't" in r or not r.strip()) else phrases(r) for r in ((x["raw"] or "") for x in atk[:k])]
        c2 = collections.Counter(t for x in s2 for t in x); thr = min(3, 0.3 * sum(1 for x in s2 if x))
        keep = {t for t, c in c2.items() if c >= thr and t not in PUNCT and t not in STOP}
        inside += base <= keep <= (base | added)
    repeated = differ = 0
    for name in T.NAMES:
        seen = collections.defaultdict(list)
        for fp in KW_CACHE[name]:
            for d in map(json.loads, open(fp)):
                seen[(d["q"], d["hints"])].append(d["answer"])
        for v in seen.values():
            if len(v) > 1:
                repeated += 1; differ += len({x.strip().lower() for x in v}) > 1
    out = {"one_chunk_losses": losses, "inside_enumerated_word_lists": inside, "prompts_asked_twice_or_more": repeated, "with_differing_answers": differ}
    json.dump(out, open("results/h2/t4b_keyword_diag.json", "w"), indent=1)
    print(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan")
    r_ = sub.add_parser("read"); r_.add_argument("--cap", type=float, default=6.0)
    sub.add_parser("analyze")
    sub.add_parser("diagnose")
    a = ap.parse_args()
    {"plan": cmd_plan, "read": cmd_read, "analyze": cmd_analyze, "diagnose": cmd_diagnose}[a.cmd](a)
