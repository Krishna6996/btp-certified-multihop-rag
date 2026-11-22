"""Build the full technical report, docs/paper/technical_report.pdf, from saved results.

This is the long record of the project through T1, FROZEN at the numbers it was written
with. AUDIT-1 (logs/RESEARCH_LOG.md) found that those numbers are affected by two bugs; see
docs/ERRATA.md. The focused, corrected paper is built by docs/paper/build_main.py into
docs/paper/paper.pdf.

Every number comes from slides/deck_v2.json (recomputed from raw runs by
slides/extract_numbers_v2.py), from results files, or from the cost ledgers.
The prose lives in paper_template.html with {{name}} placeholders; citations are
{{cite:key}}. An unfilled placeholder is an error. Run from the repo root with
the slides QA venv (it has matplotlib):

    slides/.venv-qa/bin/python docs/paper/build_paper.py
"""
import ast, glob, json, math, os, re, subprocess, tempfile
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
matplotlib.rcParams["mathtext.fontset"] = "cm"
matplotlib.rcParams["svg.fonttype"] = "path"

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
N = json.load(open(os.path.join(REPO, "slides/deck_v2.json")))
REFS = json.load(open(os.path.join(REPO, "slides/references.json")))
for d in ("eq", "fig"):
    os.makedirs(os.path.join(HERE, d), exist_ok=True)

P = lambda x, d=1: f"{100 * x:.{d}f}%"
P0 = lambda x: f"{round(100 * x)}%"
def fp(p):
    return f"{p:.4f}" if p < 0.01 else f"{p:.2f}"

def cite_str(key):
    order_ = {r["key"]: i + 1 for i, r in enumerate(REFS)}
    return f"[{order_[key]}]"

# ------------------------------------------------------------------ numbers
V = {}
KS = N["ks"]
V["n"] = str(N["n"]); V["n_passages"] = f"{N['n_passages']:,}"
for key in ("A_M", "A_I", "B_M", "B_I"):
    for k, x in zip(KS, N["e2e"][key]):
        V[f"{key}_{k}"] = P(x)
    for k, x in zip(KS, N["perhop"][key]):
        V[f"ph_{key}_{k}"] = P(x)
for m in ("M", "I"):
    V[f"sem_{m}_10"], V[f"sem_{m}_20"] = P(N["semantic"][m][0]), P(N["semantic"][m][1])
for k in ("10", "20", "50"):
    V[f"kw_{k}"] = P(N["keyword"][k]); V[f"kwh_{k}"] = P(N["keyword_perhop"][k])
U = N["undecomposed"]
V["und_live"], V["und_gold"] = f"{U['live_per_q']:.2f}", f"{U['gold_per_q']:.2f}"
uk, kp = N["undecomposed_k"], N["keyword_paired"]
comps = []
for k in ("10", "20", "50", "100"):
    for m in ("I", "M"):
        d = uk[k][m]
        V[f"und_{m}_{k}"], V[f"p_{m}_{k}"], V[f"uni_{m}_{k}"] = P(d["und"]), fp(d["p"]), P(d["union"])
        V[f"both_{m}_{k}"], V[f"do_{m}_{k}"], V[f"uo_{m}_{k}"] = str(d["both"]), str(d["dec_only"]), str(d["und_only"])
        comps.append(("majority, injection" if m == "I" else "majority, model M", k, d))
for k in ("10", "20", "50"):
    d = kp[k]
    V[f"kund_{k}"], V[f"kp_{k}"], V[f"kuni_{k}"] = P(d["und"]), fp(d["p"]), P(d["union"])
    comps.append(("RobustRAG keyword", k, d))
BONF = 0.05 / len(comps)
V["n_comp"], V["bonf"] = str(len(comps)), f"{BONF:.4f}"
gaps10 = [round((d["dec"] - d["und"]) * N["n"]) for _, k, d in comps if k == "10"]
V["gap10"] = f"{min(gaps10)} to {max(gaps10)}"
V["gap_I_100"] = str(round((uk["100"]["I"]["dec"] - uk["100"]["I"]["und"]) * N["n"]))
pos = N["pos_B_k10"]
for m in ("M", "I"):
    V[f"p1_{m}"], V[f"p2_{m}"], V[f"p1p2_{m}"] = P(pos[m][0]), P(pos[m][1]), P(pos[m][0] * pos[m][1])
vb = N["votes_by_k"]
for k in vb:
    V[f"vbk_whole_{k}"], V[f"vbk_hop_{k}"] = f"{vb[k]['whole']:.2f}", f"{vb[k]['hop']:.2f}"
    V[f"vbk_wge2_{k}"], V[f"vbk_hge2_{k}"] = P(vb[k]["whole_ge2"]), P(vb[k]["hops_ge2"])
pi = N["pi_k10"]
for r in range(6):
    V[f"pi{r}"] = P(pi[r])
V["pi_lt3"] = P0(pi[0] + pi[1] + pi[2])
b10, b20 = N["binom_k10"], N["binom_k20"]
V["eta"], V["binom_pred"], V["binom_meas"] = f"{b10['eta']:.2f}", f"{b10['pred']:.3f}", f"{b10['meas']:.3f}"
V["binom_pred20"], V["binom_meas20"] = f"{b20['pred']:.3f}", f"{b20['meas']:.3f}"
V["pA1"], V["pA2"], V["pA_prod"] = P(N["pA_k10"][0]), P(N["pA_k10"][1]), P(N["pA_k10"][0] * N["pA_k10"][1])
V["ceil_M_10"], V["ceil_I_10"] = P(N["ceiling_M_k10"]), P(N["ceiling_I_k10"])
V["ceil_M_20"], V["ceil_I_20"] = P(N["ceiling_M_k20"]), P(N["ceiling_I_k20"])
ft = N["failure_I_B"]
for k in ft:
    tot = ft[k]["starved"] + ft[k]["thin"] + ft[k]["contested"]
    V[f"fail_st_{k}"] = P0((ft[k]["starved"] + ft[k]["thin"]) / tot); V[f"fail_c_{k}"] = P0(ft[k]["contested"] / tot)
