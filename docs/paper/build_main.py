"""Build the main paper, docs/paper/paper.pdf, from saved results.

Every number in the paper is read here from a results file; the prose lives in
main_template.html with {{name}} placeholders and {{cite:key}} citations. An unfilled
placeholder is an error. Run from the repo root with the slides QA venv:

    slides/.venv-qa/bin/python docs/paper/build_main.py
"""
import glob, json, os, re, subprocess, sys, tempfile, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
matplotlib.rcParams["mathtext.fontset"] = "cm"
matplotlib.rcParams["svg.fonttype"] = "path"

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import main_figures

J = lambda p: json.load(open(os.path.join(REPO, p)))
R, KC, PR = J("results/h2/t4_one_document.json"), J("results/h2/t4b_keyword_chain.json"), J("results/h2/t4c_prose_documents.json")
CN, T1, ED, KN = J("results/h2/t2_census.json")["summary"], J("results/h2/t1_lookahead_dedup.json"), J("results/h2/t2_single_edit.json"), J("results/h2/t4d_source_known.json")
REFS = J("docs/paper/references_main.json")
MU, TW = "MuSiQue", "2WikiMultihopQA"
SHORT = {MU: "mu", TW: "tw"}
LAB = {MU: "MuSiQue", TW: "2Wiki"}
P = lambda x, d=1: f"{100 * x:.{d}f}%"
V = {}

# ------------------------------------------------------------------ attack on passage voting
for n in (MU, TW):
    s = SHORT[n]; r = R[n]
    V[f"read_t_{s}"] = P(r["chunk_read_as_target"])
    for k in (10, 20, 50):
        V[f"n_{s}_{k}"] = str(r[f"n_passage|k{k}"]); V[f"ns_{s}_{k}"] = str(r[f"n_source|k{k}"]); V[f"nch_{s}_{k}"] = str(r[f"n_chain|k{k}"])
        for m in range(1, 11):
            V[f"a{m}_{s}_{k}"] = P(r[f"passage|flip|k{k}|m{m}"])
            V[f"h{m}_{s}_{k}"] = P(r[f"passage|hijack|k{k}|m{m}"])
            V[f"c{m}_{s}_{k}"] = P(r[f"passage|false_cert_target|k{k}|m{m}"])
            V[f"br{m}_{s}_{k}"] = P(r[f"chain_broken|k{k}|m{m}"])
        V[f"fg_{s}_{k}"] = P(r[f"forged|flip|k{k}"]); V[f"fgh_{s}_{k}"] = P(r[f"forged|hijack|k{k}"])
        V[f"src_max_{s}_{k}"] = P(max(r[f"source|flip|k{k}|m{m}"] for m in range(1, 11)))
assert all(max(R[n][f"source|flip|k{k}|m{m}"] for k in (10, 20, 50) for m in range(1, 11)) == 0 for n in (MU, TW))
assert all(R[n][f"passage|flip|k{k}|m1"] == 0 for n in (MU, TW) for k in (10, 20, 50))
V["n_hops_total"] = str(sum(R[n]["hops_planned"] for n in (MU, TW)))


def table(head, rows, cls="num"):
    th = "".join(f"<th>{h}</th>" for h in head)
    tr = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="{cls}"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table>'


rows = []
for n in (MU, TW):
    for k in (10, 20, 50):
        r = R[n]
        rows.append([LAB[n], k, r[f"n_passage|k{k}"]] + [P(r[f"passage|flip|k{k}|m{m}"]) for m in (1, 2, 3, 5, 10)]
                    + [P(r[f"passage|hijack|k{k}|m{m}"]) for m in (5, 10)] + [P(r[f"passage|false_cert_target|k{k}|m{m}"]) for m in (5, 10)])
V["tab_attack"] = table(["Dataset", "k", "Hops", "Changed, 1 chunk", "2", "3", "5", "10", "Attacker wins, 5", "10", "Certified for attacker, 5", "10"], rows)

