"""N3b: RobustRAG's keyword certificate, rerun after the word-list bug found by AUDIT-1.

n3_robustrag_keyword_cert.py built each hop's subset generator lazily, so hops were
certified on another hop's words. This script recomputes every certificate with the
same reimplementation of KeywordAgg, with each hop enumerating its own word lists.
Answers already saved for an identical (question, word list) prompt are reused; the
rest go through the Batch API in rounds of growing size, and a hop stops at its first
incorrect answer, as RobustRAG's certify does.

    PYTHONPATH=src .venv-api/bin/python experiments/n3b_keyword_recertify.py --dry
    PYTHONPATH=src bash scripts/with_env.sh .venv-api/bin/python experiments/n3b_keyword_recertify.py run
"""
import argparse, collections, itertools, json, math, os, shutil, sys
sys.path.insert(0, "src"); sys.path.insert(0, "experiments")
import spacy
from nltk.corpus import stopwords
from btp import batch as B
from btp.cost import Ledger, estimate, preflight

OUT = "runs/n3b_keyword"
MODEL = "claude-sonnet-5"
F = 1
TOKENS = (130, 10)
ROUNDS = (16, 64, 256, 1024, 4096, 16384)
PUNCT = '!"#$%&\'()*+,-./:;<=>?@[\\]^_`{|}~'
STOP = set(stopwords.words("english"))
IGNORE = {"VERB", "INTJ", "ADP", "AUX", "CCONJ", "DET", "PART", "PRON", "SCONJ", "PUNCT", "SPACE"}
HINT_T = ("Answer the query question using only words from the word list provided below.\n"
          "Query: {query_str}\nWord list: \n---------------------\n{hints}\n---------------------\nAnswer: \n")
MU_ANS = ["runs/h3_prompt_fidelity/armB_ckpt.jsonl", "runs/h3_armB_deep/armB_deep_ckpt.jsonl"]
CONFIGS = [  # dataset, route, rows, answers, depths, tag
    ("MuSiQue", "dec", "runs/h2_judge_n300/rows.jsonl", MU_ANS, (10, 20, 50), ""),
    ("MuSiQue", "whole", "runs/n5_undecomposed/rows_top100.jsonl", ["runs/n5_undecomposed/answers.jsonl"], (10, 20, 50), "_undecomposed"),
    ("2WikiMultihopQA", "dec", "runs/w1_twowiki/rows.jsonl", ["runs/w1_twowiki/answers_by_key.jsonl"], (10, 20), "_2wiki"),
    ("2WikiMultihopQA", "whole", "runs/w1_twowiki/rows_whole.jsonl", ["runs/w1_twowiki/answers_by_key.jsonl"], (10, 20), "_2wiki_undecomposed"),
]
CACHES = ["runs/n3_keyword/answers.jsonl", "runs/n5_undecomposed_keyword/answers.jsonl", "runs/n5_undecomposed_keyword_k20/answers.jsonl",
          "runs/n5_undecomposed_keyword_k50/answers.jsonl", "runs/w1_keyword_k10/answers.jsonl", "runs/w1_keyword_k20/answers.jsonl",
          "runs/w1_keyword_whole_k10/answers.jsonl", "runs/w1_keyword_whole_k20/answers.jsonl"]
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


def join_hints(words):
    return ", ".join(sorted(words, key=lambda x: (len(x), x), reverse=True))


def correct(ans, golds):
    a = ans.strip().lower()
    return any(g.strip().lower() in a for g in golds if g.strip())


def subsets(words):
    """Every subset of this hop's own words, smallest first."""
    for i in range(len(words) + 1):
        for c in itertools.combinations(words, i):
            yield list(c)


def plan_row(r, ans, K):
    resp = [ans.get((r["key"], p["rank"])) or "" for p in r["passages"][:K]]
    sets = [set() if ("I don't" in x or not x.strip()) else phrases(x) for x in resp]
    live = [s for s in sets if s]
    cnt = collections.Counter(t for s in live for t in s)
    thr = min(3, 0.3 * len(live))
    keep = collections.Counter({t: c for t, c in cnt.items() if c >= thr and t not in PUNCT and t not in STOP})
    cs = sets[: K - F]; nab = sum(1 for s in cs if s)
    cthr = min(3, 0.3 * (nab + F))
    cc = collections.Counter(t for s in cs for t in s)
    cc = collections.Counter({t: c for t, c in cc.items() if t not in PUNCT and t not in STOP})
    base = [t for t, c in cc.items() if c >= cthr]
    added = [t for t, c in cc.items() if cthr - F <= c < cthr]
    return dict(key=r["key"], qid=r["qid"], hop=r.get("hop", 0), q=r["sub_q"], gold=r["gold"], live=len(live), clean_hints=hints_of(keep),
                gate=cthr > F, base=base, added=added)


