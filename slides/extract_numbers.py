"""Every number on the midterm slides, read from the result files that produced it.

Run from the repo root:  python slides/extract_numbers.py
Writes slides/deck_numbers.json, which build_deck.js reads. Nothing on a slide
is typed by hand; rerun this after any experiment lands and rebuild the deck.
"""
import json, glob, math, os, statistics as st

def wilson(k, n, z=1.96):
    if n == 0: return (0.0, 0.0)
    p = k / n; d = 1 + z*z/n; c = (p + z*z/(2*n)) / d
    h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / d
    return (max(0.0, c-h), min(1.0, c+h))

J = lambda p: json.load(open(p))
out = {}

# ---- setup and spend --------------------------------------------------------
calls = usd = 0
for p in glob.glob("runs/**/spend.jsonl", recursive=True):
    for l in open(p):
        try: d = json.loads(l)
        except Exception: continue
        calls += 1; usd += d.get("usd", 0.0)
oracle = J("results/h2/oracle_R_fts5.json")
out["setup"] = {"n_items": 300, "n_passages": oracle["n_passages"],
                "calls": calls, "usd": round(usd, 2)}

# ---- H0 / H1 ----------------------------------------------------------------
a = J("results/h2/h2_analysis.json")
h1ci = J("results/h2/h2_judge_n300.json")["H1_asymmetry"]["ratio_bootstrap_ci95"]
out["h0"] = {"auroc_judge": a["H0"]["auroc"]["r_judge"], "auroc_R": a["H0"]["auroc"]["corpus_R"]}
out["h1"] = {"bridge": a["H1"]["bridge"], "final": a["H1"]["final"], "ratio": a["H1"]["ratio"],
             "ci": h1ci}

# ---- H3 curve, both prompts, f = 1 ------------------------------------------
b = J("results/h2/h3_armB_deep.json")
ks = [10, 20, 30, 50, 75, 100]
out["h3"] = {"k": ks,
             "A": [b[f"f1_k{k}"]["A"] / b[f"f1_k{k}"]["n"] for k in ks],
             "B": [b[f"f1_k{k}"]["B"] / b[f"f1_k{k}"]["n"] for k in ks],
             "n": b["f1_k10"]["n"]}
n = out["h3"]["n"]
out["h3"]["A10_ci"] = wilson(b["f1_k10"]["A"], n)
out["h3"]["B10_ci"] = wilson(b["f1_k10"]["B"], n)
out["h3"]["B100_ci"] = wilson(b["f1_k100"]["B"], n)
out["h3"]["max_point"] = max(out["h3"]["A"] + out["h3"]["B"])

# ---- failure decomposition, f = 1, both hops summed -------------------------
m8 = J("results/h2/m8_robustness.json")
dec = []
for arm, lab in (("A", "Our prompt"), ("B", "RobustRAG prompt")):
    for k in (20, 75):
        s = {x: sum(m8[f"{arm}_f1_k{k}_hop{h}"][x] for h in (0, 1))
             for x in ("starved", "thin", "contested")}
        tot = sum(s.values())
        dec.append({"label": f"{lab}, k = {k}", **{x: s[x] / tot for x in s}, "failures": tot})
out["decomp"] = dec
cov = [v["coverage"] for v in m8.values()]
out["decomp_range"] = [min(cov), max(cov)]
fm = J("results/h2/h3_failure_modes.json")
out["oracle_ceiling_k20"] = fm["end_to_end"]["f1_k20"]["cf_both"] / fm["end_to_end"]["f1_k20"]["n"]

# ---- per-hop vs conjunction (E7) --------------------------------------------
e7 = J("results/e7/augmentation.json")["per_hop"]; c7 = J("results/e7/conjunction.json")["f1"]
out["e7"] = {"hop1": [e7["0"]["single"]["frac_ge3"], e7["0"]["fused"]["frac_ge3"]],
             "hop2": [e7["1"]["single"]["frac_ge3"], e7["1"]["fused"]["frac_ge3"]],
             "both": [c7["single"] / c7["n"], c7["fused"] / c7["n"]],
             "p_hop1": e7["0"]["sign_test"]["p"], "p_hop2": e7["1"]["sign_test"]["p"],
             "p_both": c7["p"], "n": c7["n"]}