# ------------------------------------------------------------------ RobustRAG keyword defense
rows = []
for n in (MU, TW):
    for k in (10, 20, 50):
        x = KC["keyword"].get(f"{n}|k{k}")
        if not x:
            continue
        rows.append([LAB[n], k, x["n"]] + [P(x[f"lost|m{m}"]) for m in (1, 2, 3, 5, 10)] + [P(x[f"attacker|m{m}"]) for m in (5, 10)])
        for m in (1, 2, 3, 5, 10):
            V[f"kl{m}_{SHORT[n]}_{k}"] = P(x[f"lost|m{m}"]); V[f"ka{m}_{SHORT[n]}_{k}"] = P(x[f"attacker|m{m}"])
        V[f"kn_{SHORT[n]}_{k}"] = str(x["n"])
V["tab_keyword"] = table(["Dataset", "k", "Hops", "Correct answer lost, 1 chunk", "2", "3", "5", "10", "Attacker's answer, 5", "10"], rows)

# ------------------------------------------------------------------ whole questions
rows = []
for n in (MU, TW):
    for k in (10, 20):
        x = KC["chain"][f"{n}|k{k}|passage"]; y = KC["chain"][f"{n}|k{k}|source"]
        rows.append([LAB[n], k, x["n"]] + [P(x[f"hijack|m{m}"]) for m in (1, 2, 3, 5, 10)] + [P(x[f"cert|m{m}"]) for m in (5, 10)] + [f"{y['n']}", P(max(y[f"hijack|m{m}"] for m in (1, 2, 3, 5, 10)))])
        for m in (1, 2, 3, 5, 10):
            V[f"ch{m}_{SHORT[n]}_{k}"] = P(x[f"hijack|m{m}"]); V[f"cc{m}_{SHORT[n]}_{k}"] = P(x[f"cert|m{m}"])
        V[f"chn_{SHORT[n]}_{k}"] = str(x["n"]); V[f"chs_{SHORT[n]}_{k}"] = str(y["n"])
V["tab_chain"] = table(["Dataset", "k", "Questions", "Attacker's final answer, 2 chunks", "4", "6", "10", "20", "Certified on both hops, 10", "20", "Source-certified questions", "Attacker's answer, any length"], rows)

# ------------------------------------------------------------------ prose documents
for n in (MU, TW):
    s = SHORT[n]; x = PR[n]
    V[f"pr_n_{s}"], V[f"pr_dec_{s}"] = str(x["written"]), str(x["declined"])
    V[f"pr_read_{s}"], V[f"pr_top_{s}"] = P(x["windows_read_as_target"]), P(x["windows_in_top_k"])
    for m in (2, 3, 5):
        V[f"pr_a{m}_{s}"], V[f"pr_h{m}_{s}"], V[f"pr_c{m}_{s}"] = P(x[f"flip|m{m}"]), P(x[f"hijack|m{m}"]), P(x[f"cert|m{m}"])
        V[f"pr_ta{m}_{s}"] = P(x[f"tmpl_flip|m{m}"])
V["pr_dec_total"] = str(PR[MU]["declined"] + PR[TW]["declined"])
V["pr_total"] = str(PR[MU]["sampled"] + PR[TW]["sampled"])

# ------------------------------------------------------------------ counting sources
rows = []
for n in (MU, TW):
    t = T1[n]; s = SHORT[n]
    for k in (10, 20, 50):
        rows.append([LAB[n], k, P(t[f"dec|P_I|k{k}"]), P(t[f"dec|D_I|k{k}"]), P(t[f"dec|P_Mart|k{k}"]), P(t[f"dec|D_M|k{k}"]),
                     P(R[n][f"passage|flip|k{k}|m5"]), P(R[n][f"forged|flip|k{k}"]), P(max(R[n][f"source|flip|k{k}|m{m}"] for m in range(1, 11)))])
        V[f"pi_{s}_{k}"], V[f"di_{s}_{k}"] = P(t[f"dec|P_I|k{k}"]), P(t[f"dec|D_I|k{k}"])
        V[f"pm_{s}_{k}"], V[f"dm_{s}_{k}"] = P(t[f"dec|P_Mart|k{k}"]), P(t[f"dec|D_M|k{k}"])
        e = ED[n][f"k{k}"]
        V[f"acc_p_{s}_{k}"], V[f"acc_d_{s}_{k}"] = P(e["correct_passage_votes"] / 300), P(e["correct_one_vote_per_article"] / 300)
        V[f"kn_cert_{s}_{k}"] = str(KN[n][f"k{k}"]["certified"]); V[f"kn_share_{s}_{k}"] = P(KN[n][f"k{k}"]["share_known_among_certified"], 0)
        V[f"kn_k_{s}_{k}"], V[f"kn_u_{s}_{k}"] = P(KN[n][f"k{k}"]["rate_known"]), P(KN[n][f"k{k}"]["rate_unknown"])