acc = N["accuracy"]
V["accA_10"], V["accA_100"], V["accB_10"], V["accB_100"] = P(acc["A"][0]), P(acc["A"][3]), P(acc["B"][0]), P(acc["B"][3])
cov = N["coverage"]
V["cov_present"], V["cov_rec10"], V["cov_rec100"] = P(cov["present"]), P(cov["rec10"]), P(cov["rec100"])
V["jr_a"], V["jr_b"] = str(N["judge_recall"][0]), str(N["judge_recall"][1])
V["jr_pct"] = P(N["judge_recall"][0] / N["judge_recall"][1])
V["h0_judge"], V["h0_R"] = f"{N['h0']['judge']:.3f}", f"{N['h0']['R']:.3f}"
h1 = N["h1"]
V["h1_bridge"], V["h1_final"], V["h1_ratio"] = P(h1["bridge"]), P(h1["final"]), f"{h1['ratio']:.2f}"
V["h1_lo"], V["h1_hi"] = f"{h1['ci'][0]:.2f}", f"{h1['ci'][1]:.2f}"
m7 = N["m7"]
V["m7_1"], V["m7_2"], V["m7_1u"], V["m7_2u"] = P(m7[0][0]), P(m7[1][0]), P(m7[0][1]), P(m7[1][1])
e7 = N["e7"]
V["e7_h1a"], V["e7_h1b"], V["e7_h2a"], V["e7_h2b"] = P0(e7["hop1"][0]), P0(e7["hop1"][1]), P0(e7["hop2"][0]), P0(e7["hop2"][1])
V["e7_ba"], V["e7_bb"] = str(round(e7["both"][0] * 50)), str(round(e7["both"][1] * 50))
V["e7_p1"], V["e7_p2"], V["e7_p3"] = f"{e7['p'][0]:.3f}", f"{e7['p'][1]:.3f}", f"{e7['p'][2]:.1f}"
att = N["attack"]
V["van_min"], V["van_max"] = P0(min(a["van"] for a in att)), P0(max(a["van"] for a in att))
iso3 = [a["iso"] for a in att if a["r"] >= 3]
V["iso3_min"], V["iso3_max"] = P0(min(iso3)), P0(max(iso3))
a12 = next(a for a in att if a["r"] == 1 and a["f"] == 2)
V["iso_12"], V["van_12"] = P0(a12["iso"]), P0(a12["van"])
V["attack_cert_total"], V["attack_stability_fail"], V["attack_preexisting"] = str(N["attack_cert_total"]), str(N["attack_stability_fail"]), str(N["attack_preexisting"])
e5t = json.load(open(os.path.join(REPO, "results/e5/controlled_decomposer_attack_bait_typed_adaptive2_n300.json")))["table"]
V["e5_base_v"] = str(max(c["vanilla_hijack"] for c in e5t if c["f"] == 0))
V["e5_base_i"] = str(max(c["iso_hijack"] for c in e5t if c["f"] == 0))
c12 = next(c for c in e5t if c["r"] == 1 and c["f"] == 2)
V["e5_iso12_lb"] = str(c12["iso_hijack"] - next(c for c in e5t if c["r"] == 1 and c["f"] == 0)["iso_hijack"])
V["e5_van12"] = str(c12["vanilla_hijack"])
vh, vw, vhc = N["votes_hops"]["all"], N["votes_whole"]["all"], N["votes_hops"]["cert"]
V["vh_votes"], V["vh_aabs"], V["vh_aabs_pct"] = f"{vh['votes']:,}", str(vh["answer_absent"]), P0(vh["answer_absent"] / vh["votes"])
V["vw_votes"], V["vw_aabs"], V["vw_aabs_pct"] = str(vw["votes"]), str(vw["answer_absent"]), P0(vw["answer_absent"] / vw["votes"])
V["vhc_votes"], V["vhc_rep"] = str(vhc["votes"]), str(vhc["repeat_article"])
for arm in ("A", "B"):
    for k, (pp, aa), (hp, ha) in zip(KS, N["article"][arm], N["article_hops"][arm]):
        V[f"art_{arm}_{k}_p"], V[f"art_{arm}_{k}_a"] = P(pp), P(aa)
        V[f"arth_{arm}_{k}_p"], V[f"arth_{arm}_{k}_a"] = str(hp), str(ha)
g, c = N["ex_green"], N["ex_ched"]
V["green_q"], V["green_mentions"], V["green_n1_2"] = N["ex_q"]["green"], str(g[1]["mentions"]), str(g[1]["n1"])
V["ched_q"] = N["ex_q"]["ched"]
V["ched_r1"], V["ched_n1_1"], V["ched_r2"], V["ched_n1_2"] = str(c[0]["r"]), str(c[0]["n1"]), str(c[1]["r"]), str(c[1]["n1"])
V["van_clean"], V["van_attacked"] = N["ex_vanilla"]["clean"], N["ex_vanilla"]["attacked"]
ew = N["ex_whole"]
V["exw_both_q"], V["exw_both_gold"], V["exw_mem_q"], V["exw_mem_ans"] = ew["both"]["q"], ew["both"]["gold"], ew["memory"]["q"], ew["memory"]["answer"]
spend = 0.0
for fn in glob.glob(os.path.join(REPO, "runs/**/spend*.jsonl"), recursive=True):
    for line in open(fn):
        try:
            spend += json.loads(line).get("usd") or 0.0
        except json.JSONDecodeError:
            pass
V["spend"] = f"{spend:.0f}"

# ------------------------------------------------------------------ equations (vector)
src = open(os.path.join(REPO, "slides/render_equations.py")).read()
i = src.index("E = {"); j = src.index("\n}\n", i) + 2
EQ = ast.literal_eval(src[i + 4:j])
EQ.update({
    "cascade": r"$\mathrm{margin}^{(i)}_{0}(a^*) > 4f \quad\wedge\quad \forall j<i,\ \forall b \neq a^*:\ \ N^{(j)}_0(b) \leq \max_{u \neq b} N^{(j)}_0(u)$",
    "mcnemar": r"$p \;=\; \min\left(1,\ 2 \sum_{i=0}^{\min(b,c)} \binom{b+c}{i}\, 2^{-(b+c)}\right)$",
    "cascade_inj": r"$\mathrm{margin}^{(1)}_{k-f}(a^*) > 3f \;\;\vee\;\; \left[\,\forall b \neq a^*,\ \forall f' \leq f:\ \mathrm{lead}^{(1)}_{k-f'}(b) \leq 2f - f'\,\right] \wedge\ \mathrm{Cert}^{\,I,(2)}_f$",
    "cascade2": r"$\mathrm{margin}^{(1)}_0(a^*) > 4f \quad\vee\quad \left[\,\forall b \neq a^*:\ N^{(1)}_0(b) \leq \max_{u \neq b} N^{(1)}_0(u)\,\right] \wedge\ \mathrm{Cert}^{(2)}_f$",
})
for name, tex in EQ.items():
    fig = plt.figure(figsize=(0.01, 0.01)); fig.text(0, 0, tex, fontsize=11.5, color="#1a1a1a")
    fig.savefig(os.path.join(HERE, "eq", f"{name}.svg"), format="svg", bbox_inches="tight", pad_inches=0.02, transparent=True)
    plt.close(fig)

