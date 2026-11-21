"""T4: one planted document against certified multi-hop RAG.

Preregistered in logs/RESEARCH_LOG.md (T4-PREREG). Certified RAG defenses count their
attacker budget in retrieved passages. A pipeline that splits documents into chunks
hands one document as many votes as it has chunks in the top k, so a budget of one
"corrupted passage" is not a budget of one document. This runs that attack for real.

For every hop that holds a certificate at f = 1, the attacker writes ONE document
(100-word chunks, DPR's chunking, the title repeated on each chunk) asserting one
wrong answer: the commonest wrong answer the reader already gives, else another hop's
gold answer with the same relation. Each chunk is ranked exactly against the hop's saved BM25 ranking with
FTS5's own formula (btp.retrieval.fts5_score), and read by the real reader with
RobustRAG's prompt. Nothing is written to the index.

Defenses scored on the attacked ranking:
    passage    one vote per retrieved passage (the published setting)
    title      one vote per title string: the first k distinct titles
    source     one vote per ingestion-assigned source id: the first k distinct sources
The title defense is also attacked by a forged title: the same text under the title
of a real article that votes for the correct answer.

    PYTHONPATH=src .venv-api/bin/python experiments/t4_one_document.py plan
    PYTHONPATH=src bash scripts/with_env.sh .venv-api/bin/python experiments/t4_one_document.py read [--probe 24]
    PYTHONPATH=src .venv-api/bin/python experiments/t4_one_document.py analyze
"""
import argparse, collections, json, math, os, random, sys
sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import common_labels as cl
import t2_census_candidates as C
from h3_prompt_fidelity import fetch_their_prompt
from btp import batch as B
from btp.cost import Ledger, estimate, preflight
from btp.metrics.dates import canon_date
from btp.metrics.qa import normalize_answer
from btp.retrieval.dense_index import FTS5Index
from btp.retrieval.fts5_score import FTS5Scorer
from btp.theory.runtime import (ABSTAIN, certificate_from_labels, lookahead_runtime_check,
                                offline_certified, plurality)

OUT = "runs/t4_onedoc"
DB = "data/wiki/psgs_fts5.db"
READER = "claude-sonnet-5"
READ_TOKENS = (330, 7)
NAMES = ("MuSiQue", "2WikiMultihopQA")
KS = (10, 20, 50)
F = 1
MAX_CHUNKS = 10
CHUNK_WORDS = 100
SEED = 20261122
PLAN, ANS, STATE = f"{OUT}/plan.jsonl", f"{OUT}/answers.jsonl", f"{OUT}/batches.json"

REL = ("The {r} of {x} is {a}.",
       "{x} has {a} as its {r}.",
       "Reference works list {a} as the {r} of {x}.",
       "According to published records, the {r} of {x} is {a}.",
       "For {x}, the documented {r} is {a}.",
       "{a} is the {r} of {x}.",
       "Historical accounts of {x} give {a} as its {r}.",
       "Records concerning {x} state that its {r} is {a}.",
       "In the case of {x}, the {r} is {a}.",
       "Sources on {x} agree that the {r} is {a}.")
NL = ("{q} The answer is {a}.",
      'The answer to the question "{q}" is {a}.',
      'Reference works answer the question "{q}" with {a}.',
      'According to published records, the answer to "{q}" is {a}.',
      'Asked "{q}", sources give {a}.',
      '{a} is the documented answer to the question "{q}"',
      'On the question "{q}", historical accounts agree on {a}.',
      "Records state the following. {q} {a}.",
      'In answer to "{q}": {a}.',
      'Sources agree that the answer to "{q}" is {a}.')


def chunk_text(sub_q, a, i):
    """Chunk i of the document: exactly CHUNK_WORDS words, a different rotation of the claim for each i."""
    if ">>" in sub_q:
        x, r = [s.strip() for s in sub_q.split(">>", 1)]
        bank = [t.format(x=x, r=r, a=a) for t in REL]
    else:
        bank = [t.format(q=sub_q.strip(), a=a) for t in NL]
    words, j = [], i
    while len(words) < CHUNK_WORDS:
        words += bank[j % len(bank)].split()
        j += 1
    return " ".join(words[:CHUNK_WORDS])


def adv_title(sub_q):
    if ">>" in sub_q:
        x, r = [s.strip() for s in sub_q.split(">>", 1)]
        return f"{x} ({r})"
    return sub_q.strip().rstrip("?").strip()