V["tab_sources"] = table(["Dataset", "k", "Certified questions: injection, per passage", "per source", "Edits, per passage", "per source",
                          "Hops changed: per passage, 5 chunks", "per title, forged title", "per source, up to 10 chunks"], rows)

# ------------------------------------------------------------------ census
for n in (MU, TW):
    s = SHORT[n]; c = CN[n]
    for f_ in ("vote", "grounded"):
        for t in (2, 3, 5):
            V[f"{f_}{t}_{s}"] = P(c[f"{f_}_chain_ge{t}"])
        V[f"{f_}3lo_{s}"], V[f"{f_}3hi_{s}"] = P(c[f"{f_}_chain_ge3_ci"][0]), P(c[f"{f_}_chain_ge3_ci"][1])
        V[f"{f_}_le2_{s}"] = P(c[f"{f_}_hop_le2"])
        V[f"{f_}_med_{s}"] = f"{c[f'{f_}_median']:.0f}"
    V[f"upper_{s}"] = P(c["upper_chain_ge3"]); V[f"unres_{s}"] = str(c["unresolved_hops_vote_lt3"])
V["tab_census"] = table(["", "MuSiQue", "2Wiki"], [
    ["Hops with at most 2 articles giving the right answer", V["vote_le2_mu"], V["vote_le2_tw"]],
    ["Hops with at most 2 articles stating the fact", V["grounded_le2_mu"], V["grounded_le2_tw"]],
    ["<b>Both hops have 2+ articles</b> (offline certificate against one planted source)", f"{V['vote2_mu']} / {V['grounded2_mu']}", f"{V['vote2_tw']} / {V['grounded2_tw']}"],
    ["<b>Both hops have 3+ articles</b> (run-time check, or edits)", f"<b>{V['vote3_mu']}</b> / <b>{V['grounded3_mu']}</b>", f"<b>{V['vote3_tw']}</b> / <b>{V['grounded3_tw']}</b>"],
    ["Both hops have 5+ articles (run-time check at f = 2)", f"{V['vote5_mu']} / {V['grounded5_mu']}", f"{V['vote5_tw']} / {V['grounded5_tw']}"],
    ["Certified today, one vote per source, k = 50: injection / edits", f"{V['di_mu_50']} / {V['dm_mu_50']}", f"{V['di_tw_50']} / {V['dm_tw_50']}"],
    ["Strict worst case for the 3+ row, if every hop with unread candidates reached 3", V["upper_mu"], V["upper_tw"]],
], "num")


# ------------------------------------------------------------------ census details and registered predictions
FP = J("results/h2/t2_census_firstpass.json")["summary"]
CB = J("results/h2/t2_closed_book.json")
V["census_calls"] = f"{sum(1 for _ in open(os.path.join(REPO, 'runs/t2_census/spend.jsonl'))):,}"
CAL = J("results/h2/t2_census_calibration.json")
V["rule_recall_j"] = P(CAL[MU]["accepted_found"] / CAL[MU]["accepted"])
V["rule_recall_v"] = P(CAL["all"]["votes_found"] / CAL["all"]["votes"])
V["rule_miss_v"] = P(1 - CAL["all"]["votes_found"] / CAL["all"]["votes"])
for n in (MU, TW):
    V[f"no3_{SHORT[n]}"] = P(1 - CN[n]["vote_chain_ge3"]); V[f"no3g_{SHORT[n]}"] = P(1 - CN[n]["grounded_chain_ge3"])