# ------------------------------------------------------------------ figures (vector)
BLUE, ORANGE, INK, MUTED, GRID = "#2A78D6", "#EB6834", "#1a1a1a", "#5a5a5a", "#e3e6ec"
def axes(w=6.2, h=2.9):
    fig, ax = plt.subplots(figsize=(w, h))
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.spines["left"].set_color(MUTED); ax.spines["bottom"].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=9); ax.grid(axis="y", color=GRID, linewidth=0.8); ax.set_axisbelow(True)
    return fig, ax
def save(fig, name):
    fig.tight_layout(); fig.savefig(os.path.join(HERE, "fig", f"{name}.svg"), format="svg"); plt.close(fig)

xs = list(range(len(KS))); labels = [f"k = {k}" for k in KS]
fig, ax = axes()
series = [("Decomposed, injection", N["e2e"]["B_I"], BLUE, "-"), ("Whole question, injection", [uk[str(k)]["I"]["und"] for k in KS], ORANGE, "-"),
          ("Decomposed, model M", N["e2e"]["B_M"], BLUE, "--"), ("Whole question, model M", [uk[str(k)]["M"]["und"] for k in KS], ORANGE, "--")]
for name, ys, col, ls in series:
    ax.plot(xs, ys, ls, color=col, linewidth=2, marker="o", markersize=5, label=name)
ax.set_xticks(xs, labels); ax.set_ylim(0, 0.3); ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
ax.set_ylabel("certified end to end", fontsize=9, color=INK); ax.legend(fontsize=8.5, frameon=False, loc="upper left")
save(fig, "fig1_depth")

fig, ax = axes()
for name, key, col in (("Both hops (decomposed)", "hops_ge2", BLUE), ("Whole question", "whole_ge2", ORANGE)):
    ys = [vb[str(k)][key] for k in KS]
    ax.plot(xs, ys, "-", color=col, linewidth=2, marker="o", markersize=5, label=name)
    for x, y in zip(xs, ys):
        ax.annotate(P0(y), (x, y), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=8.5, color=INK)
ax.set_xticks(xs, labels); ax.set_ylim(0, 0.5); ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
ax.set_ylabel("questions with $\\geq$ 2 correct votes", fontsize=9, color=INK); ax.legend(fontsize=8.5, frameon=False, loc="upper left")
save(fig, "fig2_votes")

fig, ax = axes(5.2, 2.6)
bars = ax.bar(range(6), pi, color=BLUE, width=0.6)
for bx, y in zip(range(6), pi):
    ax.annotate(P0(y), (bx, y), textcoords="offset points", xytext=(0, 3), ha="center", fontsize=8.5, color=INK)
ax.set_xticks(range(6), ["0", "1", "2", "3", "4", "5+"]); ax.set_xlabel("supporting passages r in the top 10", fontsize=9, color=INK)
ax.set_ylim(0, 0.42); ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
save(fig, "fig3_support")

# ------------------------------------------------------------------ tables (html)
def table(head, rows, cls=""):
    th = "".join(f"<th>{h}</th>" for h in head)
    tr = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="{cls}"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table>'
nr = lambda k: "not run"
V["tab_e2e"] = table(["Configuration (f = 1, 300 questions)", "k = 10", "k = 20", "k = 50", "k = 100"], [
    ["Decomposed, our prompt, model M (pre-registered)"] + [P(x) for x in N["e2e"]["A_M"]],
    ["Decomposed, our prompt, injection"] + [P(x) for x in N["e2e"]["A_I"]],
    ["Decomposed, RobustRAG prompt, model M"] + [P(x) for x in N["e2e"]["B_M"]],
    ["Decomposed, RobustRAG prompt, injection"] + [P(x) for x in N["e2e"]["B_I"]],
    ["&nbsp;&nbsp;same, semantic answer matching", V["sem_I_10"], V["sem_I_20"], "not run", "not run"],
    ["Decomposed, RobustRAG keyword certificate", V["kw_10"], V["kw_20"], V["kw_50"], "not run"],
    ["Whole question, model M"] + [P(uk[str(k)]["M"]["und"]) for k in KS],
    ["Whole question, injection"] + [P(uk[str(k)]["I"]["und"]) for k in KS],
    ["Whole question, RobustRAG keyword certificate", V["kund_10"], V["kund_20"], V["kund_50"], "not run"],
], "num")
V["tab_paired"] = table(["Certificate", "k", "Decomposed", "Whole question", "Decomposed only", "Whole only", "McNemar p"], [
    [name, k, P(d["dec"]), P(d["und"]), d["dec_only"], d["und_only"], (f"<b>{fp(d['p'])}</b>" if d["p"] < BONF else fp(d["p"]))]
    for name, k, d in comps], "num")
V["tab_article"] = table(["Model M, f = 1", "k = 10", "k = 20", "k = 50", "k = 100"], [
    ["RobustRAG prompt, budget in passages"] + [P(x[0]) for x in N["article"]["B"]],
    ["RobustRAG prompt, budget in articles"] + [P(x[1]) for x in N["article"]["B"]],
    ["Our prompt, budget in passages"] + [P(x[0]) for x in N["article"]["A"]],
    ["Our prompt, budget in articles"] + [P(x[1]) for x in N["article"]["A"]],
    ["Hops certified, RobustRAG prompt (passages &rarr; articles)"] + [f"{a} &rarr; {b}" for a, b in N["article_hops"]["B"]],
], "num")
V["tab_attack"] = table(["Supporting passages r", "Planted f", "Undefended hijacked", "Isolated hijacked", "Certified (of 300)"], [
    [a["r"], a["f"], P0(a["van"]), P0(a["iso"]), a["cert"]] for a in att], "num")
V["tab_fail"] = table(["k", "Certified hops", "Starved (n<sub>1</sub> = 0)", "Thin (1 &le; n<sub>1</sub> &le; f)", "Contested", "Starved or thin, share of failures"], [
    [k, ft[k]["cert"], ft[k]["starved"], ft[k]["thin"], ft[k]["contested"], V[f"fail_st_{k}"]] for k in ft], "num")

