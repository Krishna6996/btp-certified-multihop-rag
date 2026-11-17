"""T2 census, stage 2: read every candidate in isolation, then count independent sources per hop.

Preregistered in logs/RESEARCH_LOG.md (T2-PREREG, T2-P1 to T2-P3). Candidates come
from t2_census_candidates.py. Each candidate is read exactly like the saved runs:
RobustRAG's prompt (QA_PROMPT_TMPL_GPT, pinned and hash-checked), the hop's
sub-question, claude-sonnet-5 at low effort, max_tokens 64, labelled with the
loaders' matching (dates canonicalised for 2Wiki). Passages already read in the
saved top-100 lists reuse their saved label.

    PYTHONPATH=src .venv-api/bin/python experiments/t2_census_read.py --probe 20
    PYTHONPATH=src .venv-api/bin/python experiments/t2_census_read.py
    PYTHONPATH=src .venv-api/bin/python experiments/t2_census_read.py --analyze-only
"""
import argparse, json, os, sqlite3, statistics, sys
sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import common_labels as cl
import h2_measure_r as h2ref
from h3_prompt_fidelity import fetch_their_prompt
from btp.cost import estimate, preflight, Ledger

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="runs/t2_census")
ap.add_argument("--db", default="data/wiki/psgs_fts5.db")
ap.add_argument("--workers", type=int, default=16)
ap.add_argument("--cap-usd", type=float, default=30.0)
ap.add_argument("--probe", type=int, default=0)
ap.add_argument("--analyze-only", action="store_true")
args = ap.parse_args()

recs = [json.loads(l) for l in open(os.path.join(args.out, "candidates.jsonl"))]
DS = {"MuSiQue": cl.musique(), "2WikiMultihopQA": cl.twowiki()}
saved = {(name, key): {row: lab for row, _, lab in ds["lists"][key] if lab != cl.MISSING}
         for name, ds in DS.items() for q in ds["qids"] for key in ds["chain"][q]}
in_top100 = {(name, key): {row for row, _, _ in ds["lists"][key][:100]}
             for name, ds in DS.items() for q in ds["qids"] for key in ds["chain"][q]}

ans_p = os.path.join(args.out, "answers.jsonl")
ans = {}
if os.path.exists(ans_p):
    for l in open(ans_p):
        d = json.loads(l); ans[(d["dataset"], d["key"], d["row"])] = d["answer"]

need = [(r, row) for r in recs for row, _ in r["candidates"]
        if row not in saved[(r["dataset"], r["key"])] and (r["dataset"], r["key"], row) not in ans]
print(f"candidates {sum(len(r['candidates']) for r in recs):,}; new reads needed {len(need):,}; already answered {len(ans):,}")

if need and not args.analyze_only:
    their, sha = fetch_their_prompt()
    with open(os.path.join(args.out, "robustrag_prompt.txt"), "w") as fh:
        fh.write(f"# QA_PROMPT_TMPL_GPT, sha256 of prompt_template.py {sha}\n{their}")
    if args.probe:
        need = need[: args.probe]
    preflight(estimate("claude-sonnet-5", len(need), 400, 12, batch=False), args.cap_usd)
    con = sqlite3.connect(f"file:{args.db}?mode=ro", uri=True, check_same_thread=False)
    cur = con.cursor()
    jobs = []
    for r, row in need:
        cur.execute("SELECT title, text FROM psgs WHERE rowid = ?", (row,))
        title, text = cur.fetchone()
        jobs.append({"dataset": r["dataset"], "key": r["key"], "row": row,
                     "prompt": their.format(query_str=r["sub_q"], context_str=f"Title: {title}\nText: {text}")})
    import anthropic
    client = anthropic.Anthropic(timeout=120.0, max_retries=5)
    ledger = Ledger(os.path.join(args.out, "spend.jsonl"))

    import threading
    lock, fh = threading.Lock(), open(ans_p, "a")

    def do(j):                                   # each answer is saved the moment it arrives
        resp = client.messages.create(model="claude-sonnet-5", max_tokens=64, output_config={"effort": "low"},
                                      messages=[{"role": "user", "content": j["prompt"]}])
        ledger.record("claude-sonnet-5", resp.usage, tag="t2_census", batch=False)
        text = "" if resp.stop_reason == "refusal" else next((b.text for b in resp.content if b.type == "text"), "").strip()
        rec = {"dataset": j["dataset"], "key": j["key"], "row": j["row"], "answer": text}
        with lock:
            fh.write(json.dumps(rec) + "\n"); fh.flush()
            ans[(rec["dataset"], rec["key"], rec["row"])] = text
        return rec

    errs = [o for o in h2ref.run_concurrent(do, jobs, args.workers, "t2 census") if not o or "error" in o]
    fh.close()
    print(ledger.report())
    print(f"calls that failed after retries: {len(errs)}" + (f", first: {errs[0]}" if errs else ""))
    if args.probe:
        for (d, k, row), a in list(ans.items())[: args.probe]:
            print(d, k, row, repr(a)[:80])
        sys.exit(0)