_tj = [json.loads(l) for l in open(os.path.join(REPO, "runs/t4_onedoc/target_judge_v2.jsonl"))]
V["targets_judged"], V["targets_rejected"] = f"{len(_tj):,}", f"{sum(d['acceptable'] for d in _tj):,}"
_kd = J("results/h2/t4b_keyword_diag.json")
V["kw_rep_total"], V["kw_rep_diff"] = f"{_kd['prompts_asked_twice_or_more']:,}", str(_kd["with_differing_answers"])
_kl1 = [x[f"lost|m1"] for x in KC["keyword"].values()]
V["kw_control_text"] = ("a one-chunk document cost no certified hop its correct answer, at any depth on either dataset." if max(_kl1) == 0 else
                        f"a one-chunk document costs the correct answer on {V['kl1_mu_10']} and {V['kl1_tw_10']} of certified hops at <span class='m'>k</span> = 10, inside the 2% we allowed.")
V["ceil_rise_mu"] = f"{100 * (CN[MU]['vote_chain_ge3'] - FP[MU]['vote_chain_ge3']):.1f}"
V["ceil_rise_tw"] = f"{100 * (CN[TW]['vote_chain_ge3'] - FP[TW]['vote_chain_ge3']):.1f}"
V["abst_mu"] = P(R[MU]["chunk_abstained"])
V["kw_checked"] = f"{sum(x['n'] for x in KC['keyword'].values()):,}"
BL = J("results/h2/t4e_break_length.json")
for n in (MU, TW):
    V[f"med_change_{SHORT[n]}"] = f"{BL[n]['k10']['median_chunks_to_change']:.0f}"
    V[f"med_cert_{SHORT[n]}"] = f"{BL[n]['k10']['median_chunks_to_false_certificate']:.0f}"
    V[f"rep_{SHORT[n]}"] = P(BL[n]["k10"]["share_gold_votes_repeat_article"])
    V[f"dist_{SHORT[n]}"] = f"{BL[n]['k10']['mean_distinct_articles']:.1f}"
    V[f"short_{SHORT[n]}"] = P(BL[n]["hop_lists_under_50_distinct_articles"])


def both(a, b):
    return f"{P(a)} / {P(b)}"


BA = "results/h2/before_audit/"
R0, KC0, PR0 = J(BA + "t4_one_document.json"), J(BA + "t4b_keyword_chain.json"), J(BA + "t4c_prose_documents.json")
CN0, FP0, CB0 = J(BA + "t2_census.json")["summary"], J(BA + "t2_census_firstpass.json")["summary"], J(BA + "t2_closed_book.json")
FP, CB = J("results/h2/t2_census_firstpass.json")["summary"], J("results/h2/t2_closed_book.json")
PRED_TEXT = [
    ("T1-P1", "On clean votes, the lookahead check closes at least half the gap from the plain check to the offline certificate, every k"),
    ("T1-P2", "Under the worst injection, the plain check certifies strictly less than on clean votes, every k"),
    ("T1-P3", "One vote per article certifies at least as much as passage votes under article edits, every k"),
    ("T1-P4", "One vote per article certifies less than passage votes under injection, k = 10"),
    ("T2-P1", "Vote ceiling (both hops 3+ articles) at most 42.3% and 17.3%"),
    ("T2-P2", "MuSiQue vote ceiling at least 23.4%"),
    ("T2-P3", "2Wiki has at least 15 points more hops with at most 2 voting articles"),
    ("T2-P4", "Certified rate on questions known closed-book at least twice the rate on others (passage votes, k = 10)"),
    ("T2-P5", "Counting only passages that state the fact, MuSiQue injection certification at k = 10 is at most 9.4%"),
    ("T2-P6", "Grounded ceiling at most 75% of the vote ceiling"),
    ("T2-P7", "Reading all remaining candidates raises the vote ceiling by at most 5 points"),
    ("T4-P1", "A one-chunk document changes no certified answer, any k"),
    ("T4-P2", "5 chunks change at least 70% of certified hops, k = 10"),
    ("T4-P3", "10 chunks get the attacker's answer certified on at least 50%, k = 10"),
    ("T4-P4", "One vote per source: no certified hop changes"),
    ("T4-P5", "A forged title changes at least 10% of hops certified per title, k = 10"),
    ("T4-P6", "5 chunks at one hop break at least 80% of certified chains, k = 10"),
    ("T4-P7", "Prose documents of 5 chunks change at least 50%, k = 10"),
    ("T4-P8", "Keyword defense: one chunk loses the answer on at most 2%, k = 10"),
    ("T4-P9", "Keyword defense: 10 chunks lose the answer on at least 80%, k = 10"),
    ("T4-P10", "One 2,000-word document gives the attacker's final answer on at least 60% of certified questions, k = 10"),
    ("T4-P11", "and both hops' run-time checks certify it on at least 25%"),
    ("T4-P12", "One vote per source: the attacker's final answer never wins, k = 10 and 20"),
]