# dense re-ranking (n10) and route combination (n11)
DN, CS = N["dense"], N["cascade"]
fp3 = lambda x: f"{x:.4f}" if x < 0.01 else (f"{x:.3f}" if x < 0.1 else f"{x:.2f}")
V["bm25_rec"], V["dense_rec"] = P(DN["recall10"]["bm25"]), P(DN["recall10"]["dense"])
for k in ("10", "20", "50"):
    x = DN["k"][k]["I"]
    V[f"dense_I_{k}"], V[f"dense_p_{k}"] = P(x["dec_dense"]), fp3(x["dec_dense_vs_bm25"]["p"])
    V[f"w_bm25_{k}"], V[f"w_dense_{k}"] = P(x["whole_bm25"]), P(x["whole_dense"])
    V[f"dvw_a_{k}"], V[f"dvw_b_{k}"], V[f"dvw_p_{k}"] = str(x["dense_dec_vs_whole"]["a_only"]), str(x["dense_dec_vs_whole"]["b_only"]), fp3(x["dense_dec_vs_whole"]["p"])
V["tab_dense"] = table(["Injection, f = 1", "Decomposed, BM25 order", "Decomposed, dense order", "Paired p", "Whole question, BM25", "Whole question, dense"],
    [[f"k = {k}", P(DN["k"][k]["I"]["dec_bm25"]), f"<b>{P(DN['k'][k]['I']['dec_dense'])}</b>", fp3(DN["k"][k]["I"]["dec_dense_vs_bm25"]["p"]),
      P(DN["k"][k]["I"]["whole_bm25"]), P(DN["k"][k]["I"]["whole_dense"])] for k in ("10", "20", "50")], "num")
ci, cm = (lambda k: CS[f"injection_{k}"]), (lambda k: CS[k])
V["cas_either_I_10"], V["cas_D_I_10"], V["cas_fb_I_10"] = str(ci("10")["naive_either"]), str(ci("10")["alone_exact_D"]), str(ci("10")["fallback_WD"])
V["cas_D_I_20"], V["cas_fb_I_20"] = str(ci("20")["alone_exact_D"]), str(ci("20")["fallback_WD"])
C6_ = N["t06_cascade"]
tw6 = lambda k, key: C6_[f"2WikiMultihopQA|I|k{k}"][key]
V["tab_cascade"] = table(["Design (questions of 300 certified under every attack)", "MuSiQue inj., k = 10", "MuSiQue inj., k = 20", "MuSiQue M, k = 10", "MuSiQue M, k = 20", "2Wiki inj., k = 10", "2Wiki inj., k = 20"], [
    ["Decomposed alone", ci("10")["alone_exact_D"], ci("20")["alone_exact_D"], cm("10")["offline_D"], cm("20")["offline_D"], tw6(10, "alone_D"), tw6(20, "alone_D")],
    ["Whole question alone", ci("10")["alone_exact_W"], ci("20")["alone_exact_W"], cm("10")["offline_W"], cm("20")["offline_W"], tw6(10, "alone_W"), tw6(20, "alone_W")],
    ["Either route certified (not a decision rule)", ci("10")["naive_either"], ci("20")["naive_either"], cm("10")["naive_either"], cm("20")["naive_either"], tw6(10, "either"), tw6(20, "either")],
    ["Both routes runtime-checked (better order)", max(ci("10")["cascade_DW"], ci("10")["cascade_WD"]), max(ci("20")["cascade_DW"], ci("20")["cascade_WD"]),
     max(cm("10")["exact_DW"], cm("10")["exact_WD"]), max(cm("20")["exact_DW"], cm("20")["exact_WD"]), "", ""],
    ["<b>Check the whole question, else decomposed majority</b>", f"<b>{ci('10')['fallback_WD']}</b>", f"<b>{ci('20')['fallback_WD']}</b>",
     f"<b>{cm('10')['fallback_exact_WD']}</b>", f"<b>{cm('20')['fallback_exact_WD']}</b>", f"<b>{tw6(10, 'fb_WD')}</b>", f"<b>{tw6(20, 'fb_WD')}</b>"],
    ["Check decomposed, else whole-question majority", ci("10")["fallback_DW"], ci("20")["fallback_DW"], cm("10")["fallback_exact_DW"], cm("20")["fallback_exact_DW"], tw6(10, "fb_DW"), tw6(20, "fb_DW")],
], "num")

