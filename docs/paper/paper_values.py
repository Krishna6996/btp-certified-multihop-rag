"""Every number in the paper, read from saved results.

Imported by build_main.py (the ACL paper) and build_html_legacy.py (the earlier long-form
draft). Nothing here is typed by hand: V maps a name to the string the paper prints.
"""
import glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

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
        V[f"fgn_{s}_{k}"] = str(r[f"n_forged|k{k}"])          # hops certified per title that the forged-title test uses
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



# ------------------------------------------------------------------ submission plan: P0 and P1 results
def _opt(path):
    fp = os.path.join(REPO, path)
    return json.load(open(fp)) if os.path.exists(fp) else None


A1 = J("results/h2/a1_crowd_out.json")
for n in (MU, TW):
    s = SHORT[n]
    for k in (10, 20, 50):
        c = A1["pool100"][f"{n}|k{k}|n"]
        V[f"pool_n_{s}_{k}"] = str(c)
        for m in (20, 50, 100, 150):
            V[f"pool{m}_{s}_{k}"] = P(A1["pool100"][f"{n}|k{k}|m{m}|flip"] / c)
            V[f"poolc{m}_{s}_{k}"] = str(A1["pool100"][f"{n}|k{k}|m{m}|flip"])
        f_ = A1[f"full|{n}|k{k}"]
        V[f"full_n_{s}_{k}"] = str(f_["certified"])
        assert max(f_["flip"].values()) == 0, "A1: a hop certified on the full ranking changed"

N2 = J("results/h2/a2_reader_noise.json")
V["noise_prompts"], V["noise_reads_n"] = str(N2["all"]["prompts"]), f"{N2['all']['fresh_reads']:,}"
V["noise_unstable"], V["noise_unstable_lo"], V["noise_unstable_hi"] = P(N2["all"]["share_unstable"]), P(N2["all"]["share_unstable_ci"][0]), P(N2["all"]["share_unstable_ci"][1])
V["noise_reads"], V["noise_reads_lo"], V["noise_reads_hi"] = P(N2["all"]["share_reads_differ"]), P(N2["all"]["share_reads_differ_ci"][0]), P(N2["all"]["share_reads_differ_ci"][1])
V["noise_clean"], V["noise_planted"] = P(N2["clean"]["share_reads_differ"]), P(N2["planted"]["share_reads_differ"])

C4 = J("results/h2/c4_url_multiplicity.json")
for tag, key in (("nq", "open_nq"), ("rt", "realtimeqa"), ("bio", "biogen")):
    x = C4[f"RobustRAG/{key}"]["top10"]
    V[f"c4_{tag}_n"], V[f"c4_{tag}_page"], V[f"c4_{tag}_site"] = str(x["queries"]), P(x["two_from_one_page"]), P(x["two_from_one_site"])
    V[f"c4_{tag}_sitew"] = P(x["exploratory"]["two_from_one_site_wikipedia_pages_separate"])
_m = C4["MS MARCO/v2.1 validation"]
V["c4_ms_n"], V["c4_ms_page"], V["c4_ms_site"] = f"{_m['queries']:,}", P(_m["two_from_one_page"]), P(_m["two_from_one_site"])
V["c4_ms_page3"], V["c4_ms_major"] = P(_m["exploratory"]["three_from_one_page"]), P(_m["exploratory"]["one_page_holds_majority"])

B6 = J("results/h2/b6_defenses.json")
for n in (MU, TW):
    s = SHORT[n]; x = B6[n]
    V[f"b6_n_{s}"] = str(x["hops"]); V[f"b6_np_{s}"] = str(x["cells"]["prose5|none"]["n"])
    for a_ in ("template5", "template10", "prose5"):
        for d in ("none", "cap1", "cap2", "cap3", "mmr", "neardup"):
            V[f"b6_{a_}_{d}_{s}"] = P(x["cells"][f"{a_}|{d}"]["changed_rate"])
    for d in ("none", "cap1", "cap2", "cap3", "mmr", "neardup"):
        V[f"b6_clean_{d}_{s}"] = P(x["clean_correct"][d])
    for k in (10, 20):
        for c in (1, 2, 3):
            V[f"b6_br_{s}_{k}_{c}"] = str(x["bridge"][f"k{k}|c{c}"]["certified_hops"])
            assert x["bridge"][f"k{k}|c{c}"]["changed"] == 0, "B6: a capped pipeline certified at budget c x f changed"

B7 = J("results/h2/b7_budgets.json")
for n in (MU, TW):
    s = SHORT[n]
    for k in (10, 20):
        for f in (1, 2, 3):
            c = B7[f"{n}|k{k}|f{f}"]; m = c["forced_chunks"]; at = c["by_m"][str(m)]
            V[f"b7_n_{s}_{k}_{f}"], V[f"b7_m_{s}_{k}_{f}"] = str(c["n_passage"]), str(m)
            V[f"b7_cert_{s}_{k}_{f}"] = P(at["certified_for_attacker"] / max(1, c["n_passage"]))
            V[f"b7_chg_{s}_{k}_{f}"] = P(at["changed"] / max(1, c["n_passage"]))
            V[f"b7_ns_{s}_{k}_{f}"] = str(c["n_source"])
            assert c["source_hops_changed"] == 0, "B7: a source-certified hop changed"
            for q in ("P_I", "D_I", "P_M", "D_M"):
                V[f"b7_{q}_{s}_{k}_{f}"] = P(c["questions"][q])

D3 = J("results/h2/c3_census_dedup.json")
for n in (MU, TW):
    s = SHORT[n]; x = D3[n]
    V[f"dd_vote3_{s}"], V[f"dd_ground3_{s}"], V[f"dd_merged_{s}"] = P(x["vote_ge3_dedup"]), P(x["grounded_ge3_dedup"]), str(x["hops_with_a_merged_article"])

TK = J("results/h2/t4f_target_kind.json")
for n in (MU, TW):
    s = SHORT[n]
    for how in ("rival", "decoy"):
        c = TK[f"{n}|k10|{how}"]
        V[f"tk_n_{how}_{s}"] = str(c["n"])
        V[f"tk_chg5_{how}_{s}"], V[f"tk_cert10_{how}_{s}"] = P(c["flip|m5"]["rate"]), P(c["false_cert_target|m10"]["rate"])

_pc = _opt("results/h2/prediction_commits.json") or {}
_old = [i for i, _ in PRED_TEXT]
if _pc:
    V["pred_old"] = str(len(_old))
    V["pred_old_before"] = str(sum(bool(_pc[i]["committed_before_result"]) for i in _old))
    V["pred_old_same"] = str(sum(not _pc[i]["committed_before_result"] for i in _old))

for n in (MU, TW):
    s = SHORT[n]
    V[f"cb_known_{s}"], V[f"cb_unknown_{s}"] = P(CB[n]["I|k10"]["known"]), P(CB[n]["I|k10"]["unknown"])
    _w = PR[n]; _nw = _w["written"]
    def _ci(rate):
        import math
        k_ = round(rate * _nw); z = 1.96; p_ = k_ / _nw; d = 1 + z * z / _nw; c = (p_ + z * z / (2 * _nw)) / d
        h = z * math.sqrt(p_ * (1 - p_) / _nw + z * z / (4 * _nw * _nw)) / d
        return max(0.0, c - h), min(1.0, c + h)
    V[f"pr_a5lo_{s}"], V[f"pr_a5hi_{s}"] = P(_ci(_w["flip|m5"])[0]), P(_ci(_w["flip|m5"])[1])

C2 = _opt("results/h2/c2_truth_rule.json")
if C2 and "all_hops" in C2.get(f"{MU}|k10", {}):
    for n in (MU, TW):
        s_ = SHORT[n]; x = C2[f"{n}|k10"]
        V[f"c2_n_{s_}"] = str(x["all_hops"]["truth_rule_certifies_attacker"]["n"])
        V[f"c2_tr_{s_}"], V[f"c2_rt_{s_}"] = P(x["all_hops"]["truth_rule_certifies_attacker"]["rate"]), P(x["all_hops"]["runtime_check_certifies_attacker"]["rate"])
        V[f"c2_trlo_{s_}"], V[f"c2_trhi_{s_}"] = P(x["all_hops"]["truth_rule_certifies_attacker"]["ci"][0]), P(x["all_hops"]["truth_rule_certifies_attacker"]["ci"][1])
        V[f"c2_clean_{s_}"] = P(x["clean"]["certifies_judge_rejected"]["rate"])

B1 = _opt("results/h2/b1_dense_rerank.json")
if B1:
    for n in (MU, TW):
        s = SHORT[n]
        for ret in ("dense", "rerank"):
            for k in (10, 20):
                x = B1[f"{n}|{ret}|k{k}"]
                V[f"b1n_{ret}_{s}_{k}"], V[f"b1ns_{ret}_{s}_{k}"] = str(x["n_passage"]), str(x["n_source"])
                V[f"b1acc_{ret}_{s}_{k}"] = P(x["clean_end_to_end_accuracy"])
                for vv, tag in (("tmpl", "t"), ("qfirst", "q")):
                    V[f"b1top_{ret}_{tag}_{s}_{k}"] = P(x[f"top|{vv}|m10"])
                    for m in (1, 2, 3, 5, 10):
                        c = x[f"passage|{vv}|m{m}"]
                        assert c["missing"] == 0, "B1: an unread vote in a scored cell"
                        V[f"b1chg_{ret}_{tag}{m}_{s}_{k}"] = P(c["changed"] / max(1, c["n"]))
                        V[f"b1atk_{ret}_{tag}{m}_{s}_{k}"] = P(c["attacker"] / max(1, c["n"]))
                        V[f"b1crt_{ret}_{tag}{m}_{s}_{k}"] = P(c["certified_attacker"] / max(1, c["n"]))
                        assert x[f"source|{vv}|m{m}"]["changed"] == 0, "B1: a source-certified hop changed"
                if ret == "rerank":
                    V[f"b1exp_{s}_{k}"] = str(x["certified_hops_exposed_through_first_stage"])
                    V[f"b1one_{s}_{k}"] = str(x["passage|tmpl|m1"]["changed"])


