"""H3 at the depth where BM25 saturates: the measured certificate, full 300 items.

Why. H3 is FALSIFIED as pre-registered (f=1, k=10: 0.027 [0.014, 0.052]).
h3_failure_modes.py showed 96-99% of the failure is coverage (STARVED n1=0, or
THIN n1 <= 2f), not contest, so the only lever is more retrieved support.
h3_depth_ceiling.py showed the OPTIMISTIC ceiling rises with depth and
saturates exactly at k=75 (k=75 and k=100 give identical counts), but it was
measured on H4a's 50-item slice, which is the first 50 in MuSiQue file order
and whose hop CONJUNCTION runs ~1.8x the other 250 (p~0.13, marginals match).

So the depth question rests on a non-random slice and on two multiplicative
corrections (eta, and the n2 contest share). This measures it directly
instead: the actual offline certificate at k up to 75, on all 300 items.

This is NOT an attempt to rescue H3's verdict. The pre-registered setting was
k=10 and the verdict there stands. This asks the separate, post-hoc question
the paper needs: does the coverage-limited, depth-saturating mechanism hold at
the retriever's own saturation depth, on the full sample?

Cost. The certificate is n1 - n2 > 2f and BOTH counts come from the isolated
extractor's own votes, so NO judge is needed. Ranks 0-19 are reused from H2.
Only ranks 20..74 are new: 600 queries x 55 = 33,000 extract calls.

Fidelity. Same ISOLATED_PROMPT, same "Title: t\nText: x" chunk format, same
label rule, same offline_certified() as H2. Before spending anything the
script re-derives extract_label for all 12,000 saved ranks 0-19 from their
saved extract_answer and ABORTS unless every label reproduces, which proves
the deep arm differs from H2 in exactly one variable: rank depth.
"""
import argparse, collections, json, os, sys, math
sys.path.insert(0, "src")
sys.path.insert(0, "experiments")

# Reuse H2's OWN matches() and run_concurrent() rather than reimplementing them.
# They are module-local in h2_measure_r.py, and a re-implementation is exactly
# the "arms differed in more ways than the one variable" failure this project
# has hit four times. h2_measure_r.py has a __main__ guard so importing is safe.
import h2_measure_r as h2ref
from btp.defenses.robustrag import ISOLATED_PROMPT
from btp.metrics.qa import is_abstention, normalize_answer
from btp.theory.runtime import offline_certified, ABSTAIN
from btp.cost import estimate, preflight, Ledger
from btp.seed import set_seed, SEED

matches = h2ref.matches
run_concurrent = h2ref.run_concurrent

# ABSTAIN is None in btp.theory.runtime, and H2 stores an abstention as
# extract_label = null. So None cannot also mean "no extract for this rank".
# MISSING is that third state: an API failure, excluded from its k rather than
# silently counted as an abstention.
MISSING = "\x00MISSING"

def wilson(k, n, z=1.96):
    if n == 0: return (0.0, 0.0)
    p = k/n; d = 1 + z*z/n
    c = (p + z*z/(2*n))/d
    h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return (max(0., c-h), min(1., c+h))

def fmt(k, n):
    lo, hi = wilson(k, n); return f"{k:>3}/{n} = {k/n:.3f} [{lo:.3f}, {hi:.3f}]"