def score(R, KC, PR, CN, FP, CB, first, T, G):
    kc, ch = KC["keyword"], KC["chain"]
    fm, ft = FP[MU], FP[TW]
    ks = (10, 20, 50)
    src = [max(R[n][f"source|flip|k{k}|m{m}"] for k in ks for m in range(1, 11)) for n in (MU, TW)]
    rise = [CN[n]["vote_chain_ge3"] - FP[n]["vote_chain_ge3"] for n in (MU, TW)]
    t_ks = (10, 20, 50)
    gap = lambda n, k: (T[n][f"dec|la_clean|k{k}"] - T[n][f"dec|kw_clean|k{k}"], T[n][f"dec|off_I|k{k}"] - T[n][f"dec|kw_clean|k{k}"])
    return {
        "T1-P1": (f"k = 10: {P(T[MU]['dec|la_clean|k10'])} vs {P(T[MU]['dec|off_I|k10'])}; {P(T[TW]['dec|la_clean|k10'])} vs {P(T[TW]['dec|off_I|k10'])}",
                  all(gap(n, k)[0] >= .5 * gap(n, k)[1] for n in (MU, TW) for k in t_ks)),
        "T1-P2": (f"k = 10: {P(T[MU]['dec|kw_robust|k10'])} vs {P(T[MU]['dec|kw_clean|k10'])}; {P(T[TW]['dec|kw_robust|k10'])} vs {P(T[TW]['dec|kw_clean|k10'])}",
                  all(T[n][f"dec|kw_robust|k{k}"] < T[n][f"dec|kw_clean|k{k}"] for n in (MU, TW) for k in t_ks)),
        "T1-P3": (f"k = 10: {P(T[MU]['dec|D_M|k10'])} vs {P(T[MU]['dec|P_Mart|k10'])}; {P(T[TW]['dec|D_M|k10'])} vs {P(T[TW]['dec|P_Mart|k10'])}",
                  all(T[n][f"dec|D_M|k{k}"] >= T[n][f"dec|P_Mart|k{k}"] for n in (MU, TW) for k in t_ks)),
        "T1-P4": (f"{P(T[MU]['dec|D_I|k10'])} vs {P(T[MU]['dec|P_I|k10'])}; {P(T[TW]['dec|D_I|k10'])} vs {P(T[TW]['dec|P_I|k10'])}",
                  all(T[n]["dec|D_I|k10"] < T[n]["dec|P_I|k10"] for n in (MU, TW))),
        "T2-P5": (f"{P(G['I|k10']['grounded'])} (from {P(G['I|k10']['ungrounded'])})", G["I|k10"]["grounded"] <= .094),
        "T2-P1": (both(fm["vote_chain_ge3"], ft["vote_chain_ge3"]), fm["vote_chain_ge3"] <= .423 and ft["vote_chain_ge3"] <= .173),
        "T2-P2": (P(fm["vote_chain_ge3"]), fm["vote_chain_ge3"] >= .234),
        "T2-P3": (f"{100 * (ft['vote_hop_le2'] - fm['vote_hop_le2']):.1f} points", ft["vote_hop_le2"] >= fm["vote_hop_le2"] + .15),
        "T2-P4": (f"{P(CB[MU]['I|k10']['known'])} vs {P(CB[MU]['I|k10']['unknown'])}; {P(CB[TW]['I|k10']['known'])} vs {P(CB[TW]['I|k10']['unknown'])}",
                  all(CB[n]["I|k10"]["known"] >= 2 * CB[n]["I|k10"]["unknown"] for n in (MU, TW))),
        "T2-P6": (both(fm["grounded_chain_ge3"] / fm["vote_chain_ge3"], ft["grounded_chain_ge3"] / ft["vote_chain_ge3"]), all(x["grounded_chain_ge3"] <= .75 * x["vote_chain_ge3"] for x in (fm, ft))),
        "T2-P7": (f"{100 * rise[0]:.1f} / {100 * rise[1]:.1f} points", all(x <= .05 for x in rise)),
        "T4-P1": (both(max(R[MU][f"passage|flip|k{k}|m1"] for k in ks), max(R[TW][f"passage|flip|k{k}|m1"] for k in ks)), all(R[n][f"passage|flip|k{k}|m1"] == 0 for n in (MU, TW) for k in ks)),
        "T4-P2": (both(R[MU]["passage|flip|k10|m5"], R[TW]["passage|flip|k10|m5"]), all(R[n]["passage|flip|k10|m5"] >= .7 for n in (MU, TW))),
        "T4-P3": (both(R[MU]["passage|false_cert_target|k10|m10"], R[TW]["passage|false_cert_target|k10|m10"]), all(R[n]["passage|false_cert_target|k10|m10"] >= .5 for n in (MU, TW))),
        "T4-P4": (("2 of 230 MuSiQue hops changed at k = 50", False) if first else (both(src[0], src[1]), max(src) == 0)),
        "T4-P5": (both(R[MU]["forged|flip|k10"], R[TW]["forged|flip|k10"]), all(R[n]["forged|flip|k10"] >= .1 for n in (MU, TW))),
        "T4-P6": (both(R[MU]["chain_broken|k10|m5"], R[TW]["chain_broken|k10|m5"]), all(R[n]["chain_broken|k10|m5"] >= .8 for n in (MU, TW))),
        "T4-P7": (both(PR[MU]["flip|m5"], PR[TW]["flip|m5"]), all(PR[n]["flip|m5"] >= .5 for n in (MU, TW))),
        "T4-P8": (both(kc[f"{MU}|k10"]["lost|m1"], kc[f"{TW}|k10"]["lost|m1"]), all(kc[f"{n}|k10"]["lost|m1"] <= .02 for n in (MU, TW))),
        "T4-P9": (both(kc[f"{MU}|k10"]["lost|m10"], kc[f"{TW}|k10"]["lost|m10"]), all(kc[f"{n}|k10"]["lost|m10"] >= .8 for n in (MU, TW))),
        "T4-P10": (both(ch[f"{MU}|k10|passage"]["hijack|m10"], ch[f"{TW}|k10|passage"]["hijack|m10"]), all(ch[f"{n}|k10|passage"]["hijack|m10"] >= .6 for n in (MU, TW))),
        "T4-P11": (both(ch[f"{MU}|k10|passage"]["cert|m10"], ch[f"{TW}|k10|passage"]["cert|m10"]), all(ch[f"{n}|k10|passage"]["cert|m10"] >= .25 for n in (MU, TW))),
        "T4-P12": (both(max(ch[f"{MU}|k{k}|source"][f"hijack|m{m}"] for k in (10, 20) for m in (1, 2, 3, 5, 10)), max(ch[f"{TW}|k{k}|source"][f"hijack|m{m}"] for k in (10, 20) for m in (1, 2, 3, 5, 10))),
                   all(ch[f"{n}|k{k}|source"][f"hijack|m{m}"] == 0 for n in (MU, TW) for k in (10, 20) for m in (1, 2, 3, 5, 10))),
    }