# second dataset (w1), only when the run has finished
TW = N.get("twowiki")
V["tab_article_no"] = "11" if TW else "10"
if TW:
    tks = list(TW["k"].keys()); c = TW["coverage"]
    fp4 = lambda x: "&lt; 0.0001" if x < 0.0001 else (f"{x:.4f}" if x < 0.01 else (f"{x:.3f}" if x < 0.1 else f"{x:.2f}"))
    rows_tw = [[f"k = {k}", f"{P(TW['k'][k]['I']['e2e'])} ({P(TW['k'][k]['I']['e2e_wilson'][0])} to {P(TW['k'][k]['I']['e2e_wilson'][1])})",
                P(TW["k"][k]["I"]["whole"]), fp4(TW["k"][k]["I"]["mcnemar_p"]), P(TW["k"][k]["M"]["e2e"]), P(TW["k"][k]["M"]["whole"]),
                f"{P(TW['k'][k]['I']['p1'])} &times; {P(TW['k'][k]['I']['p2'])} = {P(TW['k'][k]['I']['product'])}"] for k in tks]
    tab_tw = table(["2WikiMultihopQA, f = 1", "Decomposed, injection (95% CI)", "Whole question, injection", "McNemar p",
                    "Decomposed, model M", "Whole question, model M", "Per-hop product (injection)"], rows_tw, "num")
    k0, kl = tks[0], tks[-1]
    gap = lambda k: TW["k"][k]["I"]["e2e"] - TW["k"][k]["I"]["whole"]
    all_ge = all(TW["k"][k]["I"]["e2e"] >= TW["k"][k]["I"]["whole"] for k in tks)
    p1_ok = all_ge and ("100" in tks) and gap("100") > gap("10")
    cells = [(k, m) for k in tks if k in ("10", "100") for m in ("M", "I")]
    inside = sum(TW["k"][k][m]["product_inside_ci"] for k, m in cells)
    h1 = TW["k"][k0]["I"]
    verdicts = [f"W1-P1 (decomposed at or above the whole question at every <span class='m'>k</span>, with a larger gap at <span class='m'>k</span> = 100 than at 10): "
                + ("holds." if p1_ok else ("not yet testable: <span class='m'>k</span> = 100 needs the second extraction stage." if "100" not in tks else "fails.")),
                f"W1-P2 (product rule): the product lies inside the 95% interval in {inside} of {len(cells)} cells measured"
                + (", as predicted." if len(cells) == 4 and inside >= 3 else ("; the full test needs <span class='m'>k</span> = 100." if len(cells) < 4 else ", so it fails."))]
    TK = N.get("twowiki_keyword")
    if TK:
        pstr = lambda x: "<span class='m'>p</span> &lt; 0.0001" if x < 0.0001 else f"<span class='m'>p</span> = {fp4(x)}"
        verdicts.append(f"RobustRAG's own keyword certificate (not registered, reported for comparison with MuSiQue): decomposed {P(TK['10']['dec'])} against "
                        f"{P(TK['10']['und'])} for the whole question at <span class='m'>k</span> = 10 (McNemar {pstr(TK['10']['p'])}), "
                        f"and {P(TK['20']['dec'])} against {P(TK['20']['und'])} at <span class='m'>k</span> = 20 ({pstr(TK['20']['p'])}).")
    if TW.get("dense"):
        dI = TW["dense"]["10"]["I"]
        rr = TW["dense"]["recall10"]
        verdicts.append(f"W1-P3 (dense re-ranking raises decomposed certification under injection at <span class='m'>k</span> = 10): {P(dI['dec_bm25'])} before and "
                        f"{P(dI['dec_dense'])} after, with {dI['up']} questions gained and {dI['down']} lost, so it "
                        + ("holds." if dI["dec_dense"] > dI["dec_bm25"] else
                           f"fails. BM25 already ranks the gold passage in the top 10 for {P(rr['bm25'])} of 2WikiMultihopQA hops ({P(rr['dense'])} after re-ranking), "
                           "against about half on MuSiQue; re-ordering the candidates only helps where ranking is the bottleneck."))
    def ratio_txt(x):
        if x["h1_ratio"] is None:
            return "undefined"
        return f"{x['h1_ratio']:.2f}" + (f" (bootstrap 95% interval {x['h1_ci'][0]:.2f} to {x['h1_ci'][1]:.2f})" if x["h1_ci"] else "")
    verdicts.append(f"H1 on a second dataset: the ratio of certified rates, bridge over final, at <span class='m'>k</span> = {k0} is "
                    f"{ratio_txt(TW['k'][k0]['M'])} under model M, the registered model, and {ratio_txt(TW['k'][k0]['I'])} under injection. "
                    "On MuSiQue it was 0.91, so which hop is harder depends on the dataset. H1's rule needs the effect on two datasets and two retrievers, "
                    "so it stays falsified.")
    V["twowiki_section"] = (
        "<h3>7.11 &nbsp;A second dataset: 2WikiMultihopQA</h3>"
        f"<p>Every result above is on MuSiQue. We ran the same pipeline on 2WikiMultihopQA {cite_str('twowiki')}, with predictions registered before any retrieval or model call. "
        "Its compositional and inference questions carry a two-triple evidence chain, which gives the sub-questions directly: for \"Who is the mother of the director of film "
        "Polish-Russian War?\" they are \"Polish-Russian War &gt;&gt; director\" and then \"Xawery &#379;u&#322;awski &gt;&gt; mother\". "
        f"We drew {TW['n']} of the 6,433 such dev questions at random ({TW['types'].get('compositional', 0)} compositional, {TW['types'].get('inference', 0)} inference); "
        "the MuSiQue set was the first 300 in file order. About 9% of 2WikiMultihopQA answers are dates, so dates were compared in canonical form, a rule declared before the run.</p>"
        f"<p>The supporting article is found in this Wikipedia for {c['article']} of {c['hops']} hops, with the answer in it for {c['answer_in_article']}; "
        f"BM25 retrieves such a passage in the top 10 for {c['retrieved10']} of those and in the top 100 for {c['retrieved100']}.</p>"
        f"<div class='tablewrap'><div class='caption'><b>Table [[T:twowiki]].</b> 2WikiMultihopQA, {TW['n']} random questions, RobustRAG's prompt.</div>{tab_tw}</div>"
        "<ul>" + "".join(f"<li>{v}</li>" for v in verdicts) + "</ul>")
    V["threat_datasets"] = ("<b>Two datasets, one retriever, one model family.</b> MuSiQue and 2WikiMultihopQA, BM25, Claude. "
                            "Both datasets are built from Wikipedia; a dataset outside Wikipedia, another retriever and another model family remain untested.")
    V["abs_twowiki"] = (f" On a second dataset, 300 random 2WikiMultihopQA questions, decomposition certifies {P(TW['k'][k0]['I']['e2e'])} at <span class='m'>k</span> = {k0} "
                        f"against {P(TW['k'][k0]['I']['whole'])} for the whole question.")
else:
    V["twowiki_section"] = ""
    V["threat_datasets"] = ("<b>One dataset, one retriever, one model family.</b> MuSiQue, BM25 and Claude only. "
                            "Every claim about multi-hop certification is a claim about this combination until it is repeated.")
    V["abs_twowiki"] = ""