def label_of(ans, golds):
    """H2's rule verbatim: abstention -> ABSTAIN(None), gold match -> "GOLD",
    anything else -> its normalized surface form. MISSING only for no extract."""
    if ans is None: return MISSING
    return ABSTAIN if (is_abstention(ans) or not ans.strip()) \
           else ("GOLD" if matches(ans, golds) else normalize_answer(ans))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", default="runs/h2_judge_n300/rows.jsonl")
    ap.add_argument("--k-max", type=int, default=75,
                    help="75 is where H4a's depth curve saturates (k=75 and k=100 identical)")
    ap.add_argument("--ks", default="5,10,20,30,50,75")
    ap.add_argument("--fs", default="1,2")
    ap.add_argument("--model", default="claude-sonnet-5")
    ap.add_argument("--effort", default="low")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--cap-usd", type=float, default=26.0)
    ap.add_argument("--i-accept-the-cost", action="store_true")
    ap.add_argument("--probe", type=int, default=0,
                    help="if >0, only run this many NEW calls, to price for real then stop")
    ap.add_argument("--out", default="runs/h3_deep")
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()
    set_seed(args.seed)
    os.makedirs(args.out, exist_ok=True)
    ks = [int(x) for x in args.ks.split(",") if int(x) <= args.k_max]
    fs = [int(x) for x in args.fs.split(",")]

    rows = [json.loads(l) for l in open(args.rows)]
    print(f"{len(rows)} queries x {len(rows[0]['passages'])} saved passages")

    # ---- fidelity gate: reproduce every saved label before spending ----
    bad = 0; checked = 0
    for r in rows:
        golds = [normalize_answer(a) for a in r["gold"]]
        for p in r["passages"]:
            if p["extract_answer"] is None: continue
            checked += 1
            if label_of(p["extract_answer"], golds) != p["extract_label"]:
                if bad < 5:
                    print(f"  MISMATCH {r['key']}@{p['rank']}: saved={p['extract_label']!r} "
                          f"rederived={label_of(p['extract_answer'], golds)!r} "
                          f"answer={p['extract_answer']!r}")
                bad += 1
    print(f"label reproduction: {checked-bad}/{checked} exact")
    if bad:
        sys.exit(f"ABORT: {bad} labels do not reproduce. The deep arm would not be "
                 f"comparable to H2. Fix the label path before spending.")

    # ---- jobs: only the new ranks ----
    jobs = []
    for r in rows:
        for p in r["passages"][:args.k_max]:
            if p["extract_answer"] is None:
                jobs.append({"key": r["key"], "rank": p["rank"],
                             "prompt": ISOLATED_PROMPT.format(
                                 passage=f"Title: {p['title']}\nText: {p['text']}",
                                 question=r["sub_q"])})
    print(f"new extract calls needed: {len(jobs):,} (ranks 20..{args.k_max-1})")
    if args.probe:
        jobs = jobs[: args.probe]
        print(f"PROBE MODE: running only {len(jobs)} of them to measure real cost")

    import anthropic
    # timeout/max_retries: a laptop sleep kills in-flight sockets and the
    # default client then blocks a worker thread forever (observed
    # 2026-09-22: run hung 2h at 0% CPU after a maintenance sleep).
    client = anthropic.Anthropic(timeout=120.0, max_retries=5)
    ledger = Ledger(os.path.join(args.out, "spend.jsonl"))
    extra = {} if "haiku" in args.model else {"output_config": {"effort": args.effort}}
    est = estimate(args.model, len(jobs), 320, 10, batch=False)
    print(est.pretty())
    preflight(est, args.cap_usd, override=args.i_accept_the_cost)

    ckpt = os.path.join(args.out, "extract_ckpt.jsonl")
    done = {}
    if os.path.exists(ckpt):
        for l in open(ckpt):
            d = json.loads(l); done[(d["key"], d["rank"])] = d
        print(f"resuming: {len(done):,} already done")
        jobs = [j for j in jobs if (j["key"], j["rank"]) not in done]

    fh = open(ckpt, "a")
    def do(j):
        resp = client.messages.create(model=args.model, max_tokens=64, **extra,
                                      messages=[{"role": "user", "content": j["prompt"]}])
        ledger.record(args.model, resp.usage, tag="h3_deep_extract", batch=False)
        txt = "" if resp.stop_reason == "refusal" else \
            next((b.text for b in resp.content if b.type == "text"), "")
        rec = {"key": j["key"], "rank": j["rank"], "answer": txt.strip()}
        fh.write(json.dumps(rec) + "\n"); fh.flush()
        return rec

    if jobs:
        res = run_concurrent(do, jobs, args.workers, "h3 deep extract")
        for r in res:
            if r and "error" not in r: done[(r["key"], r["rank"])] = r
    fh.close()
    print(ledger.report())
    if args.probe:
        print("\nPROBE DONE. Real cost above. Re-run without --probe to measure H3 at depth.")
        return

    # ---- labels at every rank, then n1/n2/certificate per k ----
    by_key = {}
    for r in rows:
        golds = [normalize_answer(a) for a in r["gold"]]
        labs = []
        for p in r["passages"][:args.k_max]:
            a = p["extract_answer"] if p["extract_answer"] is not None else \
                (done.get((r["key"], p["rank"])) or {}).get("answer")
            labs.append(label_of(a, golds))
        by_key[r["key"]] = {"qid": r["qid"], "hop": r["hop"], "labs": labs}

    missing = sum(1 for v in by_key.values() for l in v["labs"] if l is MISSING)
    print(f"unlabelled ranks after run: {missing} (API failures; excluded from their k)")

    items = collections.defaultdict(dict)
    for key, v in by_key.items(): items[v["qid"]][v["hop"]] = v
    items = {q: h for q, h in items.items() if 0 in h and 1 in h}
    out = {"config": vars(args), "n_items": len(items), "per_hop": {}, "end_to_end": {}}

    for f in fs:
        thr = 2*f
        print(f"\n{'='*74}\nf={f}   MEASURED offline certificate  n1 - n2 > {thr}   n={len(items)} items\n{'='*74}")
        print(f"{'k':>4} | {'hop0 cert':>22} {'hop1 cert':>22} | {'BOTH (H3)':>22}")
        for k in ks:
            per = {}
            for hop in (0, 1):
                c = 0
                for h in items.values():
                    labs = [l for l in h[hop]["labs"][:k] if l is not MISSING]
                    if offline_certified(labs, "GOLD", f, "M"): c += 1
                per[hop] = c
            bt = 0
            for h in items.values():
                ok = all(offline_certified([l for l in h[hp]["labs"][:k] if l is not MISSING],
                                           "GOLD", f, "M") for hp in (0, 1))
                if ok: bt += 1
            n = len(items)
            print(f"{k:>4} | {fmt(per[0],n):>22} {fmt(per[1],n):>22} | {fmt(bt,n):>22}")
            out["per_hop"][f"f{f}_k{k}"] = {"n": n, "hop0": per[0], "hop1": per[1]}
            out["end_to_end"][f"f{f}_k{k}"] = {"n": n, "both": bt}

        # failure decomposition at k_max
        k = args.k_max
        print(f"\n  failure decomposition at k={k}:")
        for hop in (0, 1):
            cls = collections.Counter()
            for h in items.values():
                labs = [l for l in h[hop]["labs"][:k] if l is not MISSING]
                cc = collections.Counter(l for l in labs if l is not ABSTAIN)
                n1 = cc.get("GOLD", 0)
                n2 = max((v for l, v in cc.items() if l != "GOLD"), default=0)
                if n1 - n2 > thr:   cls["CERTIFIED"] += 1
                elif n1 == 0:       cls["STARVED"] += 1
                elif n1 <= thr:     cls["THIN"] += 1
                else:               cls["CONTESTED"] += 1
            tot = sum(cls.values()); fail = tot - cls["CERTIFIED"]
            print(f"    hop{hop}  certified {cls['CERTIFIED']:>3}  |  "
                  f"STARVED {cls['STARVED']:>3} ({cls['STARVED']/max(fail,1):.0%})  "
                  f"THIN {cls['THIN']:>3} ({cls['THIN']/max(fail,1):.0%})  "
                  f"CONTESTED {cls['CONTESTED']:>3} ({cls['CONTESTED']/max(fail,1):.0%})")
            out["per_hop"][f"f{f}_k{k}_hop{hop}_classes"] = dict(cls)

    json.dump(out, open(os.path.join(args.out, "h3_deep.json"), "w"), indent=2)
    print(f"\n-> {args.out}/h3_deep.json")

if __name__ == "__main__":
    main()