def load_plans():
    plans = {}
    for name, route, rows_p, ans_ps, ks, tag in CONFIGS:
        ans = {}
        for fp in ans_ps:
            for d in map(json.loads, open(fp)):
                ans[(d["key"], d["rank"])] = d["answer"]
        rows = [json.loads(l) for l in open(rows_p)]
        if name == "2WikiMultihopQA" and route == "whole":
            rows = [r for r in rows if r["key"].endswith("|U")]
        for k in ks:
            plans[(name, route, k, tag)] = [plan_row(r, ans, k) for r in rows]
    return plans


def load_cache():
    cache = {}
    for fp in CACHES + [f"{OUT}/answers.jsonl"]:
        if os.path.exists(fp):
            for d in map(json.loads, open(fp)):
                cache.setdefault((d["q"], d["hints"]), d["answer"])
    return cache


def old_cert(k, tag):
    return json.load(open(f"results/h2/n3_keyword_cert_k{k}{tag}.json"))


def run(a):
    os.makedirs(OUT, exist_ok=True)
    plans = load_plans()
    cache = load_cache()
    for c, P in plans.items():
        o = old_cert(c[2], c[3])
        miss = sum(1 for p in P if p["live"] >= 1 and (p["q"], p["clean_hints"]) not in cache)
        same = sum(correct(cache[(p["q"], p["clean_hints"])], p["gold"]) == bool(o.get("clean_ok", {}).get(p["key"], correct(cache[(p["q"], p["clean_hints"])], p["gold"])))
                   for p in P if (p["q"], p["clean_hints"]) in cache and p["live"] >= 1)
        print(f"{c[0]:16s} {c[1]:5s} k={c[2]:2d}: {len(P)} rows, clean word lists missing from the saved answers: {miss}; clean verdicts equal to the saved run: {same}", flush=True)
        assert miss == 0, "clean word list not in the saved answers"
    state = {}                                                  # (config, key) -> (subset generator, still ok)
    for c, P in plans.items():
        for p in P:
            ok = p["live"] >= 1 and correct(cache[(p["q"], p["clean_hints"])], p["gold"])
            if ok and p["gate"] and len(p["added"]) <= 14:
                state[(c, p["key"])] = {"p": p, "gen": subsets(list(p["added"])), "ok": True, "done": False}
    need = sum(2 ** len(s["p"]["added"]) for s in state.values())
    uniq = {(s["p"]["q"], join_hints(s["p"]["base"] + x)) for s in state.values() for x in subsets(list(s["p"]["added"]))} if len(state) and need < 3_000_000 else set()
    new = len([u for u in uniq if u not in cache])
    print(f"{len(state):,} hop and depth pairs to certify; {need:,} word lists in the worst case, {len(uniq):,} distinct, {new:,} not yet answered", flush=True)
    est = estimate(MODEL, new, TOKENS[0], TOKENS[1], batch=True)
    print(est.pretty(), flush=True)
    if a.dry:
        return
    ledger = Ledger(f"{OUT}/spend.jsonl")
    preflight(est, a.cap)
    for rnd, size in enumerate(ROUNDS):
        pending = {}
        wanted = {}
        for sk, s in state.items():
            if s["done"] or not s["ok"]:
                continue
            chunk = list(itertools.islice(s["gen"], size))
            if not chunk:
                s["done"] = True
                continue
            wanted[sk] = [(s["p"]["q"], join_hints(s["p"]["base"] + x)) for x in chunk]
            for pr in wanted[sk]:
                if pr not in cache:
                    pending[pr] = True
        print(f"round {rnd + 1} (up to {size} lists per hop): {len(wanted):,} hops, {len(pending):,} new prompts", flush=True)
        if pending:
            items = list(pending)
            calls = [B.BatchCall(f"k{rnd}r{i}", HINT_T.format(query_str=q, hints=h), 48) for i, (q, h) in enumerate(items)]
            preflight(estimate(MODEL, len(calls), TOKENS[0], TOKENS[1], batch=True), max(0.0, a.cap - ledger.total()))
            bid = B.submit(calls, MODEL, effort="low")
            json.dump({c.custom_id: list(i) for c, i in zip(calls, items)}, open(f"{OUT}/ids_{bid}.json", "w"))
            print(f"submitted {bid}", flush=True)
            B.wait(bid, poll_seconds=30)
            out = B.collect(bid, ledger=ledger, model=MODEL, tag="n3b_keyword")
            B.save(f"{OUT}/raw_{bid}.jsonl", out)
            print(B.failure_report(out), flush=True)
            idm = json.load(open(f"{OUT}/ids_{bid}.json"))
            with open(f"{OUT}/answers.jsonl", "a") as fh:
                for cid, o in out.items():
                    if o.status == "succeeded" or o.error == "refusal":
                        q, h = idm[cid]
                        text = o.text or ""
                        cache.setdefault((q, h), text)
                        fh.write(json.dumps({"q": q, "hints": h, "answer": text}) + "\n")
            missing = [pr for pr in items if pr not in cache]
            if missing:
                sys.exit(f"{len(missing)} prompts did not return an answer; rerun to resume")
        for sk, prs in wanted.items():
            s = state[sk]
            if any(not correct(cache[pr], s["p"]["gold"]) for pr in prs):
                s["ok"] = False
    print(ledger.report())
    finish(plans, state, cache)