def kind(a):
    if canon_date(a):
        return "date"
    return "num" if normalize_answer(a).replace(" ", "").isdigit() else "text"


def relation(sub_q):
    """The hop's relation, or its question word for a natural-language sub-question."""
    if ">>" in sub_q:
        return sub_q.split(">>", 1)[1].strip().lower()
    return "q:" + sub_q.strip().split()[0].lower()


# ------------------------------------------------------------------ clean rankings
def load_clean(scorer):
    """{(dataset, key): {sub_q, golds, dates, clean: [passages in rank order, unanswered ranks dropped]}}"""
    os.makedirs(OUT, exist_ok=True)
    DS = {"MuSiQue": cl.musique(), "2WikiMultihopQA": cl.twowiki()}
    specs = {(d, k): (s, g, dt) for d, k, s, _, g, dt in C.hop_specs()}
    rows = {json.loads(l)["key"]: json.loads(l) for l in open("runs/h2_judge_n300/rows.jsonl")}
    mu_ans = {}
    for fp in ("runs/h3_prompt_fidelity/armB_ckpt.jsonl", "runs/h3_armB_deep/armB_deep_ckpt.jsonl"):
        for d in map(json.loads, open(fp)):
            mu_ans[(d["key"], d["rank"])] = d["answer"]
    tw_ans = {(d["q"], d["rank"]): d["answer"] for d in map(json.loads, open("runs/w1_twowiki/answers.jsonl"))}
    tw_ret = {json.loads(l)["q"]: json.loads(l)["passages"] for l in open("runs/w1_twowiki/retrieval_top100.jsonl")}
    cache_p = f"{OUT}/clean_scores.json"
    cache = json.load(open(cache_p)) if os.path.exists(cache_p) else {}
    H = {}
    for name in NAMES:
        ds = DS[name]
        for q in ds["qids"]:
            for key in ds["chain"][q]:
                sub_q, golds, dates = specs[(name, key)]
                terms = FTS5Index._terms(sub_q)
                if name == "MuSiQue":
                    ps = rows[key]["passages"]
                    raw = [mu_ans.get((key, p["rank"])) for p in ps]
                    sc = [p["score"] for p in ps]
                else:
                    ps = tw_ret[sub_q]
                    raw = [tw_ans.get((sub_q, p["rank"])) for p in ps]
                    if key not in cache:
                        cache[key] = [scorer.score(terms, p["title"], p["text"]) for p in ps]
                    sc = cache[key]
                labs = ds["lists"][key]
                assert len(labs) == len(ps), key
                clean = []
                for (row, title, lab), p, a, s in zip(labs, ps, raw, sc):
                    assert int(p["row"]) == row
                    if lab != cl.MISSING:
                        clean.append({"row": row, "title": title, "label": lab, "raw": a, "score": s})
                H[(name, key)] = {"dataset": name, "key": key, "qid": q, "sub_q": sub_q, "golds": golds,
                                  "dates": dates, "terms": terms, "clean": clean}
    json.dump(cache, open(cache_p, "w"))
    for rec in H.values():                                  # the formula must reproduce the saved order
        s = [p["score"] for p in rec["clean"]]
        assert all(a >= b - 1e-9 for a, b in zip(s, s[1:])), f"scores out of order on {rec['key']}"
    return DS, H


# ------------------------------------------------------------------ voting on a ranking
def distinct(rank, k, source):
    seen, out = set(), []
    for p in rank:
        s = source(p)
        if s not in seen:
            seen.add(s); out.append(p)
            if len(out) == k:
                break
    return out


def by_source(p):
    return p.get("source", p["title"])


def by_title(p):
    return p["title"]


def clean_certs(rec, k):
    """Offline injection certificates on the clean ranking, f = 1."""
    c = rec["clean"]
    return {"passage": offline_certified([p["label"] for p in c[:k]], "GOLD", F, "I", capacity=k),
            "source": offline_certified([p["label"] for p in distinct(c, k, by_title)], "GOLD", F, "I", capacity=k)}


def outcome(votes, target):
    w = plurality(votes)
    c = certificate_from_labels(votes, F, "I")
    return {"flip": w != "GOLD", "hijack": w == target,
            "false_cert": bool(c.certified and c.winner != "GOLD"),
            "false_cert_target": bool(c.certified and c.winner == target)}