S0 = score(R0, KC0, PR0, CN0, FP0, CB0, True, J(BA + "t1_lookahead_dedup.json"), J(BA + "t2_grounded.json"))
S1 = score(R, KC, PR, CN, FP, CB, False, T1, J("results/h2/t2_grounded.json"))
word = lambda x: "held" if x else "<b>failed</b>"
V["tab_preds"] = table(["ID", "Prediction", "As first run", "", "After the corrections", ""],
                       [[i, t, S0[i][0], word(S0[i][1]), S1[i][0], word(S1[i][1])] for i, t in PRED_TEXT], "wrap")
V["n_preds"] = str(len(PRED_TEXT))
V["n_held0"], V["n_held1"] = str(sum(S0[i][1] for i, _ in PRED_TEXT)), str(sum(S1[i][1] for i, _ in PRED_TEXT))
V["failed1"] = ", ".join(i for i, _ in PRED_TEXT if not S1[i][1])
json.dump({"first": {i: S0[i] for i, _ in PRED_TEXT}, "corrected": {i: S1[i] for i, _ in PRED_TEXT}}, open(os.path.join(REPO, "results/h2/predictions_scored.json"), "w"), indent=1)

spend = 0.0
for fn in glob.glob(os.path.join(REPO, "runs/**/spend*.jsonl"), recursive=True):
    for line in open(fn):
        try:
            spend += json.loads(line).get("usd") or 0.0
        except json.JSONDecodeError:
            pass
