"""Does H3's falsification survive RobustRAG's OWN prompt?

The prompt-fidelity arm violated its pre-registered prediction: RobustRAG's
released prompt certifies MORE than mine per hop (0.292 vs 0.235 at f=1,
exact McNemar p=0.0000). So my numbers are UNDERSTATED, not overstated, and
the direction argument in docs/PROMPT_FIDELITY.md is wrong.

That makes one question urgent, because H3 is the pre-registered headline and
it was falsified on MY prompt: does it stay falsified on THEIRS?

Computes the item-level conjunction (both hops certified at the same f) under
arm B, at the pre-registered k=10 and at k=20, against the frozen thresholds.
Same label rule and same offline_certified as every other number here.

No new API calls; reads the saved arm B answers.
"""
import json, collections, math, sys
sys.path.insert(0, "src"); sys.path.insert(0, "experiments")
import h2_measure_r as h2ref
from btp.metrics.qa import is_abstention, normalize_answer
from btp.theory.runtime import offline_certified, ABSTAIN
matches = h2ref.matches
MISSING = "\x00MISSING"

def wilson(k, n, z=1.96):
    if n == 0: return (0.0, 0.0)
    p=k/n; d=1+z*z/n; c=(p+z*z/(2*n))/d
    h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return (max(0.,c-h), min(1.,c+h))
def fmt(k, n):
    lo,hi=wilson(k,n); return f"{k:>3}/{n} = {k/n:.3f} [{lo:.3f}, {hi:.3f}]"
def mcnemar(b, c):
    from math import comb
    n=b+c
    if n==0: return 1.0
    lo=min(b,c); return min(1.0, 2*sum(comb(n,i) for i in range(lo+1))/2**n)
def label_of(ans, golds):
    if ans is None: return MISSING
    return ABSTAIN if (is_abstention(ans) or not ans.strip()) \
           else ("GOLD" if matches(ans, golds) else normalize_answer(ans))

B = {(d["key"], d["rank"]): d["answer"]
     for d in map(json.loads, open("runs/h3_prompt_fidelity/armB_ckpt.jsonl"))}
rows = [json.loads(l) for l in open("runs/h2_judge_n300/rows.jsonl")]

labsA, labsB = {}, {}
for r in rows:
    golds = [normalize_answer(a) for a in r["gold"]]
    la, lb = [], []
    for p in r["passages"][:20]:
        la.append(label_of(p["extract_answer"], golds))
        lb.append(label_of(B.get((r["key"], p["rank"])), golds))
    labsA[r["key"]] = la; labsB[r["key"]] = lb

items = sorted({r["qid"] for r in rows})
print(f"n items {len(items)}\n")
print("H3 END TO END: both hops certified at the same f. Frozen thresholds:")
print("  CONFIRMED >= 0.20   FALSIFIED < 0.10   (pre-registered at f=1, k=10)\n")
out = {}
for f in (1, 2):
    for k in (10, 20):
        def conj(L):
            return sum(1 for q in items
                       if all(offline_certified(
                           [x for x in L[f"{q}|{h}"][:k] if x is not MISSING],
                           "GOLD", f, "M") for h in (0, 1)))
        a, b = conj(labsA), conj(labsB)
        both = sum(1 for q in items
                   if all(offline_certified([x for x in labsA[f"{q}|{h}"][:k] if x is not MISSING],"GOLD",f,"M") for h in (0,1))
                   and all(offline_certified([x for x in labsB[f"{q}|{h}"][:k] if x is not MISSING],"GOLD",f,"M") for h in (0,1)))
        onlyA, onlyB = a - both, b - both
        p = mcnemar(onlyA, onlyB)
        n = len(items)
        star = "  <-- PRE-REGISTERED SETTING" if (f == 1 and k == 10) else ""
        print(f"f={f}, k={k}{star}")
        print(f"   A (my prompt)         {fmt(a, n)}")
        print(f"   B (RobustRAG's prompt) {fmt(b, n)}")
        print(f"   discordant A-only {onlyA}, B-only {onlyB}, exact McNemar p={p:.4f}")
        if f == 1 and k == 10:
            for nm, v in (("A", a), ("B", b)):
                lo, hi = wilson(v, n)
                verdict = ("CONFIRMED" if v/n >= 0.20 else
                           "FALSIFIED" if v/n < 0.10 else "INCONCLUSIVE")
                print(f"   -> H3 on arm {nm}: {v/n:.3f} [{lo:.3f}, {hi:.3f}]  **{verdict}**")
        print()
        out[f"f{f}_k{k}"] = dict(n=n, A=a, B=b, onlyA=onlyA, onlyB=onlyB, p=p)
json.dump(out, open("results/h2/h3_armB_conjunction.json","w"), indent=2)
print("-> results/h2/h3_armB_conjunction.json")