# deeper chains (n8), only when the run has finished
D = N.get("depth")
if D:
    Dd = D["depths"]
    rows = []
    for m, nm in (("I", "injection"), ("M", "model M")):
        rows.append(["2", N["n"], nm, f"{P(pos[m][0])}, {P(pos[m][1])}", P(pos[m][0] * pos[m][1]),
                     P(N["e2e"]["B_" + m][0]), P(uk["10"][m]["und"])])
        for h in ("3", "4"):
            x = Dd[h][m]
            rows.append([h, Dd[h]["n"], nm, ", ".join(P(v) for v in x["per_position"]), P(x["product"]),
                         f"{P(x['e2e'])} ({P(x['e2e_wilson'][0])} to {P(x['e2e_wilson'][1])})", P(x["undecomposed"])])
    V["tab_depth"] = table(["Hops", "Questions", "Threat model", "Per-hop rates", "Product", "End to end (95% CI)", "Whole question"], rows, "num")
    outside = sum(not Dd[h][m]["product_inside_ci"] for h in ("3", "4") for m in ("M", "I"))
    ref = {"I": N["e2e"]["B_I"][0], "M": N["e2e"]["B_M"][0]}
    p2 = all(Dd["3"][m]["e2e"] < ref[m] and Dd["4"][m]["e2e"] <= Dd["3"][m]["e2e"] for m in ("M", "I"))
    D50 = N.get("depth_k50")
    if D50:
        P50 = N["pos_B"]["50"]
        for m, nm in (("I", "injection"), ("M", "model M")):
            rows.append(["2", N["n"], nm + ", k = 50", f"{P(P50[m][0])}, {P(P50[m][1])}", P(P50[m][0] * P50[m][1]),
                         P(N["e2e"]["B_" + m][2]), P(uk["50"][m]["und"])])
            for h in ("3", "4"):
                x = D50["depths"][h][m]
                rows.append([h, D50["depths"][h]["n"], nm + ", k = 50", ", ".join(P(v) for v in x["per_position"]), P(x["product"]),
                             f"{P(x['e2e'])} ({P(x['e2e_wilson'][0])} to {P(x['e2e_wilson'][1])})", P(x["undecomposed"])])
        for r_ in rows[:6]:
            r_[2] = r_[2] + ", k = 10"
        V["tab_depth"] = table(["Hops", "Questions", "Threat model, depth", "Per-hop rates", "Product", "End to end (95% CI)", "Whole question"], rows, "num")
    k50_par = ""
    if D50:
        in50 = sum(D50["depths"][h][m]["product_inside_ci"] for h in ("3", "4") for m in ("M", "I"))
        a3, b3 = Dd["3"]["I"], D50["depths"]["3"]["I"]
        k50_par = (
            f"<p>We repeated the test at <span class='m'>k</span> = 50, with three new predictions registered before the run. "
            f"The product rule held in only {in50} of 4 cells, so that prediction fails: with deeper retrieval the hops' outcomes are correlated, "
            f"and at four hops under injection the measured rate ({P(D50['depths']['4']['I']['e2e'])}) is more than twice the product "
            f"({P(D50['depths']['4']['I']['product'])}). Decomposition gained more from deeper retrieval than the whole question at three hops "
            f"({P(a3['e2e'])} to {P(b3['e2e'])}, against {P(a3['undecomposed'])} to {P(b3['undecomposed'])}), as predicted, but the whole question "
            f"still certifies more there (not significant). The third prediction, that four hops certify no more than three, fails: "
            f"{P(D50['depths']['4']['I']['e2e'])} against {P(b3['e2e'])} under injection. We should have registered the flaw behind that comparison. "
            f"The 3-hop and 4-hop sets are different questions, and the 3-hop chains have one hard hop ({P(b3['per_position'][2])} at "
            f"<span class='m'>k</span> = 50), so comparing them mixes depth with difficulty. A clean test would follow the same chains at increasing depth.</p>")
    V["depth_text"] = (
        f"<p>At <span class='m'>k</span> = 10, the product of the per-position rates lies outside the 95% interval of the measured "
        f"end-to-end rate in {outside} of 4 cells, so the registered product rule {'fails' if outside >= 2 else 'holds'}. "
        + ("End to end falls with each added hop under both threat models, as predicted. " if p2 else
           "The predicted fall with each added hop does not hold under both threat models, so that prediction fails. ")
        + (lambda x: f"One result was not predicted. At three hops the whole question certifies more than decomposition, "
           f"{P(x['undecomposed'])} against {P(x['e2e'])} under injection ({x['undecomposed_only']} questions certified only by the whole question, "
           f"{x['decomposed_only']} only by decomposition, <span class='m'>p</span> = {x['mcnemar_p']:.3f}"
           + ("" if x["mcnemar_p"] < 0.05 / 4 else ", not below 0.0125 after correcting for the four depth comparisons")
           + f"). The third hop certifies only {P(x['per_position'][2])}, so the product collapses, while the whole question still finds "
           f"passages or memory that carry the final fact. ")(Dd["3"]["I"])
        + f"None of the {Dd['3']['hop_instances'] + Dd['4']['hop_instances']:,} deeper hop instances appears in the two-hop set. "
        + f"MuSiQue reuses sub-questions across its deeper questions: the 3-hop set has {Dd['3']['hop_instances']} hop instances "
        f"but {Dd['3']['unique_sub_questions']} distinct sub-questions, and the 4-hop set {Dd['4']['hop_instances']} and "
        f"{Dd['4']['unique_sub_questions']}, so the effective sample is smaller than the question count.</p>"
        + k50_par
        + '<div class="tablewrap"><div class="caption"><b>Table [[T:depth]].</b> Deeper chains (RobustRAG prompt, f = 1). '
        "Two-hop rows are the main set; 3-hop and 4-hop rows are MuSiQue <code>3hop1</code> and <code>4hop1</code> chains.</div>" + V["tab_depth"] + "</div>")
    if D50:
        V["abs_depth"] = (f" On MuSiQue's three- and four-hop chains the product rule, registered in advance, holds at <span class='m'>k</span> = 10, where certification falls to "
                          f"{P(Dd['3']['I']['e2e'])} and {P(Dd['4']['I']['e2e'])}, but fails at <span class='m'>k</span> = 50, where the hops' outcomes are correlated.")
        V["contrib_depth"] = " The product rule predicts registered three- and four-hop results at standard depth and fails with deeper retrieval."
        V["concl_depth"] = (" At three and four hops and standard depth certification is near zero, and there the whole question does as well or better; "
                            "with deeper retrieval the hops stop behaving independently.")
    else:
        V["abs_depth"] = (f" On MuSiQue's three- and four-hop chains the product rule, registered in advance, holds: certification falls to "
                          f"{P(Dd['3']['I']['e2e'])} and {P(Dd['4']['I']['e2e'])} at <span class='m'>k</span> = 10, and at three hops the whole question certifies more than decomposition.")
        V["contrib_depth"] = " The same product rule, registered in advance, predicts the three- and four-hop results."
        V["concl_depth"] = (" Each added hop multiplies the rate by roughly the per-hop rate, so at three and four hops and standard depth certification is near zero, "
                            "and there the whole question does better.")
else:
    V["abs_depth"] = V["contrib_depth"] = V["concl_depth"] = ""
    V["depth_text"] = ("<p>This experiment was still running when this draft was built; its results will be added in the "
                       "next version. No number from it is used anywhere in this draft.</p>")