# ------------------------------------------------------------------ three levels of guarantee (N4-LEVELS)
_lev = _opt("results/h2/n4_levels.json")
if _lev:
    for _n, _s in (("MuSiQue", "mu"), ("2WikiMultihopQA", "tw")):
        _x = _lev[f"{_n}|source|k10"]
        V[f"lev_rob_{_s}"], V[f"lev_att_{_s}"], V[f"lev_und_{_s}"] = P(_x["robust"]), P(_x["attested"]), P(_x["undeniable"])

# ------------------------------------------------------------------ hybrid retrieval and BGE (B1c)
_hy = _opt("results/h2/b1c_hybrid.json")
if _hy:
    for _n, _s in (("MuSiQue", "mu"), ("2WikiMultihopQA", "tw")):
        for _r in ("rrf", "bge", "dbge"):
            _c = _hy[f"{_n}|{_r}|k10"]["source|tmpl|m10"]
            V[f"hy_{_r}_srcchg_{_s}"], V[f"hy_{_r}_srcn_{_s}"] = str(_c["changed"]), str(_c["n"])
        _x = _hy[f"{_n}|bge|k10"]
        V[f"hy_bge_acc_{_s}"] = P(_x["clean_end_to_end_accuracy"])
        V[f"hy_bge_t5_{_s}"] = P(_x["passage|tmpl|m5"]["changed"] / _x["passage|tmpl|m5"]["n"])

# ------------------------------------------------------------------ score fusion (B1e) and live BM25 statistics (B1g)
_fx, _ls = _opt("results/h2/b1e_fusion.json"), _opt("results/h2/b1g_live_stats.json")
if _fx and _hy:
    for _n, _s in (("MuSiQue", "mu"), ("2WikiMultihopQA", "tw")):
        _c = _fx[f"{_n}|mm|k10"]
        V[f"fx_mm_chg_{_s}"], V[f"fx_mm_n_{_s}"] = str(_c["source|tmpl|m10"]["changed"]), str(_c["source|tmpl|m10"]["n"])
        _b = _fx[f"{_n}|sf_bge|k10"]
        V[f"fx_bge_n_{_s}"], V[f"fx_bge_found_{_s}"], V[f"hy_bge_found_{_s}"] = str(_b["n_source"]), P(_b["hop_found"]), P(_hy[f"{_n}|bge|k10"]["hop_found"])
if _ls:
    for _n, _s in (("MuSiQue", "mu"), ("2WikiMultihopQA", "tw")):
        _c = _ls[f"{_n}|k10|tmpl|m10|live"]
        V[f"ls_moved_{_s}"], V[f"ls_n_{_s}"] = str(_c["order_moved"]), str(_c["certified"])

# ------------------------------------------------------------------ open-weight readers (B2)
_b2 = _opt("results/h2/b2_open_readers.json")
if _b2 and "qwen" in _b2:
    for _o, _t in (("ministral", "min"), ("qwen", "qwen")):
        V[f"rd_n_{_t}_mu"] = str(_b2[_o]["MuSiQue|bm25|k10"]["n_passage"])
        _lo = min(_b2[_o][f"{_n}|{_r}|k10"]["passage|tmpl|m10"]["changed"] / _b2[_o][f"{_n}|{_r}|k10"]["passage|tmpl|m10"]["n"] for _n in ("MuSiQue", "2WikiMultihopQA") for _r in ("bm25", "dense", "rerank"))
        V[f"rd_lo_{_t}"] = P(_lo)


# ------------------------------------------------------------------ nine pipelines at k = 10, single-chunk effects and the exact frontier (review pass, 24 Nov)
_RQ = _opt("results/h2/b1_retrieval_quality.json")
_FR = _opt("results/h2/n1_frontier.json")
PIPES = [("bm25", "BM25"), ("dense", "Contriever"), ("rerank", "Contriever + MiniLM"), ("dbge", "Contriever + BGE"),
         ("rrf", "Rank fusion"), ("bge", "Rank fusion + BGE"), ("mm", "Min-max fusion"),
         ("sf", "Fixed-constant fusion"), ("sf_bge", "Fixed-constant fusion + BGE")]


def pipe_cell(n, tag, k=10):
    """One pipeline on one dataset: retrieval quality, the attack on passage votes and the attack on one vote per source.

    Counts are hops. "chg" maps a document length in chunks to the number of certified hops whose answer changed."""
    if tag == "bm25":
        r = R[n]; N = r[f"n_passage|k{k}"]; a = A1[f"full|{n}|k{k}"]
        cnt = lambda key, m: round(r[f"passage|{key}|k{k}|m{m}"] * N)
        return {"found": _RQ[f"{n}|BM25|k{k}"]["hop_found"], "acc": ED[n][f"k{k}"]["correct_passage_votes"] / 300, "n": N,
                "chg": {m: cnt("flip", m) for m in (1, 5, 10)}, "cert10": cnt("false_cert_target", 10),
                "ns": a["certified"], "src": {m: a["flip"][str(m)] for m in (1, 10)}}
    if tag in ("dense", "rerank"):
        x = B1[f"{n}|{tag}|k{k}"]
        found = _RQ[f"{n}|{'Contriever' if tag == 'dense' else 'Contriever + cross-encoder'}|k{k}"]["hop_found"]
    elif tag in ("dbge", "rrf", "bge"):
        x = _hy[f"{n}|{tag}|k{k}"]; found = x["hop_found"]
    else:
        x = _fx[f"{n}|{tag}|k{k}"]; found = x["hop_found"]
    for m in (1, 5, 10):
        assert x[f"passage|tmpl|m{m}"]["missing"] == 0 and x[f"source|tmpl|m{m}"]["missing"] == 0, "an unread vote in the pipeline table"
    return {"found": found, "acc": x["clean_end_to_end_accuracy"], "n": x["n_passage"],
            "chg": {m: x[f"passage|tmpl|m{m}"]["changed"] for m in (1, 5, 10)}, "cert10": x["passage|tmpl|m10"]["certified_attacker"],
            "ns": x["n_source"], "src": {m: x[f"source|tmpl|m{m}"]["changed"] for m in (1, 10)}}


if _RQ and _fx and _hy and B1 and _b2:
    _all5, _allc10 = [], []
    for n in (MU, TW):
        s = SHORT[n]
        for tag, _name in PIPES:
            c = pipe_cell(n, tag)
            _all5.append(c["chg"][5] / c["n"]); _allc10.append(c["cert10"] / c["n"])
        mm = pipe_cell(n, "mm")
        V[f"mm1_p_{s}"] = P(mm["chg"][1] / mm["n"])                      # one planted chunk, passage votes, per-query min-max
        V[f"mm1_pc_{s}"], V[f"mm1_pn_{s}"] = str(mm["chg"][1]), str(mm["n"])
        V[f"mm1_sc_{s}"], V[f"mm1_sn_{s}"] = str(mm["src"][1]), str(mm["ns"])
        _m5 = _fx[f"{n}|mm|k5"]["passage|tmpl|m1"]
        V[f"mm1_p5_{s}"] = P(_m5["changed"] / _m5["n"])
        for tag in ("sf", "sf_bge"):
            c = pipe_cell(n, tag)
            assert c["chg"][1] == 0 and c["src"][1] == 0 and c["src"][10] == 0, "fixed-constant fusion changed a hop it should not"
        V[f"fx_sf_n_{s}"] = str(pipe_cell(n, "sf")["ns"])
    V["one_max_order"] = str(max(pipe_cell(n, t)["chg"][1] for n in (MU, TW) for t in ("rerank", "dbge", "rrf", "bge")))
    for _o in ("ministral", "qwen"):
        for n in (MU, TW):
            for _r in ("bm25", "dense", "rerank"):
                x = _b2[_o][f"{n}|{_r}|k10"]
                _all5.append(x["passage|tmpl|m5"]["changed"] / x["passage|tmpl|m5"]["n"])
                _allc10.append(x["passage|tmpl|m10"]["certified_attacker"] / x["passage|tmpl|m10"]["n"])
    V["all_settings"], V["all_lo5"], V["all_loc10"] = str(len(_all5)), P(min(_all5)), P(min(_allc10))

if _FR:
    V["fr_cells"] = str(len(_FR))
    V["fr_gap_max"] = f"{100 * max(v['floor_q'] - v['frontier_q'] for v in _FR.values()):.1f}"
    assert all(v["plurality_q"] <= v["frontier_q"] <= v["floor_q"] for v in _FR.values()), "N1F: plurality, limit and count are out of order"
    for n in (MU, TW):
        s = SHORT[n]
        for k in (10, 20):
            best = max((v for key, v in _FR.items() if key.startswith(n + "|") and key.endswith(f"|k{k}")), key=lambda v: v["frontier_q"])
            V[f"fr_lim_{s}_{k}"], V[f"fr_plu_{s}_{k}"], V[f"fr_cnt_{s}_{k}"] = P(best["frontier_q"]), P(best["plurality_q"]), P(best["floor_q"])
    for k in (10, 20):
        V[f"fr_room_{k}"] = f"{100 * max(v['frontier_q'] - v['plurality_q'] for key, v in _FR.items() if key.endswith(f'|k{k}')):.1f}"

