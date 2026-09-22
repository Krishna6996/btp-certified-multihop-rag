"""Is H4a's 50-item slice representative of the 300?

H2 selected items with `items[:n]` and H4a with `qids[:50]`, both in MuSiQue
file order with NO shuffle. So the depth curve in h3_depth_ceiling.py is
measured on the first 50 items in dataset order, not a random subsample. If
that slice is easier than the rest, the k=100 ceiling is inflated.

Tested on quantities measured for all 300 at k=20, so the comparison costs
nothing. Two-sided Fisher exact for the binary ones, Mann-Whitney U for the
counts.
"""
import json, math, itertools
from statistics import mean

def fisher(a, b, c, d):
    """two-sided Fisher exact on [[a,b],[c,d]]"""
    def lc(n, k): return math.lgamma(n+1) - math.lgamma(k+1) - math.lgamma(n-k+1)
    n = a+b+c+d; r1, r2, c1 = a+b, c+d, a+c
    def p(x):
        return math.exp(lc(r1, x) + lc(r2, c1-x) - lc(n, c1))
    obs = p(a); tot = 0.0
    for x in range(max(0, c1-r2), min(r1, c1)+1):
        q = p(x)
        if q <= obs * (1 + 1e-9): tot += q
    return min(1.0, tot)

def mannwhitney(x, y):
    """two-sided normal-approx U test with tie correction"""
    n1, n2 = len(x), len(y)
    allv = sorted(x + y)
    rank = {}
    i = 0
    while i < len(allv):
        j = i
        while j+1 < len(allv) and allv[j+1] == allv[i]: j += 1
        r = (i + j)/2 + 1
        rank[allv[i]] = r
        i = j + 1
    R1 = sum(rank[v] for v in x)
    U = R1 - n1*(n1+1)/2
    mu = n1*n2/2
    ties = {}
    for v in allv: ties[v] = ties.get(v, 0) + 1
    tcorr = sum(t**3 - t for t in ties.values())
    n = n1 + n2
    sd = math.sqrt(n1*n2/12 * ((n+1) - tcorr/(n*(n-1))))
    if sd == 0: return U, 1.0
    z = (U - mu)/sd
    return U, 2*(1 - 0.5*(1+math.erf(abs(z)/math.sqrt(2))))

rows = [json.loads(l) for l in open("runs/h2_judge_n300/summary_rows.jsonl")]
order = []
for r in rows:
    if r["qid"] not in order: order.append(r["qid"])
first50, rest = set(order[:50]), set(order[50:])
print(f"slice A = first 50 in file order, slice B = remaining {len(rest)}\n")

by = {}
for r in rows: by.setdefault(r["qid"], {})[r["hop"]] = r

print(f"{'quantity':<34} {'first 50':>12} {'rest 250':>12} {'p':>8}")
print("-"*70)
res = {}
for hop in (0, 1):
    for field, label in (("r_judge@20", "r_judge@20"), ("r_string@20", "r_string@20"),
                         ("n1@20", "n1@20"), ("n2@20", "n2@20")):
        a = [by[q][hop][field] for q in first50]
        b = [by[q][hop][field] for q in rest]
        _, p = mannwhitney(a, b)
        print(f"hop{hop} mean {label:<24} {mean(a):>12.2f} {mean(b):>12.2f} {p:>8.3f}")
        res[f"hop{hop}_{field}"] = dict(a=mean(a), b=mean(b), p=p)
print("-"*70)
for hop in (0, 1):
    for need, lab in ((3, ">=3"), (5, ">=5")):
        a = sum(1 for q in first50 if by[q][hop]["r_judge@20"] >= need)
        b = sum(1 for q in rest    if by[q][hop]["r_judge@20"] >= need)
        p = fisher(a, 50-a, b, len(rest)-b)
        print(f"hop{hop} frac r_judge@20 {lab:<18} {a/50:>12.3f} {b/len(rest):>12.3f} {p:>8.3f}")
        res[f"hop{hop}_rj{need}"] = dict(a=a/50, b=b/len(rest), p=p)
for f_, need in ((1, 3), (2, 5)):
    a = sum(1 for q in first50 if by[q][0]["r_judge@20"] >= need and by[q][1]["r_judge@20"] >= need)
    b = sum(1 for q in rest    if by[q][0]["r_judge@20"] >= need and by[q][1]["r_judge@20"] >= need)
    p = fisher(a, 50-a, b, len(rest)-b)
    print(f"CEILING both hops f={f_} (k=20)      {a/50:>12.3f} {b/len(rest):>12.3f} {p:>8.3f}")
    res[f"ceiling_f{f_}"] = dict(a=a/50, b=b/len(rest), p=p)
for f_, thr in ((1, 2), (2, 4)):
    a = sum(1 for q in first50 if by[q][0][f"n1@20"]-by[q][0][f"n2@20"] > thr
                               and by[q][1][f"n1@20"]-by[q][1][f"n2@20"] > thr)
    b = sum(1 for q in rest    if by[q][0][f"n1@20"]-by[q][0][f"n2@20"] > thr
                               and by[q][1][f"n1@20"]-by[q][1][f"n2@20"] > thr)
    p = fisher(a, 50-a, b, len(rest)-b)
    print(f"MEASURED cert both hops f={f_} (k=20) {a/50:>12.3f} {b/len(rest):>12.3f} {p:>8.3f}")
    res[f"measured_f{f_}"] = dict(a=a/50, b=b/len(rest), p=p)

json.dump(res, open("results/h4a/subsample_skew.json","w"), indent=2)
print("\n-> results/h4a/subsample_skew.json")