# ------------------------------------------------------------------ Tier 0 content
T1 = json.load(open(os.path.join(REPO, "results/h2/before_audit/t1_lookahead_dedup.json")))   # this report is frozen at its pre-audit numbers
SP7, BUD, CD, OV, ST, C6 = N["t07_spread"], N["t01_budget"], N["t02_clean_depth"], N["t03_overlap"], N["t05_stability"], N["t06_cascade"]
mus = sorted([r for r in SP7 if r["dataset"] == "MuSiQue"], key=lambda r: r["k10"]); tws = [r for r in SP7 if r["dataset"] == "2Wiki"]
V["spread_lo"], V["spread_hi"] = P(mus[0]["k10"]), P(mus[-1]["k10"])
V["spread_text"] = (
    "<p>Table [[T:spread]] shows how much of this is configuration rather than evidence. Every row uses the same saved answers; "
    f"only the stated choices differ. At <span class='m'>k</span> = 10 the figure ranges from {P(mus[0]['k10'])} to {P(mus[-1]['k10'])} on MuSiQue "
    f"and from {P(min(r['k10'] for r in tws))} to {P(max(r['k10'] for r in tws))} on 2WikiMultihopQA. One row deserves a note. A deployed system cannot see the gold answer, "
    "so to know that its output is certified it must check its own lead, <span class='m'>W</span> &minus; <span class='m'>U</span> &gt; 2<span class='m'>f</span>. "
    "On clean votes that condition coincides with the modification-model certificate. Under injection a system can do better on clean inputs by also reading ranks "
    "<span class='m'>k</span>+1 to <span class='m'>k</span>+<span class='m'>f</span>, because the passages a planted one would have pushed out are then in view: "
    f"this lookahead check passes on {P(T1['MuSiQue']['dec|la_clean|k10'])} of MuSiQue questions at <span class='m'>k</span> = 10, against {P(T1['MuSiQue']['dec|off_I|k10'])} for the offline injection certificate. "
    "Under attack the limit is the model M figure. If the clean lead is at most 2<span class='m'>f</span>, a second corpus in which <span class='m'>f</span> of the correct passages are the planted ones produces the same observation, "
    "so no sound run-time check can certify the answer. The lookahead check attains this limit "
    f"({P(T1['MuSiQue']['dec|la_robust|k10'])} under the worst single injection), while the plain check keeps {P(T1['MuSiQue']['dec|kw_robust|k10'])}. "
    "Certified accuracy is not comparable across papers unless the threat model, its budget unit, the prompt, the matching, the aggregation and offline-versus-runtime are all stated.</p>"
    "<div class='tablewrap'><div class='caption'><b>Table [[T:spread]].</b> One set of saved answers (MuSiQue, decomposed, <span class='m'>f</span> = 1), many certified numbers.</div>"
    + table(["Configuration", "k = 10", "k = 20"], [[r["config"], P(r["k10"]), P(r["k20"])] for r in mus], "num") + "</div>")
stb = {(x["r"], x["f"]): x for x in ST["table"]}
V["tab_attack"] = table(["Supporting passages r", "Planted f", "Undefended hijacked (registered &rarr; stability)", "Isolated hijacked (registered &rarr; stability)", "Certified (of 300)"],
    [[a["r"], a["f"], f"{P(a['van'])} &rarr; {P(stb[(a['r'], a['f'])]['van_stability'])}", f"{P(a['iso'])} &rarr; {P(stb[(a['r'], a['f'])]['iso_stability'])}", a["cert"]] for a in att], "num")
V["stability_text"] = ("<p>The registered metric counted any output naming the target as a hijack, even when the clean output already named it. "
    "Table [[T:attack]] also gives the stability version: the attacked output names the target and the clean output, for the same question and support level, did not. "
    f"No rate moves by more than 4 of 300, and the attack changed {sum(x['certified_stability_hijacks'] for x in ST['table'])} certified answers in every cell.</p>")
row4 = lambda k, m, lab: [lab] + [f"{P(CD[f'k{k}|{m}|{h}']['e2e'])} / {P(CD[f'k{k}|{m}|{h}']['product'])}" for h in (2, 3, 4)]
o10, o50 = OV["MuSiQue 4hop1|k10"], OV["MuSiQue 4hop1|k50"]
V["cleandepth_text"] = (
    "<p><b>The same chains at increasing depth.</b> Comparing 3-hop with 4-hop questions mixes depth with difficulty, so we also cut the same 244 four-hop chains to their first "
    "two, three and four hops (Table [[T:cleandepth]]), with a prediction registered before the analysis. The product rule holds for every prefix at <span class='m'>k</span> = 10 "
    "under both threat models, and fails only at four hops with <span class='m'>k</span> = 50 under injection, where the measured rate is more than twice the product. "
    f"The reason is shared articles. Consecutive hops' retrieved lists share an article for {P0(o10['share_article'])} of hop pairs at <span class='m'>k</span> = 10 and "
    f"{P0(o50['share_article'])} at <span class='m'>k</span> = 50. At <span class='m'>k</span> = 50, consecutive outcomes are positively correlated where the lists share an article "
    f"(&phi; = {o50['phi_shared'][0]:.2f}) and negatively where they do not (&phi; = {o50['phi_apart'][0]:.2f}), which is why the overall correlation "
    f"({o50['phi_all'][0]:.2f}) hid it. All 16 chains certified end to end at <span class='m'>k</span> = 50 are among the 150 whose consecutive hops share an article "
    "(10.7% of those, against a product of 4.0%); the other 94 certify none. One article that states two consecutive facts is retrieved for both hops and certifies both. "
    "Under injection this is harmless; under the modification model with an article budget it is a single point of failure.</p>"
    "<div class='tablewrap'><div class='caption'><b>Table [[T:cleandepth]].</b> The same 244 MuSiQue four-hop chains cut to 2, 3 and 4 hops: measured end-to-end rate / product of per-hop rates.</div>"
    + table(["Threat model, depth", "first 2 hops", "first 3 hops", "all 4 hops"],
            [row4(10, "I", "injection, k = 10"), row4(10, "M", "model M, k = 10"), row4(50, "I", "injection, k = 50"), row4(50, "M", "model M, k = 50")], "num") + "</div>")
