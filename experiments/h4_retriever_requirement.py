"""What would a retriever actually have to deliver to make H3 non-vacuous?

"Retrieval is the bottleneck" is only useful to a reader if it comes with a
number. This computes the per-item SUPPORT DEFICIT: how many additional
judged-supporting passages must appear in the top k, per hop, for both hops to
reach 2f+1 and make end-to-end certification arithmetically possible.

  deficit(item, hop, f, k) = max(0, (2f+1) - r_judge@k)
  deficit(item, f, k)      = deficit(hop0) + deficit(hop1)

deficit = 0 does NOT mean the item certifies. It means the necessary condition
on support is met and the rest is down to extraction (eta) and contest (n2).
So this is a LOWER BOUND on what retrieval must supply.

Also reported: the deficit at depth 100, which bounds what any amount of BM25
DEPTH could ever fix, on the 50 items judged that far.

No API calls.
"""
import json, collections, math, statistics as st

def wilson(k, n, z=1.96):
    if n == 0: return (0.0, 0.0)
    p=k/n; d=1+z*z/n; c=(p+z*z/(2*n))/d
    h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return (max(0.,c-h), min(1.,c+h))

judged = {}
for l in open("runs/h2_judge_n300/rows.jsonl"):
    r = json.loads(l)
    for p in r["passages"]:
        if p["rank"] < 20: judged[(r["key"], p["rank"])] = bool(p["judge"])
deep = set()
for l in open("runs/h4a_depth/judgments.jsonl"):
    j = json.loads(l); judged[(j["key"], j["rank"])] = bool(j["supports"]); deep.add(j["key"])

qids_all = sorted({json.loads(l)["qid"] for l in open("runs/h2_judge_n300/rows.jsonl")})
qids_deep = sorted({k.split("|")[0] for k in deep
                    if f"{k.split('|')[0]}|0" in deep and f"{k.split('|')[0]}|1" in deep})

def rj(q, h, k): return sum(1 for r in range(k) if judged.get((f"{q}|{h}", r), False))

out = {}
for f in (1, 2):
    need = 2*f + 1
    for k, qids, tag in ((20, qids_all, "n=300, k=20"), (100, qids_deep, "n=50, k=100")):
        defs, per_hop = [], {0: [], 1: []}
        for q in qids:
            d0 = max(0, need - rj(q, 0, k)); d1 = max(0, need - rj(q, 1, k))
            per_hop[0].append(d0); per_hop[1].append(d1); defs.append(d0 + d1)
        n = len(qids)
        zero = sum(1 for d in defs if d == 0)
        lo, hi = wilson(zero, n)
        print(f"\nf={f}  need r_judge >= {need} on both hops   [{tag}]")
        print(f"  items already at deficit 0 : {zero}/{n} = {zero/n:.3f} [{lo:.3f}, {hi:.3f}]")
        print(f"  TOTAL extra supporting passages needed across the sample: {sum(defs)}")
        print(f"  per item: mean {st.mean(defs):.2f}  median {st.median(defs):.1f}  max {max(defs)}")
        print(f"  per hop : bridge mean {st.mean(per_hop[0]):.2f}  final mean {st.mean(per_hop[1]):.2f}")
        hist = collections.Counter(defs)
        print(f"  deficit histogram: " +
              "  ".join(f"{d}:{hist[d]}" for d in sorted(hist)))
        out[f"f{f}_{tag}"] = dict(n=n, zero=zero, total=sum(defs),
                                  mean=st.mean(defs), median=st.median(defs),
                                  hist={str(a): b for a, b in sorted(hist.items())})

# what depth alone can fix, on the items judged to 100
print(f"\n{'='*70}\nwhat DEPTH alone fixes, n={len(qids_deep)} items judged to rank 99\n{'='*70}")
for f in (1, 2):
    need = 2*f+1
    fixed = still = never = 0
    for q in qids_deep:
        at20 = all(rj(q,h,20) >= need for h in (0,1))
        at100 = all(rj(q,h,100) >= need for h in (0,1))
        if at20: fixed += 0; still += 0
        if at100 and not at20: fixed += 1
        elif not at100: never += 1
    print(f"  f={f}: {fixed} items rescued by going 20->100, {never} still short at k=100 "
          f"({never/len(qids_deep):.1%} of the sample beyond BM25 depth entirely)")
    out[f"depth_f{f}"] = dict(rescued=fixed, still_short=never, n=len(qids_deep))

json.dump(out, open("results/h4a/retriever_requirement.json","w"), indent=2)
print("\n-> results/h4a/retriever_requirement.json")
