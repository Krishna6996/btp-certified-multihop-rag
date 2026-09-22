"""M7: stability is not correctness. The reportable version.

The ledger marks M7 [MINE-CANDIDATE, needs redefinition]: the old "20-25%
certified wrong" figure was a scoring artifact and RobustRAG's tau cannot fire
on a wrong answer by construction, so the number could only ever have referred
to MY runtime certificate. The status note names the statistic that IS
reportable, and this computes it:

    P(correct | certified)  vs  P(correct | not certified)  vs  plurality accuracy

NON-CIRCULARITY. The certificate here is on the OBSERVED PLURALITY WINNER
(`offline_cert_f{f}@{k}`, which certifies whatever won), not on the gold answer
(`offline_cert_gold_f{f}@{k}`). Correctness is then checked against gold. The
two come from different places, so this is not the "15/15" circularity: the
certificate never sees the gold label.

This is the safety-relevant number. A certificate that fires often but is
frequently wrong is worse than useless, because it launders a wrong answer as
a guaranteed one.

No API calls.
"""
import json, math, collections

def wilson(k, n, z=1.96):
    if n == 0: return (0.0, 0.0)
    p=k/n; d=1+z*z/n; c=(p+z*z/(2*n))/d
    h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return (max(0.,c-h), min(1.,c+h))

def fmt(k, n):
    if n == 0: return f"  0/0   (no items)"
    lo,hi = wilson(k,n); return f"{k:>3}/{n:<3} = {k/n:.3f} [{lo:.3f}, {hi:.3f}]"

rows = [json.loads(l) for l in open("runs/h2_judge_n300/summary_rows.jsonl")]
out = {}
print("M7: P(correct | certified). Certificate is on the OBSERVED winner;")
print("correctness is checked against gold afterwards.\n")
for f in (1, 2):
    for k in (10, 20):
        print(f"--- f={f}, k={k} ---")
        for hop, hopname in ((0, "bridge"), (1, "final")):
            rs = [r for r in rows if r["hop"] == hop]
            n = len(rs)
            cert  = [r for r in rs if r[f"offline_cert_f{f}@{k}"]]
            uncert= [r for r in rs if not r[f"offline_cert_f{f}@{k}"]]
            # "correct" = the plurality winner was the gold answer
            c_ok = sum(1 for r in cert   if r[f"plurality_gold@{k}"])
            u_ok = sum(1 for r in uncert if r[f"plurality_gold@{k}"])
            p_ok = sum(1 for r in rs     if r[f"plurality_gold@{k}"])
            print(f"  {hopname:<7} certified    {len(cert):>3}/{n}   "
                  f"P(correct | certified)   {fmt(c_ok, len(cert))}")
            print(f"  {'':<7} uncertified  {len(uncert):>3}/{n}   "
                  f"P(correct | uncertified) {fmt(u_ok, len(uncert))}")
            print(f"  {'':<7} {'':<12} {'':<5}   "
                  f"plurality accuracy       {fmt(p_ok, n)}")
            out[f"f{f}_k{k}_hop{hop}"] = dict(
                n=n, certified=len(cert), cert_correct=c_ok,
                uncert=len(uncert), uncert_correct=u_ok, plurality_correct=p_ok)
        print()

# how often does a WRONG answer get certified, and what is it?
print("="*72)
print("Certified-wrong cases at f=1, k=20 (the safety-relevant failure)")
bad = [r for r in rows if r["offline_cert_f1@20"] and not r["plurality_gold@20"]]
print(f"  {len(bad)} of {sum(1 for r in rows if r['offline_cert_f1@20'])} certified queries "
      f"certified a NON-gold winner")
for r in bad[:10]:
    print(f"    {r['qid']}|{r['hop']}  n1={r['n1@20']} n2={r['n2@20']} "
          f"r_judge={r.get('r_judge@20')}")
out["certified_wrong_f1_k20"] = dict(
    n_wrong=len(bad), n_certified=sum(1 for r in rows if r["offline_cert_f1@20"]),
    cases=[{"key": r["qid"] + "|" + str(r["hop"]), "n1": r["n1@20"], "n2": r["n2@20"]}
           for r in bad])
json.dump(out, open("results/h2/m7_certified_correct.json","w"), indent=2)
print("\n-> results/h2/m7_certified_correct.json")