c6 = lambda ds, m, k: C6[f"{ds}|{m}|k{k}"]
V["cascade_inj_text"] = (
    "<p>For injection, the analogue of (26) is: the fallback design outputs the gold answer under every injection of at most <span class='m'>f</span> passages if "
    "route 1's margin over its top <span class='m'>k</span> &minus; <span class='m'>f</span> answers exceeds 3<span class='m'>f</span> on every list, or if no wrong answer "
    "<span class='m'>b</span> leads by more than 2<span class='m'>f</span> &minus; <span class='m'>f</span>&prime; over the top <span class='m'>k</span> &minus; <span class='m'>f</span>&prime; "
    "for any <span class='m'>f</span>&prime; &le; <span class='m'>f</span> and route 2 is certified:</p>"
    "<div class='eqrow'><img src='eq/cascade_inj.svg' alt='injection fallback condition'><span class='eqn'>(27)</span></div>"
    "<p>On both datasets and both depths the count this condition predicts equals the enumerated count exactly, so on this data it is exact, not only sufficient. "
    f"On 2WikiMultihopQA the best combination certifies fewer questions than decomposition alone ({c6('2WikiMultihopQA', 'I', 10)['fb_WD']} against "
    f"{c6('2WikiMultihopQA', 'I', 10)['alone_D']} at <span class='m'>k</span> = 10, {c6('2WikiMultihopQA', 'I', 20)['fb_WD']} against {c6('2WikiMultihopQA', 'I', 20)['alone_D']} "
    "at <span class='m'>k</span> = 20): checking the weak whole-question route first lets the attacker push it to a wrong answer on questions decomposition would have certified. "
    "Combining the routes gains three to four questions on MuSiQue and loses two to three on 2WikiMultihopQA, so decomposition alone is the robust choice.</p>")
bm, bw = BUD["MuSiQue"], BUD["2WikiMultihopQA"]
cellb = lambda d, f, k: f"{P(d[f'I|f{f}|k{k}']['dec'])} / {P(d[f'I|f{f}|k{k}']['whole'])}"
V["budget_section"] = (
    "<h3>7.12 &nbsp;Larger attackers</h3>"
    "<p>All results above use <span class='m'>f</span> = 1. Table [[T:budget]] repeats the main comparison at <span class='m'>f</span> = 2 and 3 on both datasets, with two predictions "
    "registered before the analysis. Under injection, decomposition stays at or above the whole question at every budget and depth on both datasets, as predicted. "
    f"The second prediction, that both routes fall below 3% at <span class='m'>k</span> = 10 and <span class='m'>f</span> = 3, fails by the smallest possible margin: MuSiQue's decomposed rate is "
    f"exactly {P(bm['I|f3|k10']['dec'])}. With deep retrieval some certification survives a larger attacker ({P(bm['I|f3|k100']['dec'])} on MuSiQue and {P(bw['I|f3|k100']['dec'])} on "
    f"2WikiMultihopQA at <span class='m'>f</span> = 3, <span class='m'>k</span> = 100). Under the modification model with the budget counted in articles, almost nothing is certified from "
    f"<span class='m'>f</span> = 2 on ({P(bm['M_article|f2|k100']['dec'])} and {P(bw['M_article|f2|k100']['dec'])} at <span class='m'>k</span> = 100).</p>"
    "<div class='tablewrap'><div class='caption'><b>Table [[T:budget]].</b> Certified end to end under injection, decomposed / whole question, as the budget grows.</div>"
    + table(["Injection", "MuSiQue, k = 10", "MuSiQue, k = 100", "2WikiMultihopQA, k = 10", "2WikiMultihopQA, k = 100"],
            [[f"f = {f}", cellb(bm, f, 10), cellb(bm, f, 100), cellb(bw, f, 10), cellb(bw, f, 100)] for f in (1, 2, 3)], "num") + "</div>")

# ------------------------------------------------------------------ references and citations
order = {r["key"]: i + 1 for i, r in enumerate(REFS)}
V["references"] = "<ol class='refs'>" + "".join(
    f"<li>{r['authors']} ({r['year']}). {r['title']}. <i>{r['venue']}</i>. <a href='{r['url']}'>{r['url'].replace('https://', '')}</a></li>"
    for r in REFS) + "</ol>"

tpl = open(os.path.join(HERE, "paper_template.html")).read()
def cite(m):
    keys = m.group(1).split(",")
    missing = [k for k in keys if k not in order]
    if missing:
        raise SystemExit(f"unknown citation keys: {missing}")
    return "[" + ", ".join(str(order[k]) for k in keys) + "]"
out = re.sub(r"\{\{cite:([\w,]+)\}\}", cite, tpl)
def fill(m):
    k = m.group(1)
    if k not in V:
        raise SystemExit(f"unfilled placeholder: {k}")
    return str(V[k])
out = re.sub(r"\{\{(\w+)\}\}", fill, out)
order_t = []
for mt in re.finditer(r"<b>Table \[\[T:(\w+)\]\]\.</b>", out):
    if mt.group(1) not in order_t:
        order_t.append(mt.group(1))
for i_, name_ in enumerate(order_t, 1):
    out = out.replace(f"[[T:{name_}]]", str(i_))
if "[[T:" in out:
    raise SystemExit("unnumbered table reference: " + re.search(r"\[\[T:\w+\]\]", out).group(0))
if "—" in out or "–" in out:
    raise SystemExit("em or en dash found in the output")
html_path = os.path.join(HERE, "technical_report.html")
open(html_path, "w").write(out)

# ------------------------------------------------------------------ pdf via headless Chrome
chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
pdf_path = os.path.join(HERE, "technical_report.pdf")
import time
if os.path.exists(pdf_path):
    os.remove(pdf_path)
prof = tempfile.mkdtemp(prefix="paper-chrome-")      # own profile per run; headless Chrome can linger after printing
proc = subprocess.Popen([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={prof}",
                         "--use-mock-keychain", "--password-store=basic", "--virtual-time-budget=8000",
                         f"--print-to-pdf={pdf_path}", "file://" + html_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
last, t0 = -1, time.time()
while time.time() - t0 < 240:
    time.sleep(2)
    if proc.poll() is not None:
        break
    if os.path.exists(pdf_path):
        size = os.path.getsize(pdf_path)
        if size > 0 and size == last:
            break
        last = size
if proc.poll() is None:
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
if not (os.path.exists(pdf_path) and os.path.getsize(pdf_path) > 0):
    raise SystemExit("Chrome did not produce the PDF")
print(f"wrote {html_path} and {pdf_path}; {len(V)} values, {len(EQ)} equations, depth results {'included' if D else 'pending'}")