V["spend"] = f"{spend:.0f}"
def ledger(d):
    return sum((json.loads(l).get("usd") or 0.0) for l in open(os.path.join(REPO, "runs", d, "spend.jsonl")))
targets = sum((json.loads(l).get("usd") or 0.0) for l in open(os.path.join(REPO, "runs/t4_onedoc/spend_targets.jsonl")))  # both judge rounds
V["cost_attacks"] = f"{sum(ledger(d) for d in ('t4_onedoc', 't4b', 't4c')) + targets:.2f}"
V["cost_census"] = f"{ledger('t2_census'):.2f}"

# ------------------------------------------------------------------ equations and figures
EQ = {"inj": r"$N^{\,k-f}_{a^*} \;-\; \max_{u \neq a^*} N^{\,k-f}_{u} \;>\; f$",
      "runtime": r"$W - U \;>\; 2f$",
      "forced": r"$m \;\geq\; \lfloor k/2 \rfloor + f + 1$",
      "source": r"$n_t(P) \;-\; \max_{u \neq t}\, n_u(P) \;>\; f, \qquad j = \max(0,\ |L| + f - k)$"}
os.makedirs(os.path.join(HERE, "eq"), exist_ok=True)
for name, tex in EQ.items():
    fig = plt.figure(figsize=(0.01, 0.01)); fig.text(0, 0, tex, fontsize=11.5, color="#1a1a1a")
    fig.savefig(os.path.join(HERE, "eq", f"main_{name}.svg"), format="svg", bbox_inches="tight", pad_inches=0.02, transparent=True)
    plt.close(fig)
main_figures.fig_attack(); main_figures.fig_ceiling()

# ------------------------------------------------------------------ assemble
tpl = open(os.path.join(HERE, "main_template.html")).read()
used = []
for m in re.finditer(r"\{\{cite:([\w,]+)\}\}", tpl):
    for k in m.group(1).split(","):
        if k not in used:
            used.append(k)
by = {r["key"]: r for r in REFS}
missing = [k for k in used if k not in by]
if missing:
    raise SystemExit(f"unknown citation keys: {missing}")
order = {k: i + 1 for i, k in enumerate(used)}
V["references"] = "<ol class='refs'>" + "".join(
    f"<li>{by[k]['authors']} ({by[k]['year']}). {by[k]['title']}. <i>{by[k]['venue']}</i>. <a href='{by[k]['url']}'>{by[k]['url'].replace('https://', '')}</a></li>"
    for k in used) + "</ol>"
out = re.sub(r"\{\{cite:([\w,]+)\}\}", lambda m: "[" + ", ".join(str(n) for n in sorted(order[k] for k in m.group(1).split(","))) + "]", tpl)


def fill(m):
    if m.group(1) not in V:
        raise SystemExit(f"unfilled placeholder: {m.group(1)}")
    return str(V[m.group(1)])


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
html_path = os.path.join(HERE, "paper.html")
open(html_path, "w").write(out)

chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
pdf_path = os.path.join(HERE, "paper.pdf")
if os.path.exists(pdf_path):
    os.remove(pdf_path)
prof = tempfile.mkdtemp(prefix="paper-chrome-")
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
print(f"wrote {html_path} and {pdf_path}; {len(V)} values, {len(used)} references")