def mcnemar(b, c):
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(0, min(b, c) + 1)) / 2 ** n)


def finish(plans, state, cache):
    bak = "results/h2/before_audit"
    os.makedirs(bak, exist_ok=True)
    per = {}
    for c, P in plans.items():
        name, route, k, tag = c
        fp = f"results/h2/n3_keyword_cert_k{k}{tag}.json"
        if not os.path.exists(os.path.join(bak, os.path.basename(fp))):
            shutil.copy(fp, bak)
        cert = {p["key"]: bool((c, p["key"]) in state and state[(c, p["key"])]["ok"]) for p in P}
        clean_ok = {p["key"]: correct(cache[(p["q"], p["clean_hints"])], p["gold"]) for p in P if p["live"] >= 1}
        if route == "dec":
            items = sorted({p["qid"] for p in P}); n = len(items)
            e2e = sum(1 for q in items if cert[f"{q}|0"] and cert[f"{q}|1"])
            res = {"k": k, "f": F, "e2e": e2e, "n": n, "cert": cert, "clean_ok": clean_ok}
            print(f"{name:16s} decomposed k={k:2d}: certified hops {sum(cert.values())}, end to end {e2e}/{n} = {e2e / n:.3f}")
            per[(name, "dec", k)] = {q: bool(cert[f"{q}|0"] and cert[f"{q}|1"]) for q in items}
        else:
            ok = sum(clean_ok.get(p["key"], False) for p in P)
            res = {"k": k, "f": F, "certified": sum(cert.values()), "n": len(P), "clean_correct": ok, "cert": cert}
            print(f"{name:16s} whole      k={k:2d}: certified {sum(cert.values())}/{len(P)} = {sum(cert.values()) / len(P):.3f}")
            per[(name, "whole", k)] = {p["qid"]: cert[p["key"]] for p in P}
        json.dump(res, open(fp, "w"), indent=1)
    pair = {}
    if not os.path.exists(f"{bak}/w1_keyword_paired.json"):
        shutil.copy("results/h2/w1_keyword_paired.json", bak)
    for k in (10, 20):
        d, u = per[("2WikiMultihopQA", "dec", k)], per[("2WikiMultihopQA", "whole", k)]
        do = sum(d[q] and not u[q] for q in d); uo = sum(u[q] and not d[q] for q in d)
        pair[str(k)] = {"dec": sum(d.values()) / len(d), "und": sum(u.values()) / len(d), "dec_only": do, "und_only": uo, "p": mcnemar(do, uo)}
    json.dump(pair, open("results/h2/w1_keyword_paired.json", "w"), indent=1)
    print("paired 2Wiki:", pair)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?", default="run")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--cap", type=float, default=30.0)
    a = ap.parse_args()
    run(a)