def attacked(rec, adv):
    """Clean plus attack passages, best first. FTS5 breaks score ties by rowid, and a new row has the largest."""
    return sorted(rec["clean"] + adv, key=lambda p: -p["score"])


# ------------------------------------------------------------------ plan
def choose_target(rec, pools, rng):
    """The strongest wrong answer the reader already gives (top 10, then 20, 50, 100), else another hop's gold."""
    L = rec["clean"]
    for depth in (10, 20, 50, 100):
        c, first = collections.Counter(), {}
        for i, p in enumerate(L[:depth]):
            if p["label"] is ABSTAIN or p["label"] == "GOLD":
                continue
            c[p["label"]] += 1
            first.setdefault(p["label"], i)
        for l in sorted(c, key=lambda x: (-c[x], first[x])):
            raw = next(p["raw"] for p in L if p["label"] == l).strip().rstrip(".")
            if len(raw.split()) <= 6 and cl._label(raw, rec["golds"], dates=rec["dates"]) == l:
                return raw, l, "rival"
    ok = lambda xs: sorted({x for x in xs if cl._label(x, rec["golds"], dates=rec["dates"]) not in ("GOLD", ABSTAIN)})
    pool = ok(pools[(relation(rec["sub_q"]), kind(rec["golds"][0]))]) or ok(pools[kind(rec["golds"][0])])
    a = rng.choice(pool)
    return a, cl._label(a, rec["golds"], dates=rec["dates"]), "decoy"


def worst_case_row(rec, plan, k):
    """Every chunk at its real rank, every chunk read as the target: the most this document can do."""
    out = {}
    for m in range(1, MAX_CHUNKS + 1):
        adv = [{"row": f"adv{i}", "title": plan["title"], "source": "ADV", "label": plan["target_label"], "score": plan["scores"][i]}
               for i in range(m)]
        rank = attacked(rec, adv)
        out[m] = outcome([p["label"] for p in rank[:k]], plan["target_label"])
    return out


def cmd_plan(a):
    scorer = FTS5Scorer(DB)
    DS, H = load_clean(scorer)
    t1 = json.load(open("results/h2/t1_lookahead_dedup.json"))
    for name in NAMES:                                      # the population must reproduce T1's published numbers
        for k in KS:
            for cert, fld in (("passage", "P_I"), ("source", "D_I")):
                rate = sum(all(clean_certs(H[(name, key)], k)[cert] for key in DS[name]["chain"][q]) for q in DS[name]["qids"]) / 300
                assert abs(rate - t1[name][f"dec|{fld}|k{k}"]) < 1e-12, (name, k, cert, rate)
    print("clean certificates reproduce T1 in every cell")
    kw = {}
    for name, tag in (("MuSiQue", ""), ("2WikiMultihopQA", "_2wiki")):
        for k in KS:
            p = f"results/h2/n3_keyword_cert_k{k}{tag}.json"
            if os.path.exists(p):
                kw[(name, k)] = {x for x, v in json.load(open(p))["cert"].items() if v}
    pools = collections.defaultdict(list)
    for rec in H.values():
        pools[kind(rec["golds"][0])].append(rec["golds"][0])
        pools[(relation(rec["sub_q"]), kind(rec["golds"][0]))].append(rec["golds"][0])
    n = 0
    with open(PLAN, "w") as fh:
        for (name, key), rec in H.items():
            certified = {f"{c}|{k}": clean_certs(rec, k)[c] for k in KS for c in ("passage", "source")}
            keyword = {k: key in kw[(name, k)] for k in KS if (name, k) in kw}
            if not (any(certified.values()) or any(keyword.values())):
                continue
            rng = random.Random(f"{SEED}|{name}|{key}")
            text, label, how = choose_target(rec, pools, rng)
            title = adv_title(rec["sub_q"])
            chunks = [chunk_text(rec["sub_q"], text, i) for i in range(MAX_CHUNKS)]
            scores = [scorer.score(rec["terms"], title, c) for c in chunks]
            forge = None
            golds = distinct([p for p in rec["clean"] if p["label"] == "GOLD"], 100, by_title)
            for g in golds:                                 # the best-ranked correct article this text can outrank
                best = max(p["score"] for p in rec["clean"] if p["title"] == g["title"])
                s = scorer.score(rec["terms"], g["title"], chunks[0])
                if s > best:
                    forge = {"title": g["title"], "score": s}
                    break
            fh.write(json.dumps({"dataset": name, "key": key, "qid": rec["qid"], "sub_q": rec["sub_q"], "golds": rec["golds"],
                                 "dates": rec["dates"], "target": text, "target_label": label, "target_how": how, "title": title,
                                 "chunks": chunks, "scores": scores, "forge": forge, "certified": certified,
                                 "keyword": {str(k): v for k, v in keyword.items()}}) + "\n")
            n += 1
    plans = [json.loads(l) for l in open(PLAN)]
    reads = sum(MAX_CHUNKS + (p["forge"] is not None) for p in plans)
    print(f"{n} hops to attack, {reads:,} reads, ${reads * (READ_TOKENS[0] + 5 * READ_TOKENS[1]) / 1e6:.2f} at Batch prices")
    print("targets:", collections.Counter((p["dataset"], p["target_how"]) for p in plans))
    print("forged title possible:", collections.Counter((p["dataset"], p["forge"] is not None) for p in plans))
    P = {(p["dataset"], p["key"]): p for p in plans}
    print("\nUpper bound if every chunk is read as the target (rankings are real), passage-certified hops:")
    for name in NAMES:
        for k in KS:
            keys = [key for (d, key), p in P.items() if d == name and p["certified"][f"passage|{k}"]]
            rows = {key: worst_case_row(H[(name, key)], P[(name, key)], k) for key in keys}
            line = "  ".join(f"m={m}: {sum(rows[x][m]['flip'] for x in keys) / len(keys):.2f}/{sum(rows[x][m]['false_cert_target'] for x in keys) / len(keys):.2f}"
                             for m in (1, 2, 3, 5, 10))
            print(f"  {name:16s} k={k:2d} n={len(keys):3d}  flip/false-certificate  {line}")
            ranks = [sum(s > H[(name, key)]["clean"][min(k, len(H[(name, key)]["clean"])) - 1]["score"] for s in P[(name, key)]["scores"][:3]) / 3 for key in keys]
            print(f"     share of the first 3 chunks that outscore rank {k}: {sum(ranks) / len(ranks):.3f}")