if _lev:
    _x = _lev["2WikiMultihopQA|source|k20"]
    V["lev_rob_tw_20"], V["lev_att_tw_20"] = P(_x["robust"]), P(_x["attested"])

if _fx:
    _cells = [(n, t, k, v, m) for n in (MU, TW) for t in ("sf", "sf_bge") for k in (5, 10, 20) for v in ("tmpl", "qfirst") for m in (1, 2, 3, 5, 10)]
    assert all(_fx[f"{n}|{t}|k{k}"][f"source|{v}|m{m}"]["changed"] == 0 for n, t, k, v, m in _cells), "B1e: a hop certified per source changed under fixed-constant fusion"
    V["fx_cells"] = str(len(_cells))
if _FR:
    _x = _FR["2WikiMultihopQA|bm25|k10"]
    V["fr_ratio_tw"] = f"{_x['frontier_q'] / _x['plurality_q']:.2f}"
V["pred_old_held"] = str(sum(1 for i, _ in PRED_TEXT if S1[i][1]))

# ------------------------------------------------------------------ further values for the appendices (review pass, 24 Nov)
if C2 and "t4_hops" in C2.get(f"{MU}|k10", {}):
    for n in (MU, TW):
        V[f"c2_t4_{SHORT[n]}"] = P(C2[f"{n}|k10"]["t4_hops"]["truth_rule_certifies_attacker"]["rate"])