# ---- support is scarce ------------------------------------------------------
R = [r["R_fts5_max"] for r in oracle["rows"]]
Rh = {h: sorted(r["R_fts5_max"] for r in oracle["rows"] if r["hop"] == h) for h in (0, 1)}
cvr = J("results/h4a/corpus_vs_retrieval.json")["buckets"]["f1"]
rows = [json.loads(l) for l in open("runs/h2_judge_n300/summary_rows.jsonl")]
w = J("results/h2/who_is_starved.json")
out["support"] = {"median_R_hop1": st.median(Rh[0]), "median_R_hop2": st.median(Rh[1]),
                  "corpus_limited": cvr["corpus_limited"] / cvr["n"],
                  "median_rj10": st.median(r["r_judge@10"] for r in rows),
                  "starved_zero_judge": w["starved_zero_judge"] / w["n"]["STARVED"]}
dc = J("results/h4a/depth_curve.json")["marginal"]
out["support"]["prec_top20"] = dc[0].get("frac_supporting") / dc[0].get("frac_string_hit")
out["support"]["prec_deep"] = dc[1].get("frac_supporting") / dc[1].get("frac_string_hit")

# ---- certified answers are right (M7), f = 1, k = 20 ------------------------
m7 = J("results/h2/m7_certified_correct.json")
out["m7"] = {h: {"cert": m7[f"f1_k20_hop{i}"]["cert_correct"] / m7[f"f1_k20_hop{i}"]["certified"],
                 "uncert": m7[f"f1_k20_hop{i}"]["uncert_correct"] / m7[f"f1_k20_hop{i}"]["uncert"],
                 "plural": m7[f"f1_k20_hop{i}"]["plurality_correct"] / m7[f"f1_k20_hop{i}"]["n"],
                 "ncert": m7[f"f1_k20_hop{i}"]["certified"]}
             for i, h in ((0, "hop1"), (1, "hop2"))}

# ---- controlled pool (S4, n = 300) ------------------------------------------
g = J("results/s4_n300/grid.json")
out["s4"] = {"r": [1, 2, 3, 4, 5],
             "f1": [next(c["measured_coverage"] for c in g["grid"] if c["r"] == r and c["f"] == 1) for r in range(1, 6)],
             "f2": [next(c["measured_coverage"] for c in g["grid"] if c["r"] == r and c["f"] == 2) for r in range(1, 6)],
             "agree": sum(1 for c in g["grid"] if (c["measured_coverage"] > 0.5) == (c["predicted"] > 0.5)),
             "cells": len(g["grid"]), "n": len(g["items"])}

# ---- adversarial: n = 300 if it has landed, else the n = 25 pilot -----------
cand = "results/e5/controlled_decomposer_attack_bait_typed_adaptive2_n300.json"
src = cand if os.path.exists(cand) else "results/e5/pilot_n25/controlled_decomposer_attack_bait_typed_adaptive2.json"
t = J(src)["table"]; na = t[0]["n"]
att = [c for c in t if c["f"] >= 1]
out["adv"] = {"n": na, "pilot": na < 100, "source": src,
              "vanilla_min": min(c["vanilla_hijack"] for c in att) / na,
              "vanilla_max": max(c["vanilla_hijack"] for c in att) / na,
              "cert_under_attack": sum(c["runtime_cert"] for c in att),
              "hijack_given_cert": sum(c["hijack_given_cert"] for c in att),
              "iso_r1f2": next(c["iso_hijack"] for c in t if c["r"] == 1 and c["f"] == 2) / na,
              "van_r1f2": next(c["vanilla_hijack"] for c in t if c["r"] == 1 and c["f"] == 2) / na,
              "iso_min_r3": min(c["iso_hijack"] for c in att if c["r"] >= 3) / na,
              "iso_max_r3": max(c["iso_hijack"] for c in att if c["r"] >= 3) / na}
aud = "results/e5/certified_hijack_audit_n300.json"
if na >= 300 and os.path.exists(aud):
    A = J(aud)
    out["adv"]["stability_failures"] = len(A["stability_failures"])
    out["adv"]["preexisting_target"] = A["certified_hijacks_f_ge_1"] - len(A["stability_failures"])

json.dump(out, open("slides/deck_numbers.json", "w"), indent=1)
print(json.dumps(out, indent=1, default=str)[:3200])