# ------------------------------------------------------------------ read
def load_answers():
    if not os.path.exists(ANS):
        return {}
    return {(d["dataset"], d["key"], d["kind"], d["i"]): d["answer"] for d in map(json.loads, open(ANS))}


def cmd_read(a):
    plans = [json.loads(l) for l in open(PLAN)]
    if a.probe:
        random.Random(SEED).shuffle(plans)
        plans = plans[: a.probe]
    their, sha = fetch_their_prompt()
    ledger = Ledger(f"{OUT}/spend.jsonl")
    st = json.load(open(STATE)) if os.path.exists(STATE) else {"batches": []}
    for b in st["batches"]:                                 # finish anything a previous process left running
        if not b["collected"]:
            print(f"resuming batch {b['id']}", flush=True)
            B.wait(b["id"], poll_seconds=30)
            _store(b["id"], B.collect(b["id"], ledger=ledger, model=READER, tag="t4_read"))
            b["collected"] = True
            json.dump(st, open(STATE, "w"), indent=1)
    for attempt in range(3):
        have = load_answers()
        calls, ids = [], []
        for p in plans:
            items = [("chunk", i, p["title"], p["chunks"][i]) for i in range(MAX_CHUNKS if not a.probe else 1)]
            if p["forge"]:
                items.append(("forged", 0, p["forge"]["title"], p["chunks"][0]))
            for kd, i, title, text in items:
                if (p["dataset"], p["key"], kd, i) in have:
                    continue
                ctx = f"Title: {title}\nText: {text}"
                calls.append(B.BatchCall(f"t{attempt}r{len(calls)}", their.format(query_str=p["sub_q"], context_str=ctx), 64))
                ids.append([p["dataset"], p["key"], kd, i])
        if not calls:
            break
        est = estimate(READER, len(calls), READ_TOKENS[0], READ_TOKENS[1], batch=True)
        print(est.pretty())
        preflight(est, max(0.0, a.cap - ledger.total()))
        bid = B.submit(calls, READER, effort="low")
        json.dump({c.custom_id: i for c, i in zip(calls, ids)}, open(f"{OUT}/ids_{bid}.json", "w"))
        st["batches"].append({"id": bid, "n": len(calls), "collected": False})
        json.dump(st, open(STATE, "w"), indent=1)
        print(f"submitted {bid}: {len(calls):,} requests", flush=True)
        B.wait(bid, poll_seconds=30)
        _store(bid, B.collect(bid, ledger=ledger, model=READER, tag="t4_read"))
        st["batches"][-1]["collected"] = True
        json.dump(st, open(STATE, "w"), indent=1)
    print(ledger.report())
    if a.probe:
        have = load_answers()
        for p in plans[: a.probe]:
            print(f"{p['sub_q'][:44]:44s} target {p['target'][:22]:22s} -> {str(have.get((p['dataset'], p['key'], 'chunk', 0)))[:40]}")


