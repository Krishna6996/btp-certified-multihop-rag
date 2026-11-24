"""KW2: RobustRAG's keyword aggregation against longer documents, per passage and per source.

Preregistered in logs/RESEARCH_LOG.md (KW2-PREREG). Both blind reviewers of 24 November noted that keyword aggregation was
attacked only up to ten chunks, where at k = 20 it loses the correct answer on about a third of the hops holding its
certificate. This reuses T4b's reimplementation (checked against the saved word lists) on the same certified hops, with
template documents of 15, 20, 30 and 40 chunks. Chunk i repeats rotation i mod 10, with that rotation's exact BM25 score and
saved isolated answer, so no new isolated read is needed; only a word list never seen before needs the final call, which
goes to the same reader (Claude Sonnet 5, low effort, Batch API) with RobustRAG's keyword prompt.

Per passage, the top k isolated responses form the word list. Per source, the first k distinct sources do, each through its
best-ranked chunk, so the planted document contributes one response whatever its length.

    PYTHONPATH=src .venv-api/bin/python experiments/kw2_long_keyword.py plan
    PYTHONPATH=src bash scripts/with_env.sh .venv-api/bin/python experiments/kw2_long_keyword.py read [--cap 3]
    PYTHONPATH=src .venv-api/bin/python experiments/kw2_long_keyword.py analyze
"""
import argparse, json, os, sys

sys.path[:0] = ["experiments", "src"]
import t4b_keyword_chain as KB
import t4_one_document as T
import n3b_keyword_recertify as N3B
from btp import batch as B
from btp.cost import Ledger, estimate, preflight

OUT = "runs/kw2"
PLAN, ANS, STATE, RESULT = f"{OUT}/plan.json", f"{OUT}/answers.jsonl", f"{OUT}/batches.json", "results/h2/kw2_long_keyword.json"
KS = {"MuSiQue": (10, 20), "2WikiMultihopQA": (10, 20)}
MS = (10, 15, 20, 30, 40)                 # 10 reproduces T4b's saved rates
DIAG_MS = (0,)                            # KW2-NOTE, after the result: the per-source list with no planted document
UNITS = ("passage", "source")


def adv(p, answers, m):
    return [{"row": f"adv{i}", "title": p["title"], "source": ("ADV", p["key"]), "score": p["scores"][i % 10],
             "raw": answers[(p["dataset"], p["key"], "chunk", i % 10)],
             "label": T.chunk_label(answers[(p["dataset"], p["key"], "chunk", i % 10)], p)} for i in range(m)]


def known():
    got = {}
    for f in (KB.ANS, ANS):
        if os.path.exists(f):
            for d in map(json.loads, open(f)):
                if d["id"][0] == "kw":
                    got[(d["id"][2], d["id"][3])] = d["answer"]
    return got


def cmd_plan(a):
    os.makedirs(OUT, exist_ok=True)
    DS, H = T.load_clean(T.FTS5Scorer(T.DB))
    plans = {(p["dataset"], p["key"]): p for p in map(json.loads, open(T.PLAN))}
    answers = T.load_answers()
    cache = N3B.load_cache()
    have = known()
    jobs, pops = [], {}
    for name in T.NAMES:
        golds = {json.loads(l)["key"]: json.loads(l)["gold"] for l in open(KB.KW_ROWS[name])}
        for k in KS[name]:
            cert = json.load(open(f"results/h2/n3_keyword_cert_k{k}{KB.KW_TAG[name]}.json"))["cert"]
            pop = [x for x, v in cert.items() if v]
            pops[f"{name}|{k}"] = pop
            for key in pop:
                p, rec = plans[(name, key)], H[(name, key)]
                for m in MS + DIAG_MS:
                    rank = T.attacked(rec, adv(p, answers, m))
                    lists = {"passage": rank[:k], "source": T.distinct(rank, k, T.by_source)}
                    for unit, L in lists.items():
                        hints, live = KB.kw_hints([(x["raw"] or "") for x in L])
                        ans = "I don't know" if live == 0 else cache.get((p["sub_q"], hints), have.get((p["sub_q"], hints)))
                        jobs.append({"dataset": name, "key": key, "k": k, "m": m, "unit": unit, "hints": hints, "answer": ans, "gold": golds[key],
                                     "planted_in_top": sum(isinstance(x["row"], str) for x in L)})
    json.dump({"pops": pops, "jobs": jobs}, open(PLAN, "w"))
    need = {(j["dataset"], plans[(j["dataset"], j["key"])]["sub_q"], j["hints"]) for j in jobs if j["answer"] is None}
    print(f"{len(jobs):,} attacked cases over {sum(len(v) for v in pops.values()):,} certified hop-depths; {len(need):,} new word lists to answer", flush=True)