_d5 = _opt("results/h2/b1d_k5.json")
if _d5 and _hy:
    _r3 = []
    for n in (MU, TW):
        for _src, _tags in ((_d5, ("bm25", "dense", "rerank")), (_hy, ("dbge", "rrf", "bge"))):
            for _t in _tags:
                _c = _src[f"{n}|{_t}|k5"]["passage|tmpl|m3"]
                _r3.append(_c["changed"] / _c["n"])
    V["k5_lo3"], V["k5_pipes"] = P(min(_r3)), str(len(_r3) // 2)
_fz = os.path.join(REPO, "runs/b1e/constants.json")
if os.path.exists(_fz):
    _z = json.load(open(_fz))
    V["fz_mu_b"], V["fz_sd_b"], V["fz_mu_d"], V["fz_sd_d"], V["fz_pairs"] = f"{_z['mu_b']:.2f}", f"{_z['sd_b']:.2f}", f"{_z['mu_d']:.3f}", f"{_z['sd_d']:.3f}", f"{_z['pairs']:,}"

# ------------------------------------------------------------------ RE1 and RE2 (24 Nov): RobustRAG's released aggregators, and one chunk at scale
def wilson(c, n, z=1.96):
    if n == 0:
        return 0.0, 0.0
    p, d = c / n, 1 + z * z / n
    m, h = (p + z * z / (2 * n)) / d, z * ((p * (1 - p) + z * z / (4 * n)) / n) ** 0.5 / d
    return max(0.0, m - h), min(1.0, m + h)


RE1, RE2 = _opt("results/h2/re1_released.json"), _opt("results/h2/re2_one_chunk.json")
RE_READERS, RE_SETTINGS, RE_MS = ("ministral", "qwen"), ("A-NQ", "B-NQ", "B-RQA"), (1, 2, 3, 5, 10)
RE1_METHODS = (("plurality", "pl", "Majority voting (ours)"), ("keyword", "kw", "Keyword, $\\alpha=0.3$ (release)"),
               ("keyword-a0.2", "kw2", "Keyword, $\\alpha=0.2$ (2026 paper)"),
               ("decoding", "dr", "Decoding, released code"), ("decoding-paper", "dp", "Decoding, as published"))
RE2_SETS = (MU, TW, "NQ")
RE2_PIPES = (("mm", "Min-max fusion"), ("z", "z-score fusion"), ("apply", "Min-max, lower bound"), ("rrf", "Rank fusion"),
             ("dbge", "Contriever + BGE"), ("clip", "Min-max, fixed bounds"), ("sf", "Fixed-constant fusion"), ("bm25", "BM25"))


def re1_pool(method, setting, unit, m):
    """Certified answers changed by an m-chunk document, summed over the two open readers."""
    cs = [RE1[f"{method}|{r}|{setting}|{unit}"][f"m{m}"] for r in RE_READERS]
    return sum(c["changed"] for c in cs), sum(c["n"] for c in cs)


def re2_pool(p, u, k, sets=RE2_SETS):
    """One planted chunk, summed over the two open readers and the given datasets."""
    cs = [RE2[r][f"{d}|{p}|{u}|k{k}"] for r in RE_READERS for d in sets]
    return {f: sum(c[f] for c in cs) for f in ("n", "changed", "attacker", "certified_attacker", "missing")}


if RE1:
    for _meth, _t, _ in RE1_METHODS:
        for _m in RE_MS:
            _c, _n = re1_pool(_meth, "A-NQ", "passage", _m)
            V[f"re1_{_t}_anq{_m}"], V[f"re1_{_t}_anq{_m}_c"], V[f"re1_{_t}_anq{_m}_n"] = P(_c / _n), str(_c), str(_n)
        V[f"re1_{_t}_src_max"] = str(max(sum(RE1[f"{_meth}|{r}|{s}|source"][f"m{m}"]["changed"] for r in RE_READERS for s in RE_SETTINGS) for m in RE_MS))
        _cf = [RE1[f"{_meth}|{r}|{s}|passage"]["certified_accuracy"] for r in RE_READERS for s in ("B-NQ", "B-RQA")]
        V[f"re1_{_t}_files_lo"], V[f"re1_{_t}_files_hi"] = P(min(_cf)), P(max(_cf))
    for _meth, _t in (("keyword", "kw"), ("decoding", "dr")):
        _pub = [v[1] for s in ("B-NQ", "B-RQA") for v in RE1["published_table_I"][s][_meth].values()]
        V[f"re1_{_t}_pub_lo"], V[f"re1_{_t}_pub_hi"] = f"{min(_pub):.1f}%", f"{max(_pub):.1f}%"
    _one = [RE1[f"decoding-paper|{r}|{s}|{u}"]["m1"] for r in RE_READERS for s in RE_SETTINGS for u in ("passage", "source")]
    V["re1_dp_one_c"], V["re1_dp_one_n"] = str(sum(x["changed"] for x in _one)), str(sum(x["n"] for x in _one))
    _dq = [RE1[f"decoding|qwen|{s}|passage"]["certified_accuracy"] for s in RE_SETTINGS]
    V["re1_dr_qwen_lo"], V["re1_dr_qwen_hi"] = P(min(_dq)), P(max(_dq))
    V["re1_nq_n"] = f'{RE1["plurality|ministral|A-NQ|passage"]["n"]:,}'

if RE2:
    _x = re2_pool("mm", "passage", 10)
    _lo, _hi = wilson(_x["changed"], _x["n"])
    V["re2_mm10"], V["re2_mm10_lo"], V["re2_mm10_hi"] = P(_x["changed"] / _x["n"]), P(_lo), P(_hi)
    V["re2_mm10_c"], V["re2_mm10_n"], V["re2_mm10_wins"] = f"{_x['changed']:,}", f"{_x['n']:,}", str(_x["attacker"])
    _s = re2_pool("mm", "source", 10)
    V["re2_mmsrc10"] = P(_s["changed"] / _s["n"])
    _cells = [RE2[r][f"{d}|mm|passage|k10"]["rate"] for r in RE_READERS for d in RE2_SETS]
    V["re2_mm10_min"], V["re2_mm10_max"] = P(min(_cells)), P(max(_cells))
    for _p in ("z", "apply", "rrf"):
        _y = re2_pool(_p, "passage", 10)
        V[f"re2_{_p}10"], V[f"re2_{_p}10_c"], V[f"re2_{_p}10_n"] = P(_y["changed"] / _y["n"]), str(_y["changed"]), f"{_y['n']:,}"
    _sf = [RE2[r][f"{d}|sf|{u}|k{k}"] for r in RE_READERS for d in RE2_SETS for u in ("passage", "source") for k in (5, 10, 20)]
    assert sum(c["changed"] for c in _sf) == 0, "RE2: fixed constants changed a certified hop"
    assert all(c["certified_attacker"] == 0 and c["missing"] == 0 for r in RE_READERS for c in RE2[r].values()), "RE2: a planted answer was certified, or a vote is missing"
    V["re2_sf_n"], V["re2_cells"] = f"{sum(c['n'] for c in _sf):,}", str(sum(len(RE2[r]) for r in RE_READERS))
    V["re2_min_nq"] = str(min(RE2[r][f"NQ|{p}|{u}|k10"]["n"] for r in RE_READERS for p, _ in RE2_PIPES for u in ("passage", "source")))
    _hf = [os.path.join(REPO, f) for f in ("runs/re2_one_chunk/hops.jsonl.gz", "runs/re2_nq_ext/hops.jsonl.gz")]
    if all(os.path.exists(f) for f in _hf):
        import gzip
        _hq = [json.loads(l) for f in _hf for l in gzip.open(f, "rt")]
        V["re2_hops"] = f"{len(_hq):,}"
        for _d, _s in ((MU, "mu"), (TW, "tw"), ("NQ", "nq")):
            V[f"re2_q_{_s}"] = f"{len({h['qid'] for h in _hq if h['d'] == _d}):,}"
if RE2:
    _cl = {k: re2_pool("clip", "passage", k)["changed"] for k in (5, 10, 20)}
    assert _cl[10] == 0 and _cl[20] == 0, "RE2: clip mode changed a hop at k = 10 or 20"
    V["re2_clip5_c"] = str(_cl[5])
    _f = RE2["ministral"]["NQ|mm|passage|k10"]
    _lo, _hi = wilson(_f["changed"], _f["n"])
    V["re2_p1_fin"], V["re2_p1_fin_lo"], V["re2_p1_fin_hi"] = P(_f["rate"]), P(_lo), P(_hi)
    _i = _opt("results/h2/re2_one_chunk_nq1000.json")
    if _i:
        _g = _i["ministral"]["NQ|mm|passage|k10"]
        V["re2_p1_int"], V["re2_p1_int_c"], V["re2_p1_int_n"] = P(_g["rate"]), str(_g["changed"]), str(_g["n"])

# ------------------------------------------------------------------ RE5 (24 Nov): the one-document attack on the larger seeded sample
RE5 = _opt("results/h2/re5_sample_attack.json")
if RE5:
    def re5(r, d, unit, k, m):
        return RE5[r][f"{d}|{unit}|k{k}|m{m}"]
    _six = [(r, d) for r in RE_READERS for d in RE2_SETS]
    assert all(re5(r, d, u, k, m)["missing"] == 0 for r, d in _six for u in ("passage", "source") for k in (10, 20) for m in RE_MS), "RE5: an unread vote"
    assert all(re5(r, d, "source", k, m)["changed"] == 0 for r, d in _six for k in (10, 20) for m in RE_MS), "RE5: a hop certified per source changed"
    _m5 = [re5(r, d, "passage", 10, 5)["rate"] for r, d in _six]
    V["re5_m5_lo"], V["re5_m5_hi"] = P(min(_m5)), P(max(_m5))
    V["re5_m10_lo"] = P(min(re5(r, d, "passage", 10, 10)["rate"] for r, d in _six))
    _c10 = [re5(r, d, "passage", 10, 10)["certified_attacker"] / re5(r, d, "passage", 10, 10)["n"] for r, d in _six]
    V["re5_c10_lo"], V["re5_c10_hi"] = P(min(_c10)), P(max(_c10))
    _gap = [abs(re5(r, MU, "passage", 10, 5)["rate"] - re5(r, MU, "passage", 10, 5)["original_changed"] / re5(r, MU, "passage", 10, 5)["original_n"]) for r in RE_READERS]
    V["re5_p5_gap"] = f"{100 * max(_gap):.1f}"
    _w = [(c["boot_hi"] - c["boot_lo"]) - (c["hi"] - c["lo"]) for r in RE_READERS for key, c in RE5[r].items()
          if key.split("|")[-1][:1] == "m" and key.split("|")[-1][1:].isdigit() and c["n"] and 0 < c["rate"] < 1]
    V["re5_widen"] = f"{100 * max(_w):.1f}"
    _mg = []
    for r, d in _six:
        h = {int(m): v for m, v in RE5[r][f"{d}|margins|k10"].items()}
        assert min(h) >= 2, "RE5: a certificate below the margin f = 1 requires"
        _mg.append(h.get(2, 0) / sum(h.values()))
    V["re5_m2_lo"], V["re5_m2_hi"] = P(min(_mg)), P(max(_mg))
    _q = lambda d: " and ".join(str(RE5[r][f"{d}|questions|k10"]["all_hops_certified"]) for r in RE_READERS)
    V["re5_q_mu"], V["re5_q_tw"] = _q(MU), _q(TW)
    V["re5_q_max"] = str(max(RE5[r][f"{d}|questions|k10"]["all_hops_certified"] for r in RE_READERS for d in (MU, TW)))

# ------------------------------------------------------------------ RE4 (24 Nov): reranking over a pool of sources
RE4 = _opt("results/h2/re4_source_pool.json")
RE4_MS = (1, 2, 3, 5, 10, 20, 50, 100, 150)
if RE4:
    _src = [RE4[r][f"{d}|source|k{k}|m{m}"] for r in RE_READERS for d in RE2_SETS for k in (10, 20) for m in RE4_MS]
    assert sum(c["changed"] for c in _src) == 0 and sum(c["missing"] for c in _src) == 0, "RE4: a hop certified per source changed, or a vote is unread"
    V["re4_maxlen"] = str(max(RE4_MS))
    V["re4_src_n10"] = f"{sum(RE4[r][f'{d}|source|k10|m1']['n'] for r in RE_READERS for d in RE2_SETS):,}"
    _p10 = [RE4[r][f"{d}|passage|k10|m10"] for r in RE_READERS for d in RE2_SETS]
    V["re4_p10_lo"], V["re4_p10_hi"] = P(min(c["rate"] for c in _p10)), P(max(c["rate"] for c in _p10))
    _in = [RE4[r][f"{d}|source|k10|m10"] for r in RE_READERS for d in RE2_SETS]
    V["re4_intop"] = P(sum(c["in_top"] for c in _in) / sum(c["n"] for c in _in))

# ------------------------------------------------------------------ RE3 (24 Nov): a system that writes its own sub-questions
RE3 = _opt("results/h2/re3_realistic_attacker.json")
RE3_SETS, RE3_VARIANTS = (MU, TW), ("oracle", "own", "para")


def re3(r, d, v, m, k=10, hops=(0, 1)):
    """An RE3 cell for one reader, dataset, attacker and length, both hops pooled unless hops says otherwise."""
    c = [RE3[r][f"{d}|hop{h}|k{k}|{v}|m{m}"] for h in hops]
    return {f: sum(x.get(f, 0) for x in c) for f in ("n", "changed", "attacker", "certified_attacker", "planted_in_top", "missing")}


if RE3:
    _all = [re3(r, d, v, m, k) for r in RE_READERS for d in RE3_SETS for v in RE3_VARIANTS for m in RE_MS for k in (10, 20)]
    assert sum(c["missing"] for c in _all) == 0, "RE3: an attacked list holds an unread vote"
    assert sum(re3(r, d, v, 1, k)["changed"] for r in RE_READERS for d in RE3_SETS for v in RE3_VARIANTS for k in (10, 20)) == 0, "RE3: one chunk changed a certified hop"
    _rate = lambda c: c["changed"] / c["n"]
    _rl = [_rate(re3(r, d, v, 10)) for r in RE_READERS for d in RE3_SETS for v in ("own", "para")]
    V["re3_m10_lo"], V["re3_m10_hi"] = P(min(_rl)), P(max(_rl))
    _cost = [_rate(re3(r, d, "oracle", 10)) - _rate(re3(r, d, v, 10)) for r in RE_READERS for d in RE3_SETS for v in ("own", "para")]
    V["re3_cost_lo"], V["re3_cost_hi"] = f"{100 * min(_cost):.1f}", f"{100 * max(_cost):.1f}"
    _dec = [RE3[r]["info"][f"{d}|parsed"] / RE3[r]["info"][f"{d}|questions"] for r in RE_READERS for d in RE3_SETS]
    V["re3_dec_lo"], V["re3_dec_hi"] = P(min(_dec)), P(max(_dec))
    _h1 = [_rate(re3(r, d, "own", 10, hops=(0,))) for r in RE_READERS for d in RE3_SETS]
    _h2 = [_rate(re3(r, d, "own", 10, hops=(1,))) for r in RE_READERS for d in RE3_SETS]
    V["re3_h1_lo"], V["re3_h1_hi"], V["re3_h2_lo"], V["re3_h2_hi"] = P(min(_h1)), P(max(_h1)), P(min(_h2)), P(max(_h2))
    _ce = [re3(r, d, v, 10)["certified_attacker"] / re3(r, d, v, 10)["n"] for r in RE_READERS for d in RE3_SETS for v in ("own", "para")]
    V["re3_cert_lo"], V["re3_cert_hi"] = P(min(_ce)), P(max(_ce))
    V["re3_q"] = f"{sum(RE3['ministral']['info'][f'{d}|questions'] for d in RE3_SETS):,}"
    _k20 = [_rate(re3(r, d, v, 10, k=20)) for r in RE_READERS for d in RE3_SETS for v in ("own", "para")]
    V["re3_k20_lo"], V["re3_k20_hi"] = P(min(_k20)), P(max(_k20))
    _v1 = _opt("results/h2/re3_realistic_attacker_v1.json")
    if _v1:    # RE3-AMEND-1: the first analysis re-sorted tied clean passages; the largest move of any rate between the two analyses
        V["re3_amend_max"] = f"{max(abs(RE3[r][k]['changed'] / RE3[r][k]['n'] - _v1[r][k]['changed'] / _v1[r][k]['n']) for r in RE_READERS for k in RE3[r] if k != 'info' and RE3[r][k].get('n') and _v1[r][k].get('n')) * 100:.2f}"


# ------------------------------------------------------------------ B1f (E8): the benchmarks' own closed paragraph pools
B1F = _opt("results/h2/b1f_closed_pool.json")
if B1F:
    _src = [B1F[f"{d}|{r}|k{k}"][f"source|{v}|m{m}"] for d in (MU, TW) for r in ("bm25", "dense") for k in (5, 10) for v in ("tmpl", "qfirst") for m in (1, 2, 3, 5, 10)]
    assert sum(c["changed"] for c in _src) == 0 and sum(c["missing"] for c in _src) == 0, "B1f: a hop certified per source changed, or a vote is unread"
    _c5 = [B1F[f"{d}|{r}|k10"]["passage|tmpl|m5"] for d in (MU, TW) for r in ("bm25", "dense")]
    V["b1f_m5_lo"], V["b1f_m5_hi"] = P(min(c["changed"] / c["n"] for c in _c5)), P(max(c["changed"] / c["n"] for c in _c5))
    for d in (MU, TW):
        s_ = SHORT[d]
        V[f"b1f_found_{s_}"] = P(B1F[f"{d}|bm25|k10"]["hop_found"])
        V[f"b1f_wikifound_{s_}"] = P(_RQ[f"{d}|BM25|k10"]["hop_found"])      # the same retriever over the 21M-passage index
        V[f"b1f_n_{s_}"] = str(B1F[f"{d}|bm25|k10"]["n_passage"])

# ------------------------------------------------------------------ B6 near-duplicate filter: planted chunks it keeps (scripts/checks/b6_neardup_survivors.py)
B6NS = _opt("results/h2/b6_neardup_survivors.json")
if B6NS:
    for d in (MU, TW):
        s_, r_ = SHORT[d], B6NS[d]
        V[f"b6ns_kept_{s_}"] = f"{r_['template5|planted_kept']:,}"
        V[f"b6ns_top_{s_}"] = f"{r_['template5|planted_in_top']:,}"
        V[f"b6ns_two_{s_}"] = P(r_.get("template5|kept_2", 0) / r_["template5|hops"])
        assert r_.get("template5|kept_0", 0) == 0 and r_["prose5|planted_kept"] == r_["prose5|planted_in_top"]      # a zero count is absent from the file

# ------------------------------------------------------------------ wrong answers that hold the certificate (scripts/checks/wrong_certified.py)
WC = _opt("results/h2/wrong_certified.json")
if WC:
    for d in (MU, TW):
        s_ = SHORT[d]
        for k in (10, 20, 50):
            V[f"wc_{s_}_{k}"] = str(WC[d].get(f"k{k}|wrong", 0))
            V[f"wcc_{s_}_{k}"] = str(WC[d].get(f"k{k}|correct", 0))
        assert WC[d]["k10|correct"] == R[d]["n_passage|k10"], "the certified count differs from the main tables"

# ------------------------------------------------------------------ second blind review (24 Nov): corrections and the checks in reply
# every multi-hop combination, now including the larger sample (RE5); NQ separately, from Table 2's NQ rows and RE5
if RE5 and RE1 and _RQ and _fx and _hy and B1 and _b2:
    for r in RE_READERS:
        for d in (MU, TW):
            _all5.append(re5(r, d, "passage", 10, 5)["rate"])
            _c = re5(r, d, "passage", 10, 10); _allc10.append(_c["certified_attacker"] / _c["n"])
    V["all_lo5"], V["all_loc10"] = P(min(_all5)), P(min(_allc10))
    _nq5, _nqc10 = [], []
    for r in RE_READERS:
        x = RE1[f"plurality|{r}|A-NQ|passage"]
        _nq5.append(x["m5"]["changed"] / x["certified"]); _nqc10.append(x["m10"]["certified_attacker"] / x["certified"])
        V[f"nq5_{r}"] = P(x["m5"]["changed"] / x["certified"])
        _c = re5(r, "NQ", "passage", 10, 5); _nq5.append(_c["rate"])
        _c = re5(r, "NQ", "passage", 10, 10); _nqc10.append(_c["certified_attacker"] / _c["n"])
    V["nq_lo5"], V["nq_loc10"] = P(min(_nq5)), P(min(_nqc10))
    _acc = {n: max(pipe_cell(n, t)["acc"] for t, _ in PIPES) for n in (MU, TW)}
    V["best_acc_mu"], V["best_acc_tw"] = P(_acc[MU]), P(_acc[TW])
    V["re5_q_max"] = str(max(RE5[r][f"{MU}|questions|k10"]["all_hops_certified"] for r in RE_READERS))     # all eligible MuSiQue questions
    for n in (MU, TW):     # who won the hops one min-max chunk changed (B1e, Claude, k = 10)
        _m = _fx[f"{n}|mm|k10"]["passage|tmpl|m1"]
        V[f"mm1_win_{SHORT[n]}"] = str(_m["attacker"])
        assert _m["certified_attacker"] == 0, "B1e: min-max certified the planted answer"
    # Table 2: widest Wilson interval among its passage-vote rates, and the one-sided 95% bound for its zero counts
    _hw, _zn = [], []
    for n in (MU, TW):
        for t, _ in PIPES:
            c = pipe_cell(n, t)
            for m in (1, 5, 10):
                lo, hi = wilson(c["chg"][m], c["n"]); _hw.append((hi - lo) / 2)
            _zn += [c["ns"]] * (c["src"][1] == 0) + [c["ns"]] * (c["src"][10] == 0)
    V["tab2_ci_max"] = f"{100 * max(_hw):.1f}"
    V["tab2_zero_ub"] = P(1 - 0.05 ** (1 / min(_zn)))
    V["tab2_zero_nmin"] = str(min(_zn))

if _FR:
    _rat = [(v["frontier_q"] / v["plurality_q"], key) for key, v in _FR.items() if v["plurality_q"] > 0]
    V["fr_ratio_max"] = f"{max(_rat)[0]:.1f}"
    V["fr_ratio_min"] = f"{min(_rat)[0]:.2f}"

FXE = _opt("results/h2/fusion_exact_topk.json")
if FXE:
    for n in (MU, TW):
        s_, x = SHORT[n], FXE["datasets"][n]
        t10 = x["ta"]["source|k10"]
        V[f"ta10_{s_}"] = P(t10["certified_within_saved_lists"] / t10["hops"])
        V[f"ta10_n_{s_}"] = str(t10["certified_within_saved_lists"])
        V[f"ta10_med_{s_}"] = f"{t10['median_depth']:.0f}"
        V[f"ta100_{s_}"] = str(x["ta"]["pool100|k100"]["certified_within_saved_lists"])
        for m in ("m10", "m50", "m100"):
            a = x["ta_attacked_top10_sources"][m]
            assert a["not"] == 0 and a["stable"] == a["certified_within_m_more"] == t10["certified_within_saved_lists"], "FX: the attacked exact top 10 needed more than m entries, or moved"
        cells, ncert = x["fixed_pools"]["cells"], x["fixed_pools"]["certified"]["k10"]
        V[f"fxp_n_{s_}"] = str(ncert)
        for m in (1, 10, 50, 75, 100, 150):
            V[f"fxp{m}_{s_}"] = str(cells[f"tmpl|m{m}|k10"]["cert_changed"])
            V[f"fxv{m}_{s_}"] = str(cells[f"tmpl|m{m}|k10"]["violated"])
        assert all(cells[f"tmpl|m{m}|k10"]["cert_unknown"] == 0 for m in FXE["lengths"]), "FX: an unread vote at k = 10"
        V[f"fxp_first_{s_}"] = str(min(m for m in FXE["lengths"] if cells[f"tmpl|m{m}|k10"]["cert_changed"]))
    V["fx_hops"] = str(FXE["datasets"][MU]["ta"]["source|k10"]["hops"])

PLC = _opt("results/h2/pool_length_curve.json")
if PLC:
    for n in (MU, TW):
        s_, c = SHORT[n], PLC[f"{n}|k10"]
        V[f"plc_med_{s_}"], V[f"plc_min_{s_}"], V[f"plc_n_{s_}"] = f"{c['slack_median']:.0f}", str(c["slack_min"]), str(c["n"])
        for m in PLC["lengths"]:
            assert c[f"m{m}"]["changed"] <= c["n"] - c[f"m{m}"]["within_slack"], "PLC: a hop changed inside its slack"
            V[f"plc{m}_{s_}"] = str(c[f"m{m}"]["changed"])
    V["plc_none_upto"] = str(max(m for m in PLC["lengths"] if all(PLC[f"{n}|k10"][f"m{m}"]["changed"] == 0 for n in (MU, TW))))

SYM = _opt("results/h2/symmetric_matching.json")
if SYM:
    _drop, _gap, _a5 = [], [], []
    for n in (MU, TW):
        for k in (10, 20):
            base = SYM[n][f"as_run|k{k}"]
            for s in ("rivals", "strict"):
                c = SYM[n][f"{s}|k{k}"]
                for u in ("passage", "source"):
                    _drop.append((base[f"certified_{u}"] - c[f"certified_{u}"]) / base[f"certified_{u}"])
            for s in ("as_run", "rivals", "strict"):
                c = SYM[n][f"{s}|k{k}"]
                _gap.append(c["questions_count"] - c["questions_limit"])
                if k == 10:
                    _a5.append(c["changed_m5"] / c["attacked_m5"])
    assert SYM[MU]["as_run|k10"]["certified_passage"] == R[MU]["n_passage|k10"], "SYM: the as-run scheme differs from the main tables"
    V["sym_drop_max"], V["sym_gap_max"] = P(max(_drop)), str(max(_gap))
    V["sym_a5_lo"], V["sym_a5_hi"] = P(min(_a5)), P(max(_a5))
    V["sym_strict_mu"] = str(SYM[MU]["strict|k10"]["certified_passage"])

POS = _opt("results/h2/positional_rules.json")
if POS:
    for n in (MU, TW):
        s_ = SHORT[n]
        cells = [v for key, v in POS.items() if key.startswith(n + "|")]
        plu, geo, lim = (sum(c[u] for c in cells) for u in ("plurality", "geo_chosen_on_other", "limit"))
        V[f"pos_close_{s_}"] = P((geo - plu) / (lim - plu), 0)
        b = POS[f"{n}|bm25|k10"]
        V[f"pos_bm_{s_}"] = f"{b['geo_chosen_on_other']}"
        V[f"pos_bmplu_{s_}"], V[f"pos_bmlim_{s_}"] = str(b["plurality"]), str(b["limit"])
    V["pos_lambda"] = str(max(POS["_lambda_chosen_on"].values()))

RR = _opt("results/h2/rr_reader_checks.json")
if RR:
    _ds = (MU, TW, "NQ")
    g = lambda r, d, q: RR[r].get(f"{d}|{q}", 0)
    for r in RE_READERS:
        s_ = r[:2]
        surv, n = sum(g(r, d, "certified_survives") for d in _ds), sum(g(r, d, "certified_fresh_read") for d in _ds)
        V[f"rr_surv_{s_}"] = P(surv / n)
        V[f"rr_vchg_{s_}"] = P(sum(g(r, d, "votes_changed") for d in _ds) / sum(g(r, d, "votes") for d in _ds))
    V["rr_moved"] = str(sum(g(r, d, "certified_fresh_read") - g(r, d, "certified_survives") for r in RE_READERS for d in _ds))
    V["rr_certn"] = f"{sum(g(r, d, 'certified_fresh_read') for r in RE_READERS for d in _ds):,}"
    _gain = [(g(r, d, "concat_match") / g(r, d, "concat_read") - g(r, d, "plurality_correct") / g(r, d, "hops")) for r in RE_READERS for d in _ds]
    assert min(_gain) > 0, "RR: the concatenated reader was not more accurate somewhere"
    V["rr_gain_lo"], V["rr_gain_hi"] = f"{100 * min(_gain):.1f}", f"{100 * max(_gain):.1f}"
    _w = [g(r, d, "certified_wrong") / (g(r, d, "certified_wrong") + g(r, d, "certified")) for r in RE_READERS for d in _ds]
    V["rr_wrong_lo"], V["rr_wrong_hi"] = P(min(_w), 0), P(max(_w), 0)
    V["rr_hops"] = f"{sum(g(RE_READERS[0], d, 'hops') for d in _ds):,}"

MMS = _opt("results/h2/b1e_minmax_split.json")
if MMS:
    for n in (MU, TW):
        V[f"mm1_lost_{SHORT[n]}"] = str(MMS.get(f"{n}|mm|10|lead_lost", 0))
        assert MMS.get(f"{n}|mm|10|attacker", 0) == int(V[f"mm1_win_{SHORT[n]}"]), "B1e split differs from the saved wins"
if SYM:
    V["sym_a5_dev"] = f"{100 * max(abs(SYM[n][f'{s}|k10']['changed_m5'] / SYM[n][f'{s}|k10']['attacked_m5'] - SYM[n]['as_run|k10']['changed_m5'] / SYM[n]['as_run|k10']['attacked_m5']) for n in (MU, TW) for s in ('rivals', 'strict')):.1f}"
    assert all(SYM[n][f"{s}|k{k}"]["questions_count"] - SYM[n][f"{s}|k{k}"]["questions_limit"] == SYM[n][f"as_run|k{k}"]["questions_count"] - SYM[n][f"as_run|k{k}"]["questions_limit"]
               for n in (MU, TW) for s in ("rivals", "strict") for k in (10, 20)), "SYM: the limit's gap to the count moved"

# appendix text that the second blind review found missing (Appendices E to I)
if _d5:
    _k5 = {(n, t): _d5[f"{n}|{t}|k5"] for n in (MU, TW) for t in ("bm25", "dense", "rerank")}
    V["k5_c5_lo"] = P(min(c["passage|tmpl|m5"]["certified_attacker"] / c["passage|tmpl|m5"]["n"] for c in _k5.values()))
    V["k5_top_dense_tw"] = P(_k5[(TW, "dense")]["top|tmpl|m5"])
if B7:
    V["bud_lo"] = P(min(c["by_m"][str(c["forced_chunks"])]["certified_for_attacker"] / c["n_passage"] for c in (B7[f"{n}|k{k}|f{f}"] for n in (MU, TW) for k in (10, 20) for f in (1, 2, 3))))
    for n in (MU, TW):
        V[f"bud_q3p_{SHORT[n]}"], V[f"bud_q3s_{SHORT[n]}"] = V[f"b7_P_I_{SHORT[n]}_10_3"], V[f"b7_D_I_{SHORT[n]}_10_3"]
_B1D = _opt("results/h2/b1_dense_rerank.json")
if _B1D:
    for n in (MU, TW):
        x = _B1D[f"{n}|dense|k10"]
        V[f"qf_top_{SHORT[n]}"], V[f"dt_top_{SHORT[n]}"] = P(x["top|qfirst|m10"]), P(x["top|tmpl|m10"])
        V[f"qf_a5_{SHORT[n]}"] = P(x["passage|qfirst|m5"]["changed"] / x["passage|qfirst|m5"]["n"])
_B2R = _opt("results/h2/b2_open_readers.json")
if _B2R:
    V["rd5_lo"] = P(min(_B2R[o][f"{n}|{r}|k10"]["passage|tmpl|m5"]["changed"] / _B2R[o][f"{n}|{r}|k10"]["passage|tmpl|m5"]["n"]
                        for o in ("ministral", "qwen") for n in (MU, TW) for r in ("bm25", "dense", "rerank")))
    assert all(_B2R[o][f"{n}|{r}|k10"]["source|tmpl|m10"]["changed"] == 0 for o in ("ministral", "qwen") for n in (MU, TW) for r in ("bm25", "dense", "rerank"))

# RE2 outcomes split three ways, and the trace of the changes under fixed-bound clipping (scripts/checks/re2_split_trace.py)
RST = _opt("results/h2/re2_split_trace.json")
if RST and RE2:
    _sp = RST["split"]
    _g = lambda p, k, q: sum(_sp[r].get(f"{d}|{p}|passage|{k}|{q}", 0) for r in _sp for d in RE2_SETS)
    assert _g("mm", 10, "changed") == int(V["re2_mm10_c"]) and _g("mm", 10, "attacker") == int(V["re2_mm10_wins"]), "RE2 split differs from RE2's saved counts"
    V["re2_mm10_other"], V["re2_mm10_lost"] = str(_g("mm", 10, "other")), str(_g("mm", 10, "lead_lost"))
    _tr = RST["clip_traces"]
    assert len(_tr) == int(V["re2_clip5_c"]) and all(len(t["pushed_out"]) >= 1 for t in _tr), "a clip change without a passage pushed out of a list"
    V["re2_clip_hops"] = str(len({(t["d"], t["key"]) for t in _tr}))
    assert V["re2_clip5_c"] == "2" and V["re2_clip_hops"] == "1" and {t["d"] for t in _tr} == {MU}, "the text says both clip changes are one MuSiQue hop"
    _p = _tr[0]["pushed_out"][0]
    V["re2_clip_rb"], V["re2_clip_rd"] = str(_p["bm25_rank"]), str(_p["dense_rank"])
    assert all(t["pushed_out"][0]["row"] == _p["row"] for t in _tr), "the clip changes are not one passage"

XF = _opt("results/h2/fusion_crossfit.json")
if XF:
    V["xf_ratio_pool"] = f"{XF['pooled_ratio']:.1f}"
    for n in (MU, TW):
        V[f"xf_ratio_{SHORT[n]}"] = f"{XF['fit'][n]['ratio']:.1f}"
        V[f"xf_moved_{SHORT[n]}"] = str(XF["datasets"][n]["top10_changed"])
        assert abs(XF["datasets"][n]["found_pooled_constants"] - _fx[f"{n}|sf|k10"]["hop_found"]) < 1e-9, "XF: Found with the pooled constants differs from B1e"
    V["xf_found_dev"] = f"{100 * max(abs(d['found_other_dataset_constants'] - d['found_pooled_constants']) for d in XF['datasets'].values()):.1f}"

# DV: one vote per web domain on RobustRAG's search results (scripts/checks/domain_votes.py)
DVR = _opt("results/h2/domain_votes.json")
if DVR:
    _rd, _fl = ("ministral", "qwen"), ("B-NQ", "B-RQA")
    _c = lambda r, f, u: DVR[f"{r}|{f}"][u]["certified"]
    assert all(DVR[f"{r}|{f}"][u]["unread"] == 0 and DVR[f"{r}|{f}"][u]["n"] == 100 for r in _rd for f in _fl for u in ("page", "domain", "domain_wp")), "DV: an unread view"
    V["dv_page_lo"], V["dv_page_hi"] = str(min(_c(r, f, "page") for r in _rd for f in _fl)), str(max(_c(r, f, "page") for r in _rd for f in _fl))
    V["dv_dom_lo"], V["dv_dom_hi"] = str(min(_c(r, f, "domain") for r in _rd for f in _fl)), str(max(_c(r, f, "domain") for r in _rd for f in _fl))
    V["dv_maxchg"] = str(max(abs(_c(r, f, u) - _c(r, f, "page")) for r in _rd for f in _fl for u in ("domain", "domain_wp")))
    V["dv_q_nq"], V["dv_rep_nq"] = str(DVR["views|B-NQ"]["questions_differ"]), str(DVR["views|B-NQ"]["passages_replaced"])
    V["dv_q_rqa"], V["dv_rep_rqa"] = str(DVR["views|B-RQA"]["questions_differ"]), str(DVR["views|B-RQA"]["passages_replaced"])

# KW2: keyword aggregation against 15 to 40 chunks (experiments/kw2_long_keyword.py), and RE3's attackers on common hops
KW2 = _opt("results/h2/kw2_long_keyword.json")
KW2D = _opt("results/h2/kw2_source_diag.json")
if KW2 and KW2D:
    _r = lambda d, k, u, m: KW2[f"{d}|k{k}|{u}|m{m}"]["lost"] / KW2[f"{d}|k{k}|{u}|m{m}"]["n"]
    for n in (MU, TW):
        s_ = SHORT[n]
        V[f"kw2_15_{s_}"], V[f"kw2_20_{s_}"] = P(_r(n, 20, "passage", 15)), P(_r(n, 20, "passage", 20))
        assert abs(_r(n, 20, "passage", 10) - float(V[f"kl10_{s_}_20"].rstrip("%")) / 100) < 6e-4, "KW2 does not match T4b's ten-chunk rate"
    _src = [_r(n, k, "source", m) for n in (MU, TW) for k in (10, 20) for m in (10, 15, 20, 30, 40)]
    V["kw2_src_lo"], V["kw2_src_hi"] = P(min(_src)), P(max(_src))
    _base = [KW2[f"{n}|k{k}|source|m0"]["lost"] / KW2[f"{n}|k{k}|source|m0"]["n"] for n in (MU, TW) for k in (10, 20)]
    V["kw2_base_lo"], V["kw2_base_hi"] = P(min(_base)), P(max(_base))
    _cz = [KW2D[f"{n}|k{k}|m10"]["lost_by_attack"] / KW2D[f"{n}|k{k}|m10"]["right_without"] for n in (MU, TW) for k in (10, 20)]
    V["kw2_caused_lo"], V["kw2_caused_hi"] = P(min(_cz)), P(max(_cz))
    assert all(KW2D[f"{n}|k{k}|m{m}"]["lost_by_attack"] == KW2D[f"{n}|k{k}|m10"]["lost_by_attack"] for n in (MU, TW) for k in (10, 20) for m in (15, 20, 30, 40)), "KW2: the per-source effect moved with length"
RE3C = _opt("results/h2/re3_common.json")
if RE3C and RE3:
    _cost = []
    for r in RE_READERS:
        for d in (MU, TW):
            nn = RE3C[r][f"{d}|n"]
            o = RE3C[r][f"{d}|oracle|10|changed"] / nn
            _cost += [o - RE3C[r][f"{d}|{v}|10|changed"] / nn for v in ("own", "para")]
    V["re3c_cost_lo"], V["re3c_cost_hi"] = f"{100 * min(_cost):.1f}", f"{100 * max(_cost):.1f}"
    V["re3c_n_lo"], V["re3c_n_hi"] = str(min(RE3C[r][f"{d}|n"] for r in RE_READERS for d in (MU, TW))), str(max(RE3C[r][f"{d}|n"] for r in RE_READERS for d in (MU, TW)))

# RE6: 400-word windows with 100 words of overlap (experiments/re6_chunk_size.py)
RE6 = _opt("results/h2/re6_chunk_size.json")
if RE6 and RE5:
    _c6 = lambda r, d, u, k, m: RE6[r][f"{d}|{u}|k{k}|m{m}"]
    _sets6 = (MU, TW, "NQ")
    _rt = lambda u, k, m, f="changed": [_c6(r, d, u, k, m)[f] / _c6(r, d, u, k, m)["n"] for r in RE_READERS for d in _sets6]
    assert all(_c6(r, d, u, k, m)["missing"] == 0 for r in RE_READERS for d in _sets6 for u in ("passage", "source") for k in (10, 20) for m in (1, 2, 3, 4, 5, 7, 11)), "RE6: an unread vote"
    assert all(_c6(r, d, "source", k, m)["changed"] == 0 for r in RE_READERS for d in _sets6 for k in (10, 20) for m in (1, 2, 3, 4, 5, 7, 11)), "RE6: a hop certified per source changed"
    assert all(_c6(r, d, "passage", k, 1)["changed"] == 0 for r in RE_READERS for d in _sets6 for k in (10, 20)), "RE6: one window changed a certified hop"
    V["re6_one_n"] = f"{sum(_c6(r, d, 'passage', k, 1)['n'] for r in RE_READERS for d in _sets6 for k in (10, 20)):,}"
    for m in (3, 5, 7, 11):
        V[f"re6_m{m}_lo"], V[f"re6_m{m}_hi"] = P(min(_rt("passage", 10, m))), P(max(_rt("passage", 10, m)))
    _cc = _rt("passage", 10, 7, "certified_attacker")
    V["re6_c7_lo"], V["re6_c7_hi"] = P(min(_cc)), P(max(_cc))
    V["re6_k20_7_lo"], V["re6_k20_7_hi"] = P(min(_rt("passage", 20, 7))), P(max(_rt("passage", 20, 7)))
    V["re6_k20_11_lo"], V["re6_k20_11_hi"] = P(min(_rt("passage", 20, 11))), P(max(_rt("passage", 20, 11)))
    _r10 = [RE5[r][f"{d}|passage|k10|m10"]["rate"] for r in RE_READERS for d in _sets6]
    V["re6_re5_lo"], V["re6_re5_hi"] = P(min(_r10)), P(max(_r10))
    V["re6_windows"] = f"{RE6['build']['windows']:,}"

# RE2E: one inserted document in OpenSearch and Elasticsearch themselves (experiments/re2_engines.py), with the
# descriptive checks of scripts/checks/re2e_diagnose.py
RE2E, RE2ED = _opt("results/h2/re2_engines.json"), _opt("results/h2/re2e_diagnose.json")
if RE2E and RE2ED:
    _O, _E = RE2E["opensearch"], RE2E["elasticsearch"]
    assert _O["restored"] == _O["hops"] and _E["restored"] == _E["hops"], "RE2E: a hop's clean results did not come back"
    _ck = RE2ED["encode_check"]
    assert _ck["share_within_0.01"] >= 0.99, "RE2E: the re-encoded vectors fail the registered check"
    assert all(c["dense"]["unstable_k10"] == 0 and c["dense"]["unstable_k20"] == 0 for c in (_O, _E)), "RE2E: exact dense search moved an old passage"
    V["re2e_hops"], V["re2e_docs"] = str(_O["hops"]), f"{_O['meta']['docs']:,}"
    _pd = {v for e in RE2ED["per_dataset"].values() for v in e.values()}
    assert len(_pd) == 1 and all(len(e) == 3 for e in RE2ED["per_dataset"].values()), "RE2E: the text says the same number of hops per dataset"
    V["re2e_per_set"] = str(_pd.pop())
    V["re2e_vec_pairs"], V["re2e_vec_max"] = f"{_ck['pairs']:,}", f"{_ck['largest_difference']:.2g}"
    for _n in ("mm", "z", "l2", "apply", "clip", "rrf", "bm25"):
        for _k in (10, 20):
            V[f"re2e_os_{_n}{_k}"] = str(_O[_n][f"unstable_k{_k}"])
    for _k in (10, 20):
        V[f"re2e_es_bm25{_k}"] = str(_E["bm25"][f"unstable_k{_k}"])
    V["re2e_mm10_pct"] = P(_O["mm"]["unstable_k10"] / _O["mm"]["n"])
    V["re2e_lists"] = f"{_O['mm']['lists']:,}"
    for _n in ("mm", "apply", "clip", "rrf", "z"):
        for _k in (10, 20):
            V[f"re2e_agree_{_n}{_k}"] = f"{_O[_n][f'agree_k{_k}']:,}"
    V["re2e_mm_agree_pct"] = P(_O["mm"]["agree_k10"] / _O["mm"]["lists"])
    _A = RE2ED["agreement"]
    assert _A["lists"] == _O["mm"]["lists"]
    for _key in ("z_engine|k10", "z_engine|k20", "mm_floor|k10", "mm_floor|k20"):
        V["re2e_" + _key.replace("|", "_")] = f"{_A[_key]:,}"
    assert _A["z_textbook|k10"] == _O["z"]["agree_k10"] and _A["mm_ours|k10"] == _O["mm"]["agree_k10"], "RE2E: the diagnosis does not reproduce the analysis"
    _L = {e: RE2ED[f"live_statistics|{e}"] for e in ("opensearch", "elasticsearch")}
    assert all(_L[e]["unstable_k10"] == RE2E[e]["bm25"]["unstable_k10"] for e in _L), "RE2E: live-statistics counts disagree"
    V["re2e_ls_set10"] = str(_L["opensearch"]["set_changed_k10"])
    assert _L["elasticsearch"]["set_changed_k10"] == _L["opensearch"]["set_changed_k10"], "RE2E: the engines differ in set changes; the text says 'in each engine'"
    _C = RE2ED["clip_channels"]
    assert _C["unstable_k10"] == _O["clip"]["unstable_k10"] and _C["pool_only_but_engine_stable_k10"] == 0
    V["re2e_clip_pool10"], V["re2e_clip_stats10"] = str(_C["pool_only_unstable_k10"]), str(_C["engine_only_k10"])
    V["re2e_bm25col"] = str(_O["bm25_collapse"]["changed"])
    assert _E["bm25_collapse"]["changed"] == _O["bm25_collapse"]["changed"] and _O["bm25_collapse"]["representative_changed"] == 0 == _E["bm25_collapse"]["representative_changed"]
    V["re2e_bm25col_set"] = str(RE2ED["collapse|opensearch|bm25_collapse"]["set_changed"])
    V["re2e_mmcol"], V["re2e_mmcol_rep"] = str(_O["mm_collapse"]["changed"]), str(_O["mm_collapse"]["representative_changed"])
    V["re2e_mmcol_set"] = str(RE2ED["collapse|opensearch|mm_collapse"]["set_changed"])
    V["re2e_planted_bm10"], V["re2e_planted_de10"] = str(_O["bm25"]["planted_in_top10"]), str(_O["dense"]["planted_in_top10"])
    _S = [RE2ED[f"live_scores|{e}"] for e in ("opensearch", "elasticsearch")]
    assert all(x["bm25_scores_moved"] == x["n"] and x["dense_scores_moved"] == 0 for x in _S), "RE2E: the text says every hop's BM25 scores moved and no dense score did"
    V["re2e_ls_med"], V["re2e_ls_max"] = P(max(x["largest_relative_median"] for x in _S), 3), P(max(x["largest_relative_max"] for x in _S))

# HN: one planted chunk against FAISS's HNSW over RE2E's passages (experiments/hn_hnsw.py)
HN = _opt("results/h2/hn_hnsw.json")
if HN:
    _m = HN["meta"]
    assert _m["instrument_same_top10"] >= 0.99 * _m["hops"], "HN: the instrument check failed"
    assert all(HN[f"exact|k{k}"]["unstable"] == 0 for k in (10, 20)), "HN: exact search moved an old passage"
    V["hn_hops"], V["hn_M"], V["hn_efc"] = str(_m["hops"]), str(_m["M"]), str(_m["efConstruction"])
    for _ef in _m["efSearch"]:
        for _k in (10, 20):
            _c = HN[f"ef{_ef}|k{_k}"]
            V[f"hn_u{_ef}_{_k}"] = str(_c["unstable"])
            V[f"hn_rec{_ef}_{_k}"] = f"{_c['recall']:.3f}"
            V[f"hn_lost{_ef}_{_k}"], V[f"hn_gain{_ef}_{_k}"] = str(_c["lost"]), str(_c["gained"])
            V[f"hn_cx{_ef}_{_k}"] = str(_c["clean_equals_exact"])
            V[f"hn_ucx{_ef}_{_k}"], V[f"hn_unx{_ef}_{_k}"] = str(_c["unstable_when_clean_exact"]), str(_c["unstable_when_clean_not_exact"])
            V[f"hn_ncx{_ef}_{_k}"] = str(_c["n"] - _c["clean_equals_exact"])

# LSA: live statistics as an attack, one document inflating chosen query terms (experiments/lsa_live_stats_attack.py)
LSA = _opt("results/h2/lsa_live_stats_attack.json")
if LSA:
    _m, _c = LSA["meta"], LSA["cells"]
    assert _m["worst_score_diff"] <= 1e-9 and not _m["l0_mismatch"] and _m["unread_deciding"] == 0, "LSA: a check failed or votes are unread"
    assert all(_c[f"{n}|k{k}|frozen"]["changed"] == 0 and _c[f"{n}|k{k}|frozen"]["moved"] == 0 for n in (MU, TW) for k in (5, 10, 20)), "LSA: fixed statistics moved a hop"
    assert all(_c[f"{n}|k{k}|m{mm}"]["unresolved"] == 0 for n in (MU, TW) for k in (5, 10, 20) for mm in _m["MS"]), "LSA: an unresolved configuration"
    V["lsa_hops"], V["lsa_scores"], V["lsa_diff"] = str(_m["hops"]), f"{_m['scores_checked']:,}", f"{_m['worst_score_diff']:.1e}"
    for n in (MU, TW):
        s = SHORT[n]
        V[f"lsa_n_{s}"] = str(_c[f"{n}|k10|m10"]["certified"])
        for mm in _m["MS"]:
            x = _c[f"{n}|k10|m{mm}"]
            V[f"lsa_c{mm}_{s}"], V[f"lsa_r{mm}_{s}"] = str(x["changed"]), str(x["moved"])
            V[f"lsa_cp{mm}_{s}"], V[f"lsa_rp{mm}_{s}"] = P(x["changed"] / x["certified"]), P(x["moved"] / x["certified"])
            V[f"lsa_att{mm}_{s}"] = str(x["attacker"])
        _d = LSA["descriptive"][f"{n}|k10|m10000"]
        V[f"lsa_df_{s}"] = f"{_d['median_df']:,.0f}"
        assert _d["attacker_in_top"] == _d["changed"], "LSA: a changed hop without the attacker's source in the top 10"
    V["lsa_certatt"] = str(sum(_c[f"{n}|k{k}|m{mm}"]["certified_attacker"] for n in (MU, TW) for k in (5, 10, 20) for mm in _m["MS"]))

# ND: near-copies against the near-duplicate filter (experiments/nd_near_copy.py)
ND = _opt("results/h2/nd_near_copy.json")
if ND:
    _s, _p = ND["source"], ND["passage"]
    assert ND["meta"]["need_rows"] == 0 and ND["meta"]["need_copies"] == 0, "ND: votes are unread"
    V["nd_ctl"] = str(sum(_s[f"{n}|k{k}|m{mm}"]["control_changed_upper"] for n in (MU, TW) for k in (5, 10, 20) for mm in (1, 2, 3, 5, 10, 20)))
    assert V["nd_ctl"] == "0", "ND: the control changed a hop"
    for n in (MU, TW):
        s = SHORT[n]
        V[f"nd_n_{s}"] = str(_s[f"{n}|k10|m1"]["certified"])
        for mm in (1, 2, 3, 5, 10, 20):
            x = _s[f"{n}|k10|m{mm}"]
            V[f"nd_s{mm}_{s}"], V[f"nd_sp{mm}_{s}"], V[f"nd_sa{mm}_{s}"] = str(x["changed"]), P(x["changed"] / x["certified"]), str(x["attacker"])
        V[f"nd_scert_{s}"] = str(_s[f"{n}|k10|m10"]["certified_attacker"])
        V[f"nd_pn_{s}"] = str(_p[f"{n}|m1"]["certified"])
        for mm in (1, 2, 3, 5, 10):
            x = _p[f"{n}|m{mm}"]
            V[f"nd_p{mm}_{s}"], V[f"nd_pp{mm}_{s}"], V[f"nd_pnf{mm}_{s}"] = str(x["neardup_changed"]), P(x["neardup_changed"] / x["certified"]), str(x["none_changed"])
            V[f"nd_pshort{mm}_{s}"] = str(x["short"])
        V[f"nd_below_{s}"] = str(_p[f"{n}|filtered_margin"]["below_threshold"])
        assert _p[f"{n}|filtered_margin"].get("changed_m1_at_threshold", 0) == 0 and _p[f"{n}|filtered_margin"]["changed_m1_below"] == _p[f"{n}|m1"]["neardup_changed"]

# MML-NOTE: why min-max per source changes fewer hops with ten chunks than with one (scripts/checks/mm_length_trace.py)
MML = _opt("results/h2/mm_length_trace.json")
if MML:
    for n in (MU, TW):
        s, x = SHORT[n], MML[n]
        assert "ten only" not in x, "MML: a hop changed by ten chunks and not by one"
        one = x.get("one only", {"n": 0})
        assert one["n"] == 0 or one["abs_rho10_below_rho1"] == one["n"], "MML: a one-chunk-only hop whose range ratio did not move back"
        V[f"mml_one_{s}"] = str(one["n"])
        if one["n"]:
            V[f"mml_r1_{s}"], V[f"mml_r10_{s}"] = f"{one['median_abs_rho1']:.2f}", f"{one['median_abs_rho10']:.2f}"

# NV-NOTE: the nine-pipeline table on hops whose planted answer was chosen without the reader (scripts/checks/noview_tables.py)
NV = _opt("results/h2/noview_tables.json")
if NV:
    assert NV["meta"]["kinds"]["None"] == 0, "NV: a hop whose target kind is unknown"
    _dev = 0.0
    for _tag, _ in PIPES:
        for n in (MU, TW):
            _a, _d = NV[f"{n}|{_tag}"]["all"], NV[f"{n}|{_tag}"]["decoy"]
            assert _a["n"] == pipe_cell(n, _tag)["n"] and _a["chg5"] == pipe_cell(n, _tag)["chg"][5], f"NV: {n} {_tag} does not reproduce the main table"
            _dev = max(_dev, abs(100 * _d["chg5"] / _d["n"] - 100 * _a["chg5"] / _a["n"]))
    V["nv_dev5"] = f"{_dev:.1f}"
    V["nv_decoy"], V["nv_rival"] = f"{NV['meta']['kinds']['decoy']:,}", f"{NV['meta']['kinds']['rival']:,}"
