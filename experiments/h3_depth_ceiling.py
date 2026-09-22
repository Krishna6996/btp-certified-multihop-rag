"""Can retrieval depth rescue H3? The exact conjunction at k up to 100.

H3 failed at k<=20, and h3_failure_modes.py showed the failure is coverage
(STARVED + THIN = 96-99% of failures), not contest. So the only lever that
can move it is more retrieved support per hop. H4a showed depth lifts
per-hop judged support. This computes the EXACT end-to-end conjunction at
depth instead of assuming the hops are independent.

What this computes is a CEILING, not a certificate:

    ceiling(f, k)  =  fraction of items with r_judge@k >= 2f+1 on BOTH hops

r_judge is the independent judge's count of supporting passages. An isolated
certifier can never get more gold votes than there are supporting passages,
so r_judge >= 2f+1 is NECESSARY for n1 - n2 > 2f. It is not sufficient: it
assumes every supporting passage produces a gold vote (eta = 1) and that no
competing answer takes any share (n2 = 0). Both are false in the measured
data (eta ~= 0.74, n2 > 0 on about half of items), so the true certificate
rate at any k is strictly below this curve.

That makes the ceiling decisive in one direction only: if the ceiling is
below the 0.20 confirmation line, no aggregation rule and no extractor in
the isolate-then-aggregate family can reach it at that depth.

Judgments: ranks 0-19 from H2 (all 300 items), ranks 20-99 from H4a (50
items). Depth beyond 20 is therefore on the H4a subsample; the k=20 column
is reported on both samples so the subsample can be checked for skew.
No new API calls.
"""
import json, math
from collections import defaultdict

def wilson(k, n, z=1.96):
    if n == 0: return (0.0, 0.0)
    p = k/n; d = 1 + z*z/n
    c = (p + z*z/(2*n))/d
    h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return (max(0.,c-h), min(1.,c+h))

def fmt(k, n):
    lo, hi = wilson(k, n); return f"{k:>3}/{n} = {k/n:.3f} [{lo:.3f}, {hi:.3f}]"

# judge verdict per (key, rank)
judged = {}
for r in open("runs/h2_judge_n300/rows.jsonl"):
    row = json.loads(r)
    for p in row["passages"]:
        if p["rank"] < 20:
            judged[(row["key"], p["rank"])] = bool(p["judge"])
deep_keys = set()
for l in open("runs/h4a_depth/judgments.jsonl"):
    j = json.loads(l)
    judged[(j["key"], j["rank"])] = bool(j["supports"])
    deep_keys.add(j["key"])

# items whose BOTH hops were judged to depth 100
qids_deep = sorted({k.split("|")[0] for k in deep_keys
                    if f"{k.split('|')[0]}|0" in deep_keys
                    and f"{k.split('|')[0]}|1" in deep_keys})
qids_all = sorted({json.loads(r)["qid"] for r in open("runs/h2_judge_n300/rows.jsonl")})
print(f"items judged to rank 99 on both hops: {len(qids_deep)}")
print(f"items judged to rank 19 on both hops: {len(qids_all)}\n")

def rj(qid, hop, k):
    return sum(1 for rk in range(k) if judged.get((f"{qid}|{hop}", rk), False))

out = {"note": "CEILING (r_judge >= 2f+1 on both hops), not a certificate",
       "n_deep": len(qids_deep), "n_shallow": len(qids_all), "curves": {}}

for f in (1, 2):
    need = 2*f + 1
    print(f"{'='*70}\nf={f}   ceiling = r_judge >= {need} on BOTH hops\n{'='*70}")
    print(f"{'k':>5}  {'hop0 >= '+str(need):>22}  {'hop1 >= '+str(need):>22}  {'BOTH (ceiling)':>22}  indep")
    for k in (5, 10, 20, 30, 50, 75, 100):
        n = len(qids_deep)
        h0 = sum(1 for q in qids_deep if rj(q,0,k) >= need)
        h1 = sum(1 for q in qids_deep if rj(q,1,k) >= need)
        bt = sum(1 for q in qids_deep if rj(q,0,k) >= need and rj(q,1,k) >= need)
        ind = (h0/n)*(h1/n)
        print(f"{k:>5}  {fmt(h0,n):>22}  {fmt(h1,n):>22}  {fmt(bt,n):>22}  {ind:.3f}")
        out["curves"][f"f{f}_k{k}"] = dict(n=n, hop0=h0, hop1=h1, both=bt, indep=ind)
    # sanity: does the 50-item subsample match the 300-item sample at k=20?
    n3 = len(qids_all)
    b3 = sum(1 for q in qids_all if rj(q,0,20) >= need and rj(q,1,20) >= need)
    print(f"\n  subsample check at k=20:  n=50 gives {fmt(out['curves'][f'f{f}_k20']['both'],50)}"
          f"   n=300 gives {fmt(b3,n3)}")
    out["curves"][f"f{f}_k20_n300"] = dict(n=n3, both=b3)
    print()

json.dump(out, open("results/h4a/h3_depth_ceiling.json","w"), indent=2)
print("-> results/h4a/h3_depth_ceiling.json")
