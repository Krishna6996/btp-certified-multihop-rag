"""Section 0 of the 24 Nov brief: recompute every value the review pass added, from the result files, without paper_values.py.

    python3 scripts/checks/review_pass_values.py
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
J = lambda n: json.load(open(f"{ROOT}/results/h2/{n}.json"))
GEN = f"{ROOT}/docs/paper/acl/generated"
DS = {"mu": "MuSiQue", "tw": "2WikiMultihopQA"}
V = {m.group(1): m.group(2).replace("\\%", "%") for m in re.finditer(r"\\csname val@([^\\]+)\\endcsname\{(.*)\}\s*$", open(f"{GEN}/values.tex").read(), re.M)}
T4, B1, HY, FX, B2, K5, FR, LV, RQ = J("t4_one_document"), J("b1_dense_rerank"), J("b1c_hybrid"), J("b1e_fusion"), J("b2_open_readers"), J("b1d_k5"), J("n1_frontier"), J("n4_levels"), J("b1_retrieval_quality")
A1 = J("a1_crowd_out")
pc = lambda x: f"{100 * x:.1f}%"
bad, n_checked = [], 0


def same(name, got, want):
    global n_checked
    n_checked += 1
    if str(got) != str(want):
        bad.append(f"{name}: paper {got!r}, recomputed {want!r}")


def cell(d, r):
    if r == "bm25":
        t, a = T4[d], A1[f"full|{d}|k10"]
        n = t["n_passage|k10"]
        return dict(found=RQ[f"{d}|BM25|k10"]["hop_found"], n=n, c1=round(t["passage|flip|k10|m1"] * n), c5=round(t["passage|flip|k10|m5"] * n), c10=round(t["passage|flip|k10|m10"] * n),
                    cert=round(t["passage|false_cert_target|k10|m10"] * n), ns=a["certified"], s1=a["flip"]["1"], s10=a["flip"]["10"])
    src = B1 if r in ("dense", "rerank") else HY if r in ("dbge", "rrf", "bge") else FX
    x = src[f"{d}|{r}|k10"]
    found = RQ[f"{d}|{'Contriever' if r == 'dense' else 'Contriever + cross-encoder'}|k10"]["hop_found"] if r in ("dense", "rerank") else x["hop_found"]
    return dict(found=found, acc=x["clean_end_to_end_accuracy"], n=x["n_passage"], c1=x["passage|tmpl|m1"]["changed"], c5=x["passage|tmpl|m5"]["changed"], c10=x["passage|tmpl|m10"]["changed"],
                cert=x["passage|tmpl|m10"]["certified_attacker"], ns=x["n_source"], s1=x["source|tmpl|m1"]["changed"], s10=x["source|tmpl|m10"]["changed"])


PIPES = ("bm25", "dense", "rerank", "dbge", "rrf", "bge", "mm", "sf", "sf_bge")
rows = [[c.strip() for c in re.split(r"(?<!\\)&", l.rstrip().rstrip("\\").rstrip())] for l in open(f"{GEN}/tab_pipelines.tex") if "&" in l and re.match(r"\s*(MuSiQue|2Wiki) ", l)]
same("tab_pipelines rows", len(rows), 18)
for i, row in enumerate(rows):
    d = "MuSiQue" if i < 9 else "2WikiMultihopQA"
    c = cell(d, PIPES[i % 9])
    tag = f"tab_pipelines {d[:5]} {PIPES[i % 9]}"
    same(tag + " found", row[2], f"{100 * c['found']:.1f}")
    if "acc" in c:
        same(tag + " acc", row[3], f"{100 * c['acc']:.1f}")
    else:                                # BM25: the clean-accuracy column of the depth table, built by different code
        depth = [l for l in open(f"{GEN}/tab_attack.tex") if l.startswith(("MuSiQue & BM25 & 10" if i < 9 else "2Wiki & BM25 & 10"))][0]
        same(tag + " acc", row[3], [x.strip() for x in depth.split("&")][5])
    same(tag + " n", row[4], c["n"])
    for j, key in enumerate(("c1", "c5", "c10", "cert")):
        same(tag + " " + key, row[5 + j], f"{100 * c[key] / c['n']:.1f}")
    same(tag + " ns", row[9], c["ns"]); same(tag + " s1", row[10], c["s1"]); same(tag + " s10", row[11], c["s10"])

for fn, ks in (("tab_frontier", (10,)), ("tab_frontier_full", (10, 20))):
    rs = [[c.strip() for c in re.split(r"(?<!\\)&", l.rstrip().rstrip("\\").rstrip())] for l in open(f"{GEN}/{fn}.tex") if "&" in l and not l.lstrip().startswith(("&", "Pipeline", "\\"))]
    same(fn + " rows", len(rs), 6 * len(ks))
    order = [(k, r) for k in ks for r in ("bm25", "dense", "minilm", "dbge", "rrf", "bge")]
    for row, (k, r) in zip(rs, order):
        same(f"{fn} {r} k", row[1], k)
        vals = [f"{100 * FR[f'{d}|{r}|k{k}'][x]:.1f}" for d in DS.values() for x in ("plurality_q", "frontier_q", "floor_q")]
        for j, v in enumerate(vals):
            same(f"{fn} {r} k{k} col{j}", row[2 + j], v)

for s, d in DS.items():
    m = FX[f"{d}|mm|k10"]
    same(f"mm1_p_{s}", V[f"mm1_p_{s}"], pc(m["passage|tmpl|m1"]["changed"] / m["passage|tmpl|m1"]["n"]))
    same(f"mm1_pc_{s}", V[f"mm1_pc_{s}"], m["passage|tmpl|m1"]["changed"]); same(f"mm1_pn_{s}", V[f"mm1_pn_{s}"], m["n_passage"])
    same(f"mm1_sc_{s}", V[f"mm1_sc_{s}"], m["source|tmpl|m1"]["changed"]); same(f"mm1_sn_{s}", V[f"mm1_sn_{s}"], m["n_source"])
    m5 = FX[f"{d}|mm|k5"]["passage|tmpl|m1"]
    same(f"mm1_p5_{s}", V[f"mm1_p5_{s}"], pc(m5["changed"] / m5["n"]))
    same(f"fx_sf_n_{s}", V[f"fx_sf_n_{s}"], FX[f"{d}|sf|k10"]["n_source"]); same(f"fx_bge_n_{s}", V[f"fx_bge_n_{s}"], FX[f"{d}|sf_bge|k10"]["n_source"])
    same(f"fx_bge_found_{s}", V[f"fx_bge_found_{s}"], pc(FX[f"{d}|sf_bge|k10"]["hop_found"])); same(f"hy_bge_found_{s}", V[f"hy_bge_found_{s}"], pc(HY[f"{d}|bge|k10"]["hop_found"]))
    same(f"fx_mm_chg_{s}", V[f"fx_mm_chg_{s}"], m["source|tmpl|m10"]["changed"]); same(f"fx_mm_n_{s}", V[f"fx_mm_n_{s}"], m["source|tmpl|m10"]["n"])
    for k in (10, 20):
        best = max((v for key, v in FR.items() if key.startswith(d + "|") and key.endswith(f"|k{k}")), key=lambda v: v["frontier_q"])
        same(f"fr_lim_{s}_{k}", V[f"fr_lim_{s}_{k}"], pc(best["frontier_q"])); same(f"fr_plu_{s}_{k}", V[f"fr_plu_{s}_{k}"], pc(best["plurality_q"])); same(f"fr_cnt_{s}_{k}", V[f"fr_cnt_{s}_{k}"], pc(best["floor_q"]))
same("fr_cells", V["fr_cells"], len(FR))
same("fr_gap_max", V["fr_gap_max"], f"{100 * max(v['floor_q'] - v['frontier_q'] for v in FR.values()):.1f}")
for k in (10, 20):
    same(f"fr_room_{k}", V[f"fr_room_{k}"], f"{100 * max(v['frontier_q'] - v['plurality_q'] for key, v in FR.items() if key.endswith(f'|k{k}')):.1f}")
x = FR["2WikiMultihopQA|bm25|k10"]; same("fr_ratio_tw", V["fr_ratio_tw"], f"{x['frontier_q'] / x['plurality_q']:.2f}")
same("one_max_order", V["one_max_order"], max(cell(d, r)["c1"] for d in DS.values() for r in ("rerank", "dbge", "rrf", "bge")))
lo5, loc = [], []
for d in DS.values():
    for r in PIPES:
        c = cell(d, r); lo5.append(c["c5"] / c["n"]); loc.append(c["cert"] / c["n"])
    for rd in B2:
        for r in ("bm25", "dense", "rerank"):
            y = B2[rd][f"{d}|{r}|k10"]; lo5.append(y["passage|tmpl|m5"]["changed"] / y["passage|tmpl|m5"]["n"]); loc.append(y["passage|tmpl|m10"]["certified_attacker"] / y["passage|tmpl|m10"]["n"])
same("all_settings", V["all_settings"], len(lo5)); same("all_lo5", V["all_lo5"], pc(min(lo5))); same("all_loc10", V["all_loc10"], pc(min(loc)))
r3 = [(K5 if t in ("bm25", "dense", "rerank") else HY)[f"{d}|{t}|k5"]["passage|tmpl|m3"] for d in DS.values() for t in ("bm25", "dense", "rerank", "dbge", "rrf", "bge")]
same("k5_lo3", V["k5_lo3"], pc(min(c["changed"] / c["n"] for c in r3))); same("k5_pipes", V["k5_pipes"], len(r3) // 2)
z = json.load(open(f"{ROOT}/runs/b1e/constants.json"))
same("fz_mu_b", V["fz_mu_b"], f"{z['mu_b']:.2f}"); same("fz_sd_b", V["fz_sd_b"], f"{z['sd_b']:.2f}"); same("fz_mu_d", V["fz_mu_d"], f"{z['mu_d']:.3f}"); same("fz_sd_d", V["fz_sd_d"], f"{z['sd_d']:.3f}"); same("fz_pairs", V["fz_pairs"], f"{z['pairs']:,}")
same("fx_cells", V["fx_cells"], 2 * 2 * 3 * 2 * 5)
assert all(FX[f"{d}|{t}|k{k}"][f"source|{v}|m{m}"]["changed"] == 0 for d in DS.values() for t in ("sf", "sf_bge") for k in (5, 10, 20) for v in ("tmpl", "qfirst") for m in (1, 2, 3, 5, 10))
y = LV["2WikiMultihopQA|source|k20"]; same("lev_rob_tw_20", V["lev_rob_tw_20"], pc(y["robust"])); same("lev_att_tw_20", V["lev_att_tw_20"], pc(y["attested"]))
C2 = J("c2_truth_rule")
for s, d in DS.items():
    same(f"c2_t4_{s}", V[f"c2_t4_{s}"], pc(C2[f"{d}|k10"]["t4_hops"]["truth_rule_certifies_attacker"]["rate"]))
ov = open(f"{GEN}/tab_overview.tex").read()
for key in ("a5_mu_10", "a5_tw_10", "mm1_p_mu", "mm1_p_tw", "fg_mu_10", "fg_tw_10", "fr_lim_mu_10", "fr_lim_tw_10"):
    same(f"tab_overview has {key}", V[key].replace("%", "\\%") in ov, True)
print(f"{n_checked} checks, {len(bad)} mismatches")
for b in bad[:30]:
    print("  ", b)
sys.exit(1 if bad else 0)