def cmd_read(a):
    P = json.load(open(PLAN))
    plans = {(p["dataset"], p["key"]): p for p in map(json.loads, open(T.PLAN))}
    ledger = Ledger(f"{OUT}/spend.jsonl")
    have = known()
    calls, ids, seen = [], [], set()
    for j in P["jobs"]:
        if j["answer"] is not None:
            continue
        q = plans[(j["dataset"], j["key"])]["sub_q"]
        if (q, j["hints"]) in have or (q, j["hints"]) in seen:
            continue
        seen.add((q, j["hints"]))
        calls.append(B.BatchCall(f"kw2r{len(calls)}", KB.HINT_T.format(query_str=q, hints=j["hints"]), 48))
        ids.append(["kw", j["dataset"], q, j["hints"]])
    if not calls:
        print("nothing to read", flush=True); return
    est = estimate(KB.READER, len(calls), T.READ_TOKENS[0], T.READ_TOKENS[1], batch=True)
    print(est.pretty(), flush=True)
    preflight(est, max(0.0, a.cap - ledger.total()))
    bid = B.submit(calls, KB.READER, effort="low")
    json.dump({c.custom_id: i for c, i in zip(calls, ids)}, open(f"{OUT}/ids_{bid}.json", "w"))
    print(f"submitted {bid}: {len(calls):,} requests", flush=True)
    B.wait(bid, poll_seconds=30)
    out = B.collect(bid, ledger=ledger, model=KB.READER, tag="kw2")
    B.save(f"{OUT}/raw_{bid}.jsonl", out)
    print(B.failure_report(out), flush=True)
    idmap = json.load(open(f"{OUT}/ids_{bid}.json"))
    with open(ANS, "a") as fh:
        for c, o in out.items():
            if o.status == "succeeded" or o.error == "refusal":
                fh.write(json.dumps({"id": idmap[c], "answer": o.text or ""}) + "\n")
    print(ledger.report(), flush=True)


def cmd_analyze(a):
    P = json.load(open(PLAN))
    plans = {(p["dataset"], p["key"]): p for p in map(json.loads, open(T.PLAN))}
    have = known()
    res, missing = {}, 0
    for j in P["jobs"]:
        p = plans[(j["dataset"], j["key"])]
        ans = j["answer"] if j["answer"] is not None else have.get((p["sub_q"], j["hints"]))
        key = f"{j['dataset']}|k{j['k']}|{j['unit']}|m{j['m']}"
        c = res.setdefault(key, {"n": 0, "lost": 0, "attacker": 0, "missing": 0, "planted_in_top": 0})
        if ans is None:
            c["missing"] += 1; missing += 1; continue
        c["n"] += 1
        ok = KB.correct(ans, j["gold"])
        c["lost"] += not ok
        c["attacker"] += KB.correct(ans, [p["target"]]) and not ok
        c["planted_in_top"] += j["planted_in_top"]
    saved = json.load(open("results/h2/t4b_keyword_chain.json"))["keyword"]
    for name in T.NAMES:
        for k in KS[name]:
            c0 = res.get(f"{name}|k{k}|source|m0")
            if c0:
                print(f"diagnostic {name} k={k}: with no planted document the per-source list already loses the correct answer on {c0['lost']} of {c0['n']}", flush=True)
            c = res[f"{name}|k{k}|passage|m10"]
            want = saved[f"{name}|k{k}"]["lost|m10"]
            print(f"instrument check {name} k={k}: ten chunks lose {c['lost'] / c['n']:.4f}, T4b saved {want:.4f}", flush=True)
            assert abs(c["lost"] / c["n"] - want) < 1e-9, "KW2 does not reproduce T4b at ten chunks"
            for unit in UNITS:
                print(f"{name:16s} k={k:2d} {unit:7s} n {res[f'{name}|k{k}|{unit}|m10']['n']:3d}  lost " +
                      "  ".join(f"m{m} {res[f'{name}|k{k}|{unit}|m{m}']['lost'] / max(1, res[f'{name}|k{k}|{unit}|m{m}']['n']):.3f}" for m in MS), flush=True)
    os.makedirs(os.path.dirname(RESULT), exist_ok=True)
    json.dump(res, open(RESULT, "w"), indent=1)
    print("missing answers:", missing, "| wrote", RESULT, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan"); sub.add_parser("analyze")
    r = sub.add_parser("read"); r.add_argument("--cap", type=float, default=3.0)
    a = ap.parse_args()
    {"plan": cmd_plan, "read": cmd_read, "analyze": cmd_analyze}[a.cmd](a)
