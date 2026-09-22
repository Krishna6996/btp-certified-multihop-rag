"""H3 failure-mode decomposition. Why does the offline certificate not fire?

The offline certificate (model M, modification) is  n1 - n2 > 2f  where
  n1 = N_0(a*) = isolated groups voting the gold answer
  n2 = N_0(u)  = the largest count for any single non-gold answer

Every failure is exactly one of three, and the boundary is arithmetic, not
empirical:

  STARVED   n1 == 0          nothing supporting was extracted at all
  THIN      1 <= n1 <= 2f    fails for ANY n2, even n2 == 0, because the
                             margin cannot exceed n1 <= 2f
  CONTESTED n1 >= 2f+1 and n1 - n2 <= 2f
                             support is sufficient in principle; competing
                             votes eat the margin. Requires n2 >= 1.

STARVED and THIN are coverage failures and point at retrieval/extraction.
CONTESTED is a disagreement failure and points at aggregation. Deeper
retrieval helps the first two and can hurt the third, so the split decides
whether H4 is the right lever at all.

Counterfactuals, each an OPTIMISTIC upper bound on one lever:
  perfect aggregation   n2 -> 0         cert iff n1 >= 2f+1
  perfect extraction    n1 -> r_judge   cert iff r_judge - n2 > 2f
                                        (charitable: every judged-supporting
                                         passage votes gold, n2 held fixed)
  both                                  cert iff r_judge >= 2f+1

No new API calls. Reads only saved rows.
"""
import json, sys, math
from collections import Counter

ROWS = "runs/h2_judge_n300/summary_rows.jsonl"

def wilson(k, n, z=1.96):
    if n == 0: return (0.0, 0.0)
    p = k / n; d = 1 + z*z/n
    c = (p + z*z/(2*n)) / d
    h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / d
    return (max(0.0, c-h), min(1.0, c+h))

def fmt(k, n):
    lo, hi = wilson(k, n)
    return f"{k}/{n} = {k/n:.3f} [{lo:.3f}, {hi:.3f}]"

rows = [json.loads(l) for l in open(ROWS)]
by_q = {}
for r in rows:
    by_q.setdefault(r["qid"], {})[r["hop"]] = r
items = {q: h for q, h in by_q.items() if 0 in h and 1 in h}
print(f"{len(rows)} rows, {len(items)} items with both hops\n")

out = {"n_items": len(items), "source": ROWS, "per_hop": {}, "end_to_end": {}}

for f in (1, 2):
    thr = 2*f
    need = thr + 1          # n1 >= 2f+1 is necessary for any margin > 2f
    for k in (10, 20):
        print(f"{'='*72}\nf={f}  k={k}   certificate: n1 - n2 > {thr}\n{'='*72}")
        cf = {}
        for hop in (0, 1):
            rs = [h[hop] for h in items.values()]
            n = len(rs)
            cls = Counter(); cert = 0
            agg_only = extr_only = both_cf = 0
            n1s = []; n2s = []; contested_gap = []
            for r in rs:
                n1 = r[f"n1@{k}"]; n2 = r[f"n2@{k}"]
                rj = r.get(f"r_judge@{k}")
                n1s.append(n1); n2s.append(n2)
                if n1 - n2 > thr:
                    cert += 1; cls["CERTIFIED"] += 1
                elif n1 == 0:      cls["STARVED"] += 1
                elif n1 <= thr:    cls["THIN"] += 1
                else:
                    cls["CONTESTED"] += 1; contested_gap.append(thr - (n1-n2) + 1)
                if n1 >= need: agg_only += 1
                if rj is not None:
                    if rj - n2 > thr: extr_only += 1
                    if rj >= need:    both_cf += 1
            print(f"\n  hop {hop}   certified {fmt(cert, n)}")
            print(f"    failure decomposition ({n-cert} failures):")
            for c in ("STARVED", "THIN", "CONTESTED"):
                v = cls[c]
                sh = v/(n-cert) if n > cert else 0.0
                print(f"      {c:<10} {v:>3}   {sh:.1%} of failures   {v/n:.3f} of items")
            print(f"    mean n1 {sum(n1s)/n:.2f}   mean n2 {sum(n2s)/n:.2f}   "
                  f"n2=0 on {sum(1 for x in n2s if x==0)}/{n}")
            if contested_gap:
                print(f"    contested items need {min(contested_gap)}-{max(contested_gap)} "
                      f"more gold votes (median {sorted(contested_gap)[len(contested_gap)//2]})")
            print(f"    counterfactual  perfect aggregation (n2->0)     {fmt(agg_only, n)}")
            print(f"    counterfactual  perfect extraction (n1->r_judge) {fmt(extr_only, n)}")
            print(f"    counterfactual  both                             {fmt(both_cf, n)}")
            cf[hop] = dict(n=n, certified=cert,
                           starved=cls["STARVED"], thin=cls["THIN"],
                           contested=cls["CONTESTED"],
                           mean_n1=sum(n1s)/n, mean_n2=sum(n2s)/n,
                           n2_zero=sum(1 for x in n2s if x == 0),
                           cf_agg=agg_only, cf_extr=extr_only, cf_both=both_cf)
            out["per_hop"][f"f{f}_k{k}_hop{hop}"] = cf[hop]

        # end to end: Theorem 1 needs BOTH hops at the SAME f
        def conj(pred):
            return sum(1 for h in items.values() if pred(h[0]) and pred(h[1]))
        n = len(items)
        base = conj(lambda r: r[f"n1@{k}"] - r[f"n2@{k}"] > thr)
        e_agg = conj(lambda r: r[f"n1@{k}"] >= need)
        e_ext = conj(lambda r: r.get(f"r_judge@{k}") is not None
                               and r[f"r_judge@{k}"] - r[f"n2@{k}"] > thr)
        e_bth = conj(lambda r: r.get(f"r_judge@{k}") is not None
                               and r[f"r_judge@{k}"] >= need)
        print(f"\n  END TO END (both hops certified at f={f})")
        print(f"    as measured                      {fmt(base, n)}")
        print(f"    + perfect aggregation            {fmt(e_agg, n)}")
        print(f"    + perfect extraction             {fmt(e_ext, n)}")
        print(f"    + both (judged support, no contest) {fmt(e_bth, n)}")
        out["end_to_end"][f"f{f}_k{k}"] = dict(
            n=n, measured=base, cf_agg=e_agg, cf_extr=e_ext, cf_both=e_bth)
        print()

json.dump(out, open("results/h2/h3_failure_modes.json", "w"), indent=2)
print("-> results/h2/h3_failure_modes.json")