# ------------------------------------------------------------------ counts per hop
missing = 0
hop = {}
for r in recs:
    name, key = r["dataset"], r["key"]
    dates = name == "2WikiMultihopQA"
    gold_rows, gold_arts, top_arts = [], set(), set()
    for row, title in r["candidates"]:
        lab = saved[(name, key)].get(row)
        if lab is None:
            a = ans.get((name, key, row))
            if a is None:
                missing += 1
                continue
            lab = cl._label(a, r["golds"], dates=dates)
        if lab == "GOLD":
            gold_rows.append(row); gold_arts.add(title)
            if row in in_top100[(name, key)]:
                top_arts.add(title)
    hop[(name, key)] = {"N": len(gold_rows), "A": len(gold_arts), "A_top100": len(top_arts), "capped": r["capped"],
                        "n_candidates": r["n_candidates"], "cand_articles": len({t for _, t in r["candidates"]})}
print(f"candidates without an answer (excluded): {missing}")

t1 = json.load(open("results/h2/t1_lookahead_dedup.json"))
res = {"hops": {f"{n}|{k}": v for (n, k), v in hop.items()}, "summary": {}}
for name, ds in DS.items():
    keys = [k for q in ds["qids"] for k in ds["chain"][q]]
    H = [hop[(name, k)] for k in keys]
    n, nq = len(H), len(ds["qids"])
    chain = lambda t: sum(all(hop[(name, k)]["A"] >= t for k in ds["chain"][q]) for q in ds["qids"]) / nq
    cand_chain = sum(all(hop[(name, k)]["cand_articles"] >= 3 for k in ds["chain"][q]) for q in ds["qids"]) / nq
    s = {"hops": n, "questions": nq,
         "A_dist": {str(a): sum(h["A"] == a for h in H) for a in range(3)} | {">=3": sum(h["A"] >= 3 for h in H)},
         "median_N": statistics.median(h["N"] for h in H), "median_A": statistics.median(h["A"] for h in H),
         "hop_A_ge3": sum(h["A"] >= 3 for h in H) / n, "hop_A_ge2": sum(h["A"] >= 2 for h in H) / n,
         "hop_A_le2": sum(h["A"] <= 2 for h in H) / n,
         "chain_A_ge3": chain(3), "chain_A_ge2": chain(2), "chain_A_ge5": chain(5),
         "cand_chain_ge3": cand_chain,
         "share_gold_articles_in_top100": sum(h["A_top100"] for h in H) / max(1, sum(h["A"] for h in H)),
         "capped_hops": sum(h["capped"] for h in H),
         "achieved_one_vote_per_article_modelM_k50": t1[name]["dec|D_M|k50"],
         "achieved_one_vote_per_article_injection_k50": t1[name]["dec|D_I|k50"]}
    res["summary"][name] = s
    print(f"\n{name}: {n} hops, {nq} questions")
    print(f"  distinct gold-voting articles per hop: {s['A_dist']}; median N {s['median_N']}, median A {s['median_A']}")
    print(f"  hops with A >= 3: {s['hop_A_ge3']:.3f}; A >= 2: {s['hop_A_ge2']:.3f}; capped hops {s['capped_hops']}")
    print(f"  chain ceiling, both hops A >= 3 (runtime-verifiable, f = 1): {s['chain_A_ge3']:.3f}  [candidate bound {cand_chain:.3f}]")
    print(f"  chain ceiling, both hops A >= 2 (offline injection, one vote per article, f = 1): {s['chain_A_ge2']:.3f}")
    print(f"  chain ceiling, both hops A >= 5 (runtime-verifiable, f = 2): {s['chain_A_ge5']:.3f}")
    print(f"  achieved (one vote per article, k = 50): model M {s['achieved_one_vote_per_article_modelM_k50']:.3f}, injection {s['achieved_one_vote_per_article_injection_k50']:.3f}")
    print(f"  share of gold-voting articles that BM25's top 100 contains: {s['share_gold_articles_in_top100']:.3f}")
json.dump(res, open("results/h2/t2_census.json", "w"), indent=1)

mu, tw = res["summary"]["MuSiQue"], res["summary"]["2WikiMultihopQA"]
p1 = mu["chain_A_ge3"] <= mu["cand_chain_ge3"] - 0.10 and tw["chain_A_ge3"] <= tw["cand_chain_ge3"] - 0.10
p2 = mu["chain_A_ge3"] >= 2 * mu["achieved_one_vote_per_article_modelM_k50"]
p3 = tw["hop_A_le2"] >= mu["hop_A_le2"] + 0.15
print(f"\nT2-P1 read-vote chain ceiling >= 10 points below the candidate bound, both datasets: {'HOLDS' if p1 else 'FALSIFIED'}")
print(f"T2-P2 MuSiQue chain ceiling >= 2x the best deployable rate ({2 * mu['achieved_one_vote_per_article_modelM_k50']:.3f}): {'HOLDS' if p2 else 'FALSIFIED'}")
print(f"T2-P3 2Wiki share of hops with A <= 2 at least 15 points above MuSiQue: {'HOLDS' if p3 else 'FALSIFIED'} ({tw['hop_A_le2']:.3f} vs {mu['hop_A_le2']:.3f})")