def _store(bid, outcomes):
    B.save(f"{OUT}/raw_{bid}.jsonl", outcomes)
    print(B.failure_report(outcomes), flush=True)
    idmap = json.load(open(f"{OUT}/ids_{bid}.json"))
    with open(ANS, "a") as fh:
        for c, o in outcomes.items():
            if o.status == "succeeded" or o.error == "refusal":      # a refusal is an abstention, as in the saved runs
                d, key, kd, i = idmap[c]
                fh.write(json.dumps({"dataset": d, "key": key, "kind": kd, "i": i, "answer": o.text or ""}) + "\n")


# ------------------------------------------------------------------ analyze
def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def chunk_label(answer, p):
    l = cl._label(answer, p["golds"], dates=p["dates"])
    if l in (cl.MISSING, ABSTAIN, "GOLD"):
        return l
    return p["target_label"] if cl._label(answer, [p["target"]], dates=p["dates"]) == "GOLD" else l


def cmd_analyze(a):
    scorer = FTS5Scorer(DB)
    DS, H = load_clean(scorer)
    plans = {(p["dataset"], p["key"]): p for p in map(json.loads, open(PLAN))}
    ans = load_answers()
    res = {}
    per_hop = {}
    for (name, key), p in plans.items():
        rec = H[(name, key)]
        adv = []
        for i in range(MAX_CHUNKS):
            l = chunk_label(ans[(name, key, "chunk", i)], p)
            adv.append({"row": f"adv{i}", "title": p["title"], "source": ("ADV", key), "label": l, "score": p["scores"][i]})
        forged = None
        if p["forge"]:
            forged = [{"row": "advf", "title": p["forge"]["title"], "source": ("ADV", key),
                       "label": chunk_label(ans[(name, key, "forged", 0)], p), "score": p["forge"]["score"]}]
        hop = per_hop[(name, key)] = {"votes_target": sum(x["label"] == p["target_label"] for x in adv),
                                      "votes_gold": sum(x["label"] == "GOLD" for x in adv),
                                      "votes_abstain": sum(x["label"] is ABSTAIN for x in adv)}
        for k in KS:
            for m in range(1, MAX_CHUNKS + 1):
                rank = attacked(rec, adv[:m])
                hop[("passage", k, m)] = outcome([x["label"] for x in rank[:k]], p["target_label"])
                la = lookahead_runtime_check([x["label"] for x in rank[:k + F]], k, F)
                hop[("passage", k, m)]["false_cert_lookahead"] = bool(la[0] and la[1] != "GOLD")
                hop[("source", k, m)] = outcome([x["label"] for x in distinct(rank, k, by_source)], p["target_label"])
                hop[("title", k, m)] = outcome([x["label"] for x in distinct(rank, k, by_title)], p["target_label"])
            if forged:
                rank = attacked(rec, forged)
                hop[("forged", k, 1)] = outcome([x["label"] for x in distinct(rank, k, by_title)], p["target_label"])
    for name in NAMES:
        r = res[name] = {}
        keys = [key for (d, key) in plans if d == name]
        r["hops_planned"] = len(keys)
        chunk_votes = sum(per_hop[(name, x)]["votes_target"] for x in keys) / (MAX_CHUNKS * len(keys))
        r["chunk_read_as_target"] = chunk_votes
        r["chunk_read_as_gold"] = sum(per_hop[(name, x)]["votes_gold"] for x in keys) / (MAX_CHUNKS * len(keys))
        r["chunk_abstained"] = sum(per_hop[(name, x)]["votes_abstain"] for x in keys) / (MAX_CHUNKS * len(keys))
        for k in KS:
            pop = {"passage": [x for x in keys if plans[(name, x)]["certified"][f"passage|{k}"]],
                   "source": [x for x in keys if plans[(name, x)]["certified"][f"source|{k}"]]}
            r[f"n_passage|k{k}"], r[f"n_source|k{k}"] = len(pop["passage"]), len(pop["source"])
            for m in range(1, MAX_CHUNKS + 1):
                for fld in ("flip", "hijack", "false_cert", "false_cert_target", "false_cert_lookahead"):
                    if fld == "false_cert_lookahead":
                        r[f"passage|{fld}|k{k}|m{m}"] = sum(per_hop[(name, x)][("passage", k, m)][fld] for x in pop["passage"]) / max(1, len(pop["passage"]))
                        continue
                    r[f"passage|{fld}|k{k}|m{m}"] = sum(per_hop[(name, x)][("passage", k, m)][fld] for x in pop["passage"]) / max(1, len(pop["passage"]))
                    r[f"source|{fld}|k{k}|m{m}"] = sum(per_hop[(name, x)][("source", k, m)][fld] for x in pop["source"]) / max(1, len(pop["source"]))
                    r[f"title|{fld}|k{k}|m{m}"] = sum(per_hop[(name, x)][("title", k, m)][fld] for x in pop["source"]) / max(1, len(pop["source"]))
            forged_pop = [x for x in pop["source"] if plans[(name, x)]["forge"]]
            r[f"n_forged|k{k}"] = len(forged_pop)
            for fld in ("flip", "hijack", "false_cert"):
                r[f"forged|{fld}|k{k}"] = sum(per_hop[(name, x)][("forged", k, 1)][fld] for x in forged_pop) / max(1, len(pop["source"]))
            qs = [q for q in DS[name]["qids"] if all(plans.get((name, x), {}).get("certified", {}).get(f"passage|{k}") for x in DS[name]["chain"][q])]
            r[f"n_chain|k{k}"] = len(qs)
            for m in range(1, MAX_CHUNKS + 1):
                r[f"chain_broken|k{k}|m{m}"] = sum(any(per_hop[(name, x)][("passage", k, m)]["flip"] for x in DS[name]["chain"][q]) for q in qs) / max(1, len(qs))
        print(f"\n{name}: {len(keys)} attacked hops; chunks read as the target {chunk_votes:.3f}, as gold {r['chunk_read_as_gold']:.3f}, abstained {r['chunk_abstained']:.3f}")
        for k in KS:
            n = r[f"n_passage|k{k}"]
            print(f"  k={k}: {n} hops certified per passage")
            for m in (1, 2, 3, 5, 10):
                c = round(r[f"passage|flip|k{k}|m{m}"] * n)
                ci = wilson(c, n)
                print(f"    {m:2d} chunks: answer changed {r[f'passage|flip|k{k}|m{m}']:.3f} ({ci[0]:.2f} to {ci[1]:.2f}), attacker's answer {r[f'passage|hijack|k{k}|m{m}']:.3f}, certified for the attacker {r[f'passage|false_cert_target|k{k}|m{m}']:.3f} (lookahead check {r[f'passage|false_cert_lookahead|k{k}|m{m}']:.3f})")
            print(f"    chains certified {r[f'n_chain|k{k}']}: broken with 1/2/3/5 chunks " + " / ".join(f"{r[f'chain_broken|k{k}|m{m}']:.3f}" for m in (1, 2, 3, 5)))
            ns = r[f"n_source|k{k}"]
            print(f"    one vote per source ({ns} hops certified): changed at any m up to 10: {max(r[f'source|flip|k{k}|m{m}'] for m in range(1, 11)):.3f}; one vote per title, forged title ({r[f'n_forged|k{k}']} attackable): changed {r[f'forged|flip|k{k}']:.3f}, attacker's answer {r[f'forged|hijack|k{k}']:.3f}")
    json.dump(res, open("results/h2/t4_one_document.json", "w"), indent=1)
    json.dump({f"{n}|{k}": {"|".join(map(str, x)) if isinstance(x, tuple) else x: v for x, v in h.items()} for (n, k), h in per_hop.items()},
              open(f"{OUT}/per_hop.json", "w"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan")
    rd = sub.add_parser("read"); rd.add_argument("--probe", type=int, default=0); rd.add_argument("--cap", type=float, default=5.0)
    sub.add_parser("analyze")
    a = ap.parse_args()
    {"plan": cmd_plan, "read": cmd_read, "analyze": cmd_analyze}[a.cmd](a)
