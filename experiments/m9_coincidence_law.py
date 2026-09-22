"""M9, quantitative: how big must a per-hop gain be to move a conjunction?

Two experiments now show per-hop retrieval gains that do not coincide across
hops are nearly worthless end to end. That is an observation. This turns it
into an arithmetic requirement a retrieval paper can be held to.

Let S_h be the set of items certified on hop h, p_h = |S_h|/n, and let an
intervention add D_h (new items certified on hop h). If membership in D_0 and
D_1 is independent of membership in S_1 and S_0, the expected end-to-end gain
to first order is

    dE  ~=  p_1 * dp_0  +  p_0 * dp_1        (+ dp_0*dp_1, second order)

so with p_0 ~= p_1 ~= p, a per-hop gain buys only about 2*p of itself. At the
measured p ~= 0.25 that is a 4x discount: **you need +40pp per hop to get
+20pp end to end.**

Checked against both interventions measured, using their real per-item sets
rather than the approximation.
"""
import json, collections, sys
sys.path.insert(0,"src"); sys.path.insert(0,"experiments")
import h2_measure_r as h2ref
from btp.metrics.qa import is_abstention, normalize_answer
from btp.theory.runtime import offline_certified, ABSTAIN
matches=h2ref.matches; MISSING="\x00MISSING"
def label_of(a,g):
    if a is None: return MISSING
    return ABSTAIN if (is_abstention(a) or not a.strip()) else ("GOLD" if matches(a,g) else normalize_answer(a))

print("The law:  dE ~= p1*dp0 + p0*dp1 + dp0*dp1\n")
print(f"{'intervention':<34} {'p0':>6} {'p1':>6} {'dp0':>7} {'dp1':>7} {'dE pred':>9} {'dE obs':>8}")
print("-"*82)
rows_out={}

# ---- intervention 1: E7 augmentation + RRF, n=50, k=20, f=1 ----
E={d["hop"]:d for d in map(json.loads, open("runs/e7_aug/paired.jsonl"))}
n=50; need=3
S0={i for i in range(n) if E[0]["single"][i]>=need}; S1={i for i in range(n) if E[1]["single"][i]>=need}
T0={i for i in range(n) if E[0]["fused"][i] >=need}; T1={i for i in range(n) if E[1]["fused"][i] >=need}
p0,p1=len(S0)/n,len(S1)/n; d0,d1=(len(T0)-len(S0))/n,(len(T1)-len(S1))/n
pred=p1*d0+p0*d1+d0*d1; obs=(len(T0&T1)-len(S0&S1))/n
print(f"{'E7 augmentation (n=50, ceiling)':<34} {p0:>6.3f} {p1:>6.3f} {d0:>7.3f} {d1:>7.3f} {pred:>9.3f} {obs:>8.3f}")
rows_out["e7"]=dict(p0=p0,p1=p1,dp0=d0,dp1=d1,pred=pred,obs=obs)

# ---- intervention 2: depth 75 -> 100, n=300, f=1, MEASURED certificate ----
A={(d["key"],d["rank"]):d["answer"] for d in map(json.loads, open("runs/h3_deep/extract_ckpt.jsonl"))}
rows=[json.loads(l) for l in open("runs/h2_judge_n300/rows.jsonl")]
labs={}
for r in rows:
    g=[normalize_answer(x) for x in r["gold"]]
    labs[r["key"]]=[label_of(p["extract_answer"] if p["extract_answer"] is not None
                             else A.get((r["key"],p["rank"])), g) for p in r["passages"][:100]]
items=sorted({r["qid"] for r in rows}); n=len(items)
def cert(q,h,k,f=1):
    return offline_certified([x for x in labs[f"{q}|{h}"][:k] if x is not MISSING],"GOLD",f,"M")
for (ka,kb,lab) in ((75,100,"depth 75->100 (n=300, measured)"),
                    (20,75,"depth 20->75 (n=300, measured)"),
                    (10,20,"depth 10->20 (n=300, measured)")):
    S0={q for q in items if cert(q,0,ka)}; S1={q for q in items if cert(q,1,ka)}
    T0={q for q in items if cert(q,0,kb)}; T1={q for q in items if cert(q,1,kb)}
    p0,p1=len(S0)/n,len(S1)/n; d0,d1=(len(T0)-len(S0))/n,(len(T1)-len(S1))/n
    pred=p1*d0+p0*d1+d0*d1; obs=(len(T0&T1)-len(S0&S1))/n
    print(f"{lab:<34} {p0:>6.3f} {p1:>6.3f} {d0:>7.3f} {d1:>7.3f} {pred:>9.3f} {obs:>8.3f}")
    rows_out[lab]=dict(p0=p0,p1=p1,dp0=d0,dp1=d1,pred=pred,obs=obs)

print("\nThe requirement this implies, at the measured per-hop rates:")
for p in (0.20,0.25,0.30,0.35,0.45):
    need_dp = 0.20/(2*p)      # solve dE=0.20 for equal per-hop gains, first order
    print(f"  per-hop certification p={p:.2f}  ->  need dp = {need_dp:+.2f} PER HOP for +0.20 end to end"
          + ("   (impossible: exceeds 1-p)" if need_dp > 1-p else ""))
json.dump(rows_out, open("results/h2/m9_coincidence_law.json","w"), indent=2)
print("\n-> results/h2/m9_coincidence_law.json")
