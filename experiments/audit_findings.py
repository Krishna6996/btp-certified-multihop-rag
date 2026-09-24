"""Audit: does every number quoted in results/FINDINGS.md match its source JSON?

Slides are built from FINDINGS.md, so a transcription error there becomes a
wrong number on a slide and, later, in a paper. This re-derives each headline
figure from the result file that produced it and fails loudly on a mismatch.

Run before any presentation or draft:  python experiments/audit_findings.py
Exit code is non-zero if anything disagrees.
"""
import json, os, sys

ok, bad = [], []

def J(p):
    return json.load(open(p)) if os.path.exists(p) else None

def check(label, quoted, actual, tol=0.0015):
    if actual is None:
        bad.append(f"{label}: NO SOURCE FILE"); return
    if abs(quoted - actual) <= tol:
        ok.append(f"{label}: {quoted} == {actual:.4f}")
    else:
        bad.append(f"{label}: FINDINGS says {quoted}, source says {actual:.4f}")

d = J("runs/h3_deep/h3_deep.json")
if d:
    for k, q in ((10, 0.027), (20, 0.070), (75, 0.110), (100, 0.110)):
        e = d["end_to_end"].get(f"f1_k{k}")
        check(f"H3 f=1 k={k}", q, e["both"] / e["n"] if e else None)
    e = d["end_to_end"].get("f2_k100")
    check("H3 f=2 k=100", 0.057, e["both"] / e["n"] if e else None)

a = J("results/h2/h2_analysis.json")
if a:
    check("H0 AUROC r_judge", 0.916, a["H0"]["auroc"]["r_judge"])
    check("H0 AUROC r_string", 0.875, a["H0"]["auroc"]["r_string"], 0.002)
    check("H0 AUROC corpus R", 0.540, a["H0"]["auroc"]["corpus_R"])
    check("H1 ratio", 0.905, a["H1"]["ratio"])

m = J("results/h2/m7_certified_correct.json")
if m:
    r = m["f1_k20_hop0"]; check("P(correct|cert) f1 k20 hop0", 0.971, r["cert_correct"] / r["certified"])
    r = m["f1_k20_hop1"]; check("P(correct|cert) f1 k20 hop1", 0.974, r["cert_correct"] / r["certified"])

c = J("results/h2/h3_armB_conjunction.json")
if c:
    e = c["f1_k10"]
    check("arm A H3 f=1 k=10", 0.027, e["A"] / e["n"])
    check("arm B H3 f=1 k=10", 0.070, e["B"] / e["n"])

w = J("results/h2/who_is_starved.json")
if w:
    check("starved zero-judge share", 0.66, w["starved_zero_judge"] / w["n"]["STARVED"], 0.005)

e7 = J("results/e7/conjunction.json")
if e7:
    check("E7 single f=1", 0.180, e7["f1"]["single"] / e7["f1"]["n"])
    check("E7 fused f=1", 0.200, e7["f1"]["fused"] / e7["f1"]["n"])

cv = J("results/h4a/corpus_vs_retrieval.json")
if cv:
    b = cv["buckets"]["f1"]
    check("soundly corpus-limited f=1", 0.053, b["corpus_limited"] / b["n"])

b = J("results/h2/h3_armB_deep.json")
if b:
    for k, qa, qb in ((10, 0.027, 0.070), (20, 0.070, 0.097),
                      (50, 0.090, 0.137), (75, 0.110, 0.153)):
        e = b.get(f"f1_k{k}")
        check(f"armA H3 f=1 k={k}", qa, e["A"] / e["n"] if e else None)
        check(f"armB H3 f=1 k={k}", qb, e["B"] / e["n"] if e else None)
    e = b.get("f1_k100")
    check("armA H3 f=1 k=100", 0.110, e["A"] / e["n"] if e else None)
    check("armB H3 f=1 k=100", 0.163, e["B"] / e["n"] if e else None)
    e = b.get("f2_k100"); check("armB H3 f=2 k=100", 0.110, e["B"] / e["n"] if e else None)
    e = b.get("f2_k75")
    check("armB H3 f=2 k=75", 0.103, e["B"] / e["n"] if e else None)

m9 = J("results/h2/m9_coincidence_law.json")
if m9:
    r = m9.get("depth 20->75 (n=300, measured)")
    check("M9 rule of thumb, depth 20->75 observed", 0.040, r["obs"] if r else None)

au = J("results/e5/certified_hijack_audit_n300.json")
if au:
    check("E5 n300 certified hijacks at f>=1", 8, au["certified_hijacks_f_ge_1"], 0)
    check("E5 n300 stability failures", 0, len(au["stability_failures"]), 0)
e5 = J("results/e5/controlled_decomposer_attack_bait_typed_adaptive2_n300.json")
if e5:
    check("E5 n300 certified attacked query-cells", 614, sum(c["runtime_cert"] for c in e5["table"] if c["f"] >= 1), 0)
print(f"PASS {len(ok)}")
for x in ok: print("  ok  ", x)
print(f"\nFAIL {len(bad)}")
for x in bad: print("  BAD ", x)
sys.exit(1 if bad else 0)
