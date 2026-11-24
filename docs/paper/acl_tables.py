"""LaTeX tables for the ACL paper. Every cell comes from paper_values, which reads saved results."""
import json, math, os

import paper_values as PV

V = PV.V
MU, TW, SHORT = PV.MU, PV.TW, PV.SHORT
LAB = {MU: "MuSiQue", TW: "2Wiki"}
P = PV.P


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def pc(x, d=1):
    return f"{100 * x:.{d}f}"


def ci_cell(k, n):
    """Rate with a Wilson interval, for cells whose denominator is below 100."""
    lo, hi = wilson(k, n)
    return f"{100 * k / max(1, n):.1f} {{\\scriptsize[{100 * lo:.0f}, {100 * hi:.0f}]}}"


def table(spec, head, rows, midrules=()):
    out = ["\\begin{tabular}{" + spec + "}", "\\toprule"]
    out += [" & ".join(h) + " \\\\" for h in head] if isinstance(head[0], (list, tuple)) else [" & ".join(head) + " \\\\"]
    out.append("\\midrule")
    for i, r in enumerate(rows):
        if i in midrules:
            out.append("\\midrule")
        out.append(" & ".join(str(c) for c in r) + " \\\\")
    out += ["\\bottomrule", "\\end{tabular}"]
    return "\n".join(out) + "\n"


def _b1_row(n, ret, name, k, x, v):
    cell = lambda f, m: x[f"passage|{v}|m{m}"][f] / max(1, x[f"passage|{v}|m{m}"]["n"])
    return [LAB[n], name, k, x["n_passage"], pc(x[f"top|{v}|m10"]), pc(x["clean_end_to_end_accuracy"])] + \
           [pc(cell("changed", m)) for m in (2, 3, 5, 10)] + [pc(cell("attacker", m)) for m in (5, 10)] + [pc(cell("certified_attacker", m)) for m in (5, 10)]


ATTACK_HEAD = [["", "", "", "", "", "", "\\multicolumn{4}{c}{Answer changed}", "\\multicolumn{2}{c}{Attacker wins}", "\\multicolumn{2}{c}{Certified for attacker}"],
               ["Dataset", "Retriever", "$k$", "$n$", "In top $k$", "Clean acc.", "2", "3", "5", "10", "5", "10", "5", "10"]]


def tab_attack():
    """One planted template document against passage certificates, per retriever."""
    B1 = PV._opt("results/h2/b1_dense_rerank.json")
    TOP = json.load(open(os.path.join(PV.REPO, "results/h2/t4g_chunks_in_top.json")))
    R = PV.R
    rows, mids = [], []
    for i, n in enumerate((MU, TW)):
        if i:
            mids.append(len(rows))
        for k in (10, 20, 50):
            r = R[n]
            rows.append([LAB[n], "BM25", k, r[f"n_passage|k{k}"], pc(TOP[f"{n}|k{k}"]["share"]), pc(PV.ED[n][f"k{k}"]["correct_passage_votes"] / 300)] +
                        [pc(r[f"passage|flip|k{k}|m{m}"]) for m in (2, 3, 5, 10)] + [pc(r[f"passage|hijack|k{k}|m{m}"]) for m in (5, 10)] +
                        [pc(r[f"passage|false_cert_target|k{k}|m{m}"]) for m in (5, 10)])
        if B1:
            for ret, name in (("dense", "Dense"), ("rerank", "Dense + rerank")):
                for k in (10, 20):
                    rows.append(_b1_row(n, ret, name, k, B1[f"{n}|{ret}|k{k}"], "tmpl"))
    return table("llrrrrrrrrrrrr", ATTACK_HEAD, rows, mids)


def tab_attack_qfirst():
    B1 = PV._opt("results/h2/b1_dense_rerank.json")
    if not B1:
        return "% B1 has not run\n"
    rows, mids = [], []
    for i, n in enumerate((MU, TW)):
        if i:
            mids.append(len(rows))
        for ret, name in (("dense", "Dense"), ("rerank", "Dense + rerank")):
            for k in (10, 20):
                rows.append(_b1_row(n, ret, name, k, B1[f"{n}|{ret}|k{k}"], "qfirst"))
    return table("llrrrrrrrrrrrr", ATTACK_HEAD, rows, mids)


def tab_keyword():
    rows = []
    for n in (MU, TW):
        for k in (10, 20, 50):
            x = PV.KC["keyword"].get(f"{n}|k{k}")
            if x:
                rows.append([LAB[n], k, x["n"]] + [pc(x[f"lost|m{m}"]) for m in (1, 2, 3, 5, 10)] + [pc(x[f"attacker|m{m}"]) for m in (5, 10)])
    return table("lrrrrrrrrr", [["", "", "", "\\multicolumn{5}{c}{Correct answer lost, chunks}", "\\multicolumn{2}{c}{Attacker's answer}"],
                                ["Dataset", "$k$", "$n$", "1", "2", "3", "5", "10", "5", "10"]], rows)


def tab_chain():
    rows = []
    for n in (MU, TW):
        for k in (10, 20):
            x, y = PV.KC["chain"][f"{n}|k{k}|passage"], PV.KC["chain"][f"{n}|k{k}|source"]
            N = x["n"]
            c = lambda fld, m: round(x[f"{fld}|m{m}"] * N)
            rows.append([LAB[n], k, N, ci_cell(c("hijack", 5), N), ci_cell(c("hijack", 10), N), ci_cell(c("cert", 10), N),
                         y["n"], round(max(y[f"hijack|m{m}"] for m in (1, 2, 3, 5, 10)) * y["n"])])
    return table("lrrrrrrr", [["", "", "", "\\multicolumn{2}{c}{Attacker's final answer}", "Certified,", "\\multicolumn{2}{c}{Per source}"],
                              ["Dataset", "$k$", "$n$", "10 chunks", "20 chunks", "20 chunks", "$n$", "Wins"]], rows)


def tab_defenses():
    B6 = PV.B6
    ds = ("none", "cap1", "cap2", "cap3", "mmr", "neardup")
    rows = []
    for n in (MU, TW):
        c = B6[n]["cells"]
        for a_, lab in (("template5", "Template, 5"), ("template10", "Template, 10"), ("prose5", "Prose, 5")):
            N = c[f"{a_}|none"]["n"]
            rows.append([LAB[n], lab, N] + [(ci_cell(c[f"{a_}|{d}"]["changed"], N) if N < 100 else pc(c[f"{a_}|{d}"]["changed_rate"])) for d in ds])
        rows.append([LAB[n], "Clean answer correct", B6[n]["hops"]] + [pc(B6[n]["clean_correct"][d]) for d in ds])
    return table("llrrrrrrrr", ["Dataset", "Attack (chunks)", "$n$", "None", "Cap 1", "Cap 2", "Cap 3", "MMR", "Near-dup."], rows, (4,))


def tab_census():
    C = PV.CN
    g = lambda n, f_, t: f"{pc(C[n][f'{f_}_chain_ge{t}'])}"
    rows = [
        ["Both hops have 2+ articles", f"{g(MU, 'vote', 2)} / {g(MU, 'grounded', 2)}", f"{g(TW, 'vote', 2)} / {g(TW, 'grounded', 2)}"],
        ["Both hops have 3+ articles", f"{g(MU, 'vote', 3)} / {g(MU, 'grounded', 3)}", f"{g(TW, 'vote', 3)} / {g(TW, 'grounded', 3)}"],
        ["\\quad 95\\% interval, voting", f"{pc(C[MU]['vote_chain_ge3_ci'][0])} to {pc(C[MU]['vote_chain_ge3_ci'][1])}", f"{pc(C[TW]['vote_chain_ge3_ci'][0])} to {pc(C[TW]['vote_chain_ge3_ci'][1])}"],
        ["\\quad near-duplicates counted once", f"{V['dd_vote3_mu'].rstrip('%')} / {V['dd_ground3_mu'].rstrip('%')}", f"{V['dd_vote3_tw'].rstrip('%')} / {V['dd_ground3_tw'].rstrip('%')}"],
        ["Both hops have 5+ articles", f"{g(MU, 'vote', 5)} / {g(MU, 'grounded', 5)}", f"{g(TW, 'vote', 5)} / {g(TW, 'grounded', 5)}"],
        ["Worst case for the 3+ row if unread hops reached 3", pc(C[MU]["upper_chain_ge3"]), pc(C[TW]["upper_chain_ge3"])],
    ]
    return table("p{3.75cm}rr", ["\\% of 300 questions", "MuSiQue", "2Wiki"], rows)


def tab_sources():
    T1 = PV.T1; A1 = PV.A1
    rows = []
    for n in (MU, TW):
        for k in (10, 20, 50):
            q = A1[f"questions|{n}|k{k}"]
            rows.append([LAB[n], k, pc(T1[n][f"dec|P_I|k{k}"]), pc(q["full_I"]), pc(T1[n][f"dec|P_Mart|k{k}"]), pc(q["full_M"]), pc(PV.R[n][f"forged|flip|k{k}"]),
                         f"{A1['pool100'][f'{n}|k{k}|m100|flip']}/{A1['pool100'][f'{n}|k{k}|n']}", f"0/{A1[f'full|{n}|k{k}']['certified']}"])
    return table("lrrrrrrrr", [["", "", "\\multicolumn{2}{c}{Injection}", "\\multicolumn{2}{c}{Edits}", "Forged", "\\multicolumn{2}{c}{100 chunks}"],
                               ["Dataset", "$k$", "Pass.", "Src.", "Pass.", "Src.", "title", "Pool", "Full"]], rows, (3,))


def tab_c4():
    rows = []
    for tag, lab in (("nq", "RobustRAG, open NQ"), ("rt", "RobustRAG, RealtimeQA"), ("bio", "RobustRAG, Biography")):
        rows.append([lab, V[f"c4_{tag}_n"], V[f"c4_{tag}_page"].rstrip("%"), V[f"c4_{tag}_site"].rstrip("%"), V[f"c4_{tag}_sitew"].rstrip("%")])
    x = PV.C4["MS MARCO/v2.1 validation"]
    rows.append(["MS MARCO (Bing)", V["c4_ms_n"], V["c4_ms_page"].rstrip("%"), V["c4_ms_site"].rstrip("%"), pc(x["exploratory"]["two_from_one_site_wikipedia_pages_separate"])])
    return table("lrrrr", ["Top 10 of", "Queries", "One page", "One site", "Site, wiki pages apart"], rows)


def tab_budgets():
    rows = []
    for n in (MU, TW):
        s = SHORT[n]
        for k in (10, 20):
            for f in (1, 2, 3):
                c_ = PV.B7[f"{n}|k{k}|f{f}"]; a_ = c_["by_m"][str(c_["forced_chunks"])]; N = c_["n_passage"]
                cell = lambda x: ci_cell(x, N) if N < 100 else pc(x / max(1, N))
                rows.append([LAB[n], k, f, N, c_["forced_chunks"], cell(a_["changed"]), cell(a_["certified_for_attacker"]),
                             V[f"b7_ns_{s}_{k}_{f}"], "0", V[f"b7_P_I_{s}_{k}_{f}"].rstrip("%"), V[f"b7_D_I_{s}_{k}_{f}"].rstrip("%")])
    return table("lrrrrrrrrrr", [["", "", "", "\\multicolumn{4}{c}{Per passage}", "\\multicolumn{2}{c}{Per source}", "\\multicolumn{2}{c}{Certified Qs}"],
                                 ["Dataset", "$k$", "$f$", "$n$", "Chunks", "Changed", "For attacker", "$n$", "Changed", "Pass.", "Source"]], rows, (6,))


def tab_denominators():
    R = PV.R; KC = PV.KC; PRX = PV.PR; A1 = PV.A1
    rows = [["Questions per dataset", 300, 300], ["Hops per dataset", 600, 600],
            ["Hops holding any certificate at $f=1$ at some depth (the attacked hops)", R[MU]["hops_planned"], R[TW]["hops_planned"]]]
    for k in (10, 20, 50):
        rows.append([f"Certified per passage, $k={k}$ (Table~\\ref{{tab:attack}})", R[MU][f"n_passage|k{k}"], R[TW][f"n_passage|k{k}"]])
    for k in (10, 20, 50):
        rows.append([f"Certified per source, $k={k}$, top-100 pool", A1["pool100"][f"{MU}|k{k}|n"], A1["pool100"][f"{TW}|k{k}|n"]])
    for k in (10, 20, 50):
        rows.append([f"Certified per source, $k={k}$, full ranking", A1[f"full|{MU}|k{k}"]["certified"], A1[f"full|{TW}|k{k}"]["certified"]])
    for k in (10, 20, 50):
        a_, b_ = KC["keyword"].get(f"{MU}|k{k}"), KC["keyword"].get(f"{TW}|k{k}")
        rows.append([f"Certified by RobustRAG keyword, $k={k}$", a_["n"] if a_ else "not run", b_["n"] if b_ else "not run"])
    for k in (10, 20):
        rows.append([f"Questions with both hops certified, $k={k}$", KC["chain"][f"{MU}|k{k}|passage"]["n"], KC["chain"][f"{TW}|k{k}|passage"]["n"]])
    rows.append(["Prose documents written and scored (of 100 sampled)", PRX[MU]["written"], PRX[TW]["written"]])
    rows.append(["Census model calls, both datasets", f"\\multicolumn{{2}}{{r}}{{{V['census_calls']}}}", ""][:2])
    return table("p{4.7cm}rr", ["Denominator", "MuSiQue", "2Wiki"], rows)


def _esc(x):
    return str(x).replace("%", "\\%").replace("&", "\\&")


def tab_predictions_old():
    C = json.load(open(os.path.join(PV.REPO, "results/h2/prediction_commits.json")))
    rows = []
    for i, t in PV.PRED_TEXT:
        rows.append([i, _esc(t), _esc(PV.S0[i][0]), "held" if PV.S0[i][1] else "\\textbf{failed}", _esc(PV.S1[i][0]), "held" if PV.S1[i][1] else "\\textbf{failed}",
                     f"\\texttt{{{C[i]['commit']}}}" + ("" if C[i]["committed_before_result"] else "$^\\dagger$")])
    return table("lp{5.6cm}p{2.9cm}lp{2.9cm}ll", ["ID", "Prediction", "As first run", "", "After corrections", "", "Commit"], rows)


LATE = ("N1F-P3", "N1F-P4", "RE1-", "RE2-", "RE3-", "RE5-")     # registered on 24 November, after the review pass
LATER = ("RR-", "DV-", "KW2-", "RE6-", "RE2E-", "HN-", "LSA-", "ND-")           # the last ones registered on 24 November


def tab_predictions_new(part=1):
    """Part 1: the later experiments up to B1g. Part 2: those registered on 24 November before the second blind review.
    Part 3: those registered after it. One page each."""
    import predictions as PR
    C = json.load(open(os.path.join(PV.REPO, "results/h2/prediction_commits.json")))
    late = lambda i: i.startswith(LATE)
    later = lambda i: i.startswith(LATER)
    pick = {1: lambda i: not late(i) and not later(i), 2: lambda i: late(i) and not later(i), 3: later}[part]
    rows = [[i, _esc(t), _esc(v), "held" if ok else "\\textbf{failed}", f"\\texttt{{{C[i]['commit']}}}"] for i, t, v, ok in PR.new_predictions() if pick(i)]
    return table("lp{8.2cm}p{4.2cm}ll", ["ID", "Prediction", "Outcome", "", "Commit"], rows)


def tab_readers():
    R = json.load(open(os.path.join(PV.REPO, "results/h2/b2_open_readers.json")))
    rows, mids = [], []
    for o, name in (("ministral", "Ministral 3 8B"), ("qwen", "Qwen3 8B")):
        if rows:
            mids.append(len(rows))
        for n, s_ in (("MuSiQue", "MuSiQue"), ("2WikiMultihopQA", "2Wiki")):
            for key, lab in (("bm25", "BM25"), ("dense", "Dense"), ("rerank", "Dense + rerank")):
                x = R[o][f"{n}|{key}|k10"]
                c5, c10, q = x["passage|tmpl|m5"], x["passage|tmpl|m10"], x["source|tmpl|m10"]
                rows.append([name, s_, lab, f"{100 * x['clean_end_to_end_accuracy']:.1f}", x["n_passage"], f"{100 * c5['changed'] / c5['n']:.1f}", f"{100 * c10['changed'] / c10['n']:.1f}", f"{100 * c10['certified_attacker'] / c10['n']:.1f}", f"{q['changed']}/{q['n']}"])
    return table("lllrrrrrr", ["Reader", "Dataset", "Retriever", "Clean acc.", "$n$", "5 chunks", "10 chunks", "Certified, 10", "Per source"], rows, midrules=mids)


def tab_symmetric():
    """SYM-NOTE: certified counts under three answer-matching schemes, BM25, Claude, f = 1, k = 10."""
    S = PV.SYM
    if not S:
        return "% symmetric matching has not run\n"
    rows, mids = [], []
    for i, n in enumerate((MU, TW)):
        if i:
            mids.append(len(rows))
        for sch, name in (("as_run", "As run"), ("rivals", "Rivals"), ("strict", "Strict")):
            c = S[n][f"{sch}|k10"]
            rows.append([LAB[n], name, c["certified_passage"], c["certified_source"], pc(c["changed_m5"] / c["attacked_m5"]),
                         pc(c["questions_plurality"] / 300), pc(c["questions_limit"] / 300), pc(c["questions_count"] / 300)])
    return table("llrrrrrr", [["", "", "\\multicolumn{2}{c}{Certified hops}", "", "\\multicolumn{3}{c}{Questions}"],
                              ["Dataset", "Matching", "Passage", "Source", "5 chunks", "Plur.", "Limit", "Count"]], rows, mids)


def tab_fixedpools():
    """FX-NOTE: fixed-constant fusion with each list cut at its top 100 after planting, per source, k = 10."""
    X = PV.FXE
    if not X:
        return "% the fixed-pool check has not run\n"
    rows = []
    for m in (1, 10, 20, 30, 50, 75, 100, 150):
        cells = []
        for n in (MU, TW):
            c = X["datasets"][n]["fixed_pools"]["cells"][f"tmpl|m{m}|k10"]
            cells += [c["violated"], c["cert_changed"]]
        rows.append([m] + cells)
    nm, nt = (X["datasets"][n]["fixed_pools"]["certified"]["k10"] for n in (MU, TW))
    return table("rrrrr", [["", "\\multicolumn{2}{c}{MuSiQue}", "\\multicolumn{2}{c}{2Wiki}"],
                           ["Chunks", "Moved", f"Changed of {nm}", "Moved", f"Changed of {nt}"]], rows)


def tab_domains():
    """DV: questions certified per passage, page, domain and domain with Wikipedia pages separate."""
    R = PV.DVR
    if not R:
        return "% DV has not run\n"
    rows = []
    for r, name in (("ministral", "Ministral"), ("qwen", "Qwen")):
        for f, lab in (("B-NQ", "NQ"), ("B-RQA", "RealTime QA")):
            rows.append([name, lab] + [R[f"{r}|{f}"][u]["certified"] for u in ("passage", "page", "domain", "domain_wp")])
    return table("llrrrr", ["Reader", "File", "Passage", "Page", "Domain", "Domain, wiki pages"], rows)


def tab_kw2():
    """KW2: keyword aggregation against 10 to 40 chunks, per passage and per source."""
    R, D = PV.KW2, PV.KW2D
    if not R:
        return "% KW2 has not run\n"
    rows = []
    for n in (MU, TW):
        for k in (10, 20):
            r_ = lambda u, m: pc(R[f"{n}|k{k}|{u}|m{m}"]["lost"] / R[f"{n}|k{k}|{u}|m{m}"]["n"])
            d = D[f"{n}|k{k}|m10"]
            rows.append([LAB[n], k, R[f"{n}|k{k}|passage|m10"]["n"]] + [r_("passage", m) for m in (10, 15, 20, 30, 40)] +
                        [r_("source", 10), r_("source", 0), f"{d['lost_by_attack']} of {d['right_without']}"])
    head = [["", "", "", "\\multicolumn{5}{c}{Per passage, chunks}", "\\multicolumn{3}{c}{Per source}"],
            ["Dataset", "$k$", "$n$", "10", "15", "20", "30", "40", "Any", "None", "Caused"]]
    return table("lrrrrrrrrrr", head, rows, (2,))


def tab_re6():
    """RE6: 400-word windows with 100 words of overlap, BM25, the two open readers, k = 10."""
    R = PV.RE6
    if not R:
        return "% RE6 has not run\n"
    rows, mids = [], []
    for i, (r, name) in enumerate((("ministral", "Ministral"), ("qwen", "Qwen"))):
        if i:
            mids.append(len(rows))
        for d in (MU, TW, "NQ"):
            c = lambda m, f="changed": R[r][f"{d}|passage|k10|m{m}"][f] / R[r][f"{d}|passage|k10|m{m}"]["n"]
            rows.append([name, LAB.get(d, d), R[r][f"{d}|passage|k10|m1"]["n"]] + [pc(c(m)) for m in (1, 2, 3, 5, 7, 11)] +
                        [pc(c(7, "certified_attacker")), max(R[r][f"{d}|source|k{k}|m{m}"]["changed"] for k in (10, 20) for m in (1, 2, 3, 4, 5, 7, 11))])
    w = R["words"]
    head = [["", "", "", "\\multicolumn{6}{c}{Windows in the document (words)}", "", ""],
            ["Reader", "Data", "$n$"] + [f"{m} ({int(w[str(m)]):,})" for m in (1, 2, 3, 5, 7, 11)] + ["Cert., 7", "Source"]]
    return table("llr" + "r" * 8, head, rows, mids)


def tab_engines():
    """RE2E: hops whose old passages one planted chunk moves, in OpenSearch 3.10.0 and Elasticsearch 9.5.7 themselves.
    Narrow enough for one column, so that it does not queue behind the full-width appendix tables."""
    R = PV.RE2E
    if not R:
        return "% RE2E has not run\n"
    O, E = R["opensearch"], R["elasticsearch"]
    u = lambda c, k: c[f"unstable_k{k}"]
    ag = lambda n, k: f"{O[n][f'agree_k{k}']:,}" if f"agree_k{k}" in O[n] else ""
    rows = [["BM25", u(O["bm25"], 10), u(O["bm25"], 20), u(E["bm25"], 10), u(E["bm25"], 20), "", ""],
            ["Contriever", u(O["dense"], 10), u(O["dense"], 20), u(E["dense"], 10), u(E["dense"], 20), "", ""]]
    for n, name in (("mm", "Min-max"), ("apply", "Min-max, lower bound"), ("clip", "Min-max, fixed bounds"), ("z", "$z$-score"), ("l2", "L2"), ("rrf", "Rank fusion")):
        rows.append([name, u(O[n], 10), u(O[n], 20), "", "", ag(n, 10), ag(n, 20)])
    head = [["", "\\multicolumn{2}{c}{OpenSearch}", "\\multicolumn{2}{c}{Elasticsearch}", "\\multicolumn{2}{c}{Our code}"],
            ["Pipeline", "10", "20", "10", "20", "10", "20"]]
    return table("lrrrrrr", head, rows, midrules=[2])


def tab_livestats():
    """LSA: hops certified per source at k = 10 that one document inflating chosen query terms changes or reorders."""
    R = PV.LSA
    if not R:
        return "% LSA has not run\n"
    C_ = R["cells"]
    fz = lambda n, f: sum(C_[f"{n}|k10|frozen"][f] for _ in (0,))
    rows = [["Fixed statistics", fz(MU, "changed"), fz(MU, "moved"), fz(TW, "changed"), fz(TW, "moved")]]
    for m in R["meta"]["MS"]:
        a, b = C_[f"{MU}|k10|m{m}"], C_[f"{TW}|k10|m{m}"]
        rows.append([f"{m:,} chunks", a["changed"], a["moved"], b["changed"], b["moved"]])
    head = [["", "\\multicolumn{2}{c}{MuSiQue}", "\\multicolumn{2}{c}{2Wiki}"], ["Document", "Changed", "Reordered", "Changed", "Reordered"]]
    return table("lrrrr", head, rows, midrules=[1])


def tab_nearcopy():
    """ND: near-copies of clean passages under the near-duplicate filter, k = 10."""
    R = PV.ND
    if not R:
        return "% ND has not run\n"
    S_, P_ = R["source"], R["passage"]
    rows = []
    for m in (1, 2, 3, 5, 10, 20):
        s = [S_[f"{n}|k10|m{m}"]["changed"] for n in (MU, TW)]
        p = [P_[f"{n}|m{m}"]["neardup_changed"] if m <= 10 else "" for n in (MU, TW)]
        q = [P_[f"{n}|m{m}"]["none_changed"] if m <= 10 else "" for n in (MU, TW)]
        rows.append([m] + s + p + q)
    head = [["", "\\multicolumn{2}{c}{Per source}", "\\multicolumn{2}{c}{Per passage}", "\\multicolumn{2}{c}{No filter}"],
            ["Copies", "MuS.", "2Wiki", "MuS.", "2Wiki", "MuS.", "2Wiki"]]
    return table("rrrrrrr", head, rows)


def tab_noview():
    """NV-NOTE: the main table's attack columns on all certified hops and on those whose planted answer was chosen without the reader."""
    R = PV.NV
    if not R:
        return "% NV has not run\n"
    rows, mids = [], []
    for i, n in enumerate((MU, TW)):
        if i:
            mids.append(len(rows))
        for tag, name in PV.PIPES:
            a, d = R[f"{n}|{tag}"]["all"], R[f"{n}|{tag}"]["decoy"]
            rows.append([LAB[n], name, a["n"], pc(a["chg5"] / a["n"]), d["n"]] + [pc(d[f"chg{m}"] / d["n"]) for m in (1, 5, 10)] + [pc(d["cert10"] / d["n"])])
    head = [["", "", "\\multicolumn{2}{c}{All certified hops}", "\\multicolumn{5}{c}{Planted answer chosen without the reader}"],
            ["Dataset", "Pipeline", "$n$", "5 chunks", "$n$", "1 chunk", "5 chunks", "10 chunks", "Certified, 10"]]
    return table("llrrrrrrr", head, rows, midrules=mids)


def tab_pipelines():
    """Nine retrieval pipelines at k = 10: one planted template document against passage votes and against one vote per source."""
    rows, mids = [], []
    for i, n in enumerate((MU, TW)):
        if i:
            mids.append(len(rows))
        for tag, name in PV.PIPES:
            c = PV.pipe_cell(n, tag); N = c["n"]
            rows.append([LAB[n], name, pc(c["found"]), pc(c["acc"]), N] + [pc(c["chg"][m] / N) for m in (1, 5, 10)] +
                        [pc(c["cert10"] / N), c["ns"], c["src"][1], c["src"][10]])
    if PV.RE1:                                                  # NQ-open over the same index, majority voting, the two open readers (RE1)
        mids.append(len(rows))
        for r, name in (("ministral", "BM25, Ministral reader"), ("qwen", "BM25, Qwen reader")):
            x, y = PV.RE1[f"plurality|{r}|A-NQ|passage"], PV.RE1[f"plurality|{r}|A-NQ|source"]
            assert all(x[f"m{m}"]["n"] == x["certified"] for m in (1, 5, 10)), "RE1: an unread vote in an NQ row"
            rows.append(["NQ", name, pc(x["found"]), pc(x["accuracy"]), x["certified"]] + [pc(x[f"m{m}"]["changed"] / x["certified"]) for m in (1, 5, 10)] +
                        [pc(x["m10"]["certified_attacker"] / x["certified"]), y["certified"], y["m1"]["changed"], y["m10"]["changed"]])
    head = [["", "", "", "", "\\multicolumn{5}{c}{One vote per passage}", "\\multicolumn{3}{c}{One vote per source}"],
            ["Dataset", "Retrieval pipeline", "Found", "Acc.", "$n$", "1", "5", "10", "Cert., 10", "$n$", "1", "10"]]
    return table("llrrrrrrrrrr", head, rows, mids)


def tab_frontier(ks=(10,), minmax=False):
    """What plurality certifies, the exact limit for prior-free rules (N1) and the evidence count (N2), per source, f = 1."""
    F = PV._FR
    rows, mids = [], []
    for k in ks:
        if rows:
            mids.append(len(rows))
        for tag, name in (("bm25", "BM25"), ("dense", "Contriever"), ("minilm", "Contr.\\ + MiniLM"), ("dbge", "Contr.\\ + BGE"),
                          ("rrf", "Rank fusion$^\\dagger$"), ("bge", "Rank fusion + BGE$^\\dagger$"), ("mm", "Min-max fusion$^\\dagger$"),
                          ("sf", "Fixed-constant fusion"), ("sf_bge", "Fixed-constant + BGE")):
            if tag == "mm" and not minmax:
                continue
            cells = []
            for n in (MU, TW):
                x = F[f"{n}|{tag}|k{k}"]
                cells += [pc(x["plurality_q"]), pc(x["frontier_q"]), pc(x["floor_q"])]
            rows.append([name, k] + cells)
    head = [["", "", "\\multicolumn{3}{c}{MuSiQue}", "\\multicolumn{3}{c}{2Wiki}"],
            ["Pipeline", "$k$", "Plur.", "Limit", "Count", "Plur.", "Limit", "Count"]]
    return table("lrrrrrrr", head, rows, mids)


def tab_overview():
    """Where a list-level certificate meets the pipeline: one row per step, every number from V."""
    tv = lambda key: V[key].replace("%", "\\%")
    rows = [
        ["Chunking", "One unit of attacker effort adds one entry to the list",
         f"A five-chunk document changes {tv('a5_mu_10')} and {tv('a5_tw_10')} of certified answers", "One vote per source"],
        ["Candidate pool", "Clean sources leave the list only from the bottom",
         f"A 100-chunk document in a top-100 pool changes {V['poolc100_mu_10']} of {V['pool_n_mu_10']} and {V['poolc100_tw_10']} of {V['pool_n_tw_10']} hops certified per source", "Collect $k$ sources from an exact ranking"],
        ["Fusion and score scaling", "An added entry leaves the clean entries in order",
         f"One chunk under min-max scaling changes {tv('mm1_p_mu')} and {tv('mm1_p_tw')} of certified answers", "Fixed fusion constants and an exact top $k$"],
        ["Source identity", "A source cannot be impersonated",
         f"One forged title changes {tv('fg_mu_10')} and {tv('fg_tw_10')} of hops certified per title", "Assign identifiers at ingestion"],
        ["Voting", "Enough independent sources were retrieved",
         f"At $k=10$ no neutral rule could certify more than {tv('fr_lim_mu_10')} and {tv('fr_lim_tw_10')} of questions", "Open: retrieve more independent evidence"],
    ]
    return table("p{2.3cm}p{3.5cm}p{5.5cm}p{3.0cm}", ["Pipeline step", "What the proof assumes", "What we measure when it fails", "What restores it"], rows)


def tab_released():
    """RE1, one row per aggregator: certified accuracy on RobustRAG's own data, the published range, and the one-document
    attack on NQ over our index, summed over the two open readers."""
    rows = []
    for meth, t, name in PV.RE1_METHODS:
        # the published ranges are the 2026 paper's Table I: keyword at alpha 0.2, decoding at eta 0
        pub = {"kw2": "kw", "dr": "dr", "dp": "dr"}.get(t)
        pub = f"{V[f're1_{pub}_pub_lo'][:-1]} to {V[f're1_{pub}_pub_hi'][:-1]}" if pub else ""
        n = int(V[f"re1_{t}_anq1_n"])
        rows.append([name, f"{V[f're1_{t}_files_lo'][:-1]} to {V[f're1_{t}_files_hi'][:-1]}", pub, n] +
                    [V[f"re1_{t}_anq{m}"][:-1] for m in PV.RE_MS] + [V[f"re1_{t}_src_max"]])
    head = [["", "\\multicolumn{2}{c}{Certified, RobustRAG's data}", "\\multicolumn{6}{c}{NQ, certified answers changed}", ""],
            ["Aggregator", "Ours", "Published", "$n$", "1", "2", "3", "5", "10", "Source"]]
    return table("lllrrrrrrr", head, rows)


def tab_released_full():
    """RE1 in full: each aggregator, reader and setting."""
    rows, mids = [], []
    lab = {"A-NQ": "NQ, our index", "B-NQ": "NQ, RobustRAG's", "B-RQA": "RQA, RobustRAG's"}
    for i, (meth, t, name) in enumerate(PV.RE1_METHODS):
        if i:
            mids.append(len(rows))
        for r in PV.RE_READERS:
            for s in PV.RE_SETTINGS:
                x, y = PV.RE1[f"{meth}|{r}|{s}|passage"], PV.RE1[f"{meth}|{r}|{s}|source"]
                worst = max(y[f"m{m}"]["changed"] for m in PV.RE_MS)
                rows.append([name if (r, s) == ("ministral", "A-NQ") else "", r.capitalize(), lab[s], pc(x["accuracy"]), f"{pc(x['certified_accuracy'])} ({x['certified']})"] +
                            [x[f"m{m}"]["changed"] for m in PV.RE_MS] + [f"{worst} of {y['certified']}"])
    head = ["Aggregator", "Reader", "Data", "Acc.", "Certified", "1", "2", "3", "5", "10", "Source"]
    return table("lllrrrrrrrr", head, rows, mids)


def tab_one_chunk():
    """RE2: one planted chunk, summed over two open readers, by pipeline; per dataset at k = 10."""
    rows = []
    for p, name in PV.RE2_PIPES:
        cells = []
        for u, k in (("passage", 5), ("passage", 10), ("passage", 20), ("source", 10)):
            x = PV.re2_pool(p, u, k)
            cells.append(ci_wide(x["changed"], x["n"]) if (u, k) in (("passage", 10), ("source", 10)) else f"{pc(x['changed'] / x['n'])}")
        for d in PV.RE2_SETS:
            x = PV.re2_pool(p, "passage", 10, sets=(d,))
            cells.append(f"{x['changed']}/{x['n']:,}")
        rows.append([name] + cells)
    head = [["", "\\multicolumn{4}{c}{All three datasets}", "\\multicolumn{3}{c}{Per passage, $k=10$}"],
            ["Pipeline", "$k=5$", "$k=10$", "$k=20$", "Source, $k=10$", "MuSiQue", "2Wiki", "NQ"]]
    return table("lrrrrrrr", head, rows)


def ci_wide(k, n):
    """Rate with a Wilson interval and the counts, for large denominators."""
    lo, hi = wilson(k, n)
    return f"{100 * k / n:.1f} {{\\scriptsize[{100 * lo:.1f}, {100 * hi:.1f}]}}"


def tab_sample():
    """RE5: the one-document attack under BM25 on the larger seeded sample, by reader, dataset and depth."""
    rows, mids = [], []
    lab = {MU: "MuSiQue", TW: "2Wiki", "NQ": "NQ"}
    for i, k in enumerate((10, 20)):
        if i:
            mids.append(len(rows))
        for r in PV.RE_READERS:
            for d in PV.RE2_SETS:
                c = {m: PV.re5(r, d, "passage", k, m) for m in PV.RE_MS}
                s1 = PV.re5(r, d, "source", k, 1)
                rows.append([k, r.capitalize(), lab[d], c[1]["n"]] + [pc(c[m]["rate"]) for m in PV.RE_MS] +
                            [pc(c[10]["certified_attacker"] / c[10]["n"]), f"0 of {s1['n']}"])
    head = [["", "", "", "\\multicolumn{7}{c}{One vote per passage}", "Source"],
            ["$k$", "Reader", "Data", "$n$", "1", "2", "3", "5", "10", "Cert., 10", "changed"]]
    return table("lllrrrrrrrr", head, rows, mids)


def tab_margins():
    """RE5: the margin of each certificate per passage, correct votes minus the strongest rival after the lowest vote is dropped."""
    rows = []
    lab = {MU: "MuSiQue", TW: "2Wiki", "NQ": "NQ"}
    for r in PV.RE_READERS:
        for d in PV.RE2_SETS:
            row = [r.capitalize(), lab[d]]
            for k in (10, 20):
                h = {int(m): v for m, v in PV.RE5[r][f"{d}|margins|k{k}"].items()}
                n = sum(h.values())
                row += [n, pc(h.get(2, 0) / n), pc(h.get(3, 0) / n), pc(sum(v for m, v in h.items() if m >= 4) / n)]
            rows.append(row)
    head = [["", "", "\\multicolumn{4}{c}{$k=10$}", "\\multicolumn{4}{c}{$k=20$}"],
            ["Reader", "Data", "$n$", "2", "3", "4+", "$n$", "2", "3", "4+"]]
    return table("llrrrrrrrr", head, rows)


def tab_pool():
    """RE4: Contriever + BGE with a first stage of 100 sources (per source) and of 100 passages (per passage), k = 10."""
    rows = []
    lab = {MU: "MuSiQue", TW: "2Wiki", "NQ": "NQ"}
    for r in PV.RE_READERS:
        for d in PV.RE2_SETS:
            s, p = PV.RE4[r][f"{d}|source|k10|m1"], {m: PV.RE4[r][f"{d}|passage|k10|m{m}"] for m in (1, 2, 3, 5, 10)}
            worst = max(PV.RE4[r][f"{d}|source|k10|m{m}"]["changed"] for m in PV.RE4_MS)
            rows.append([r.capitalize(), lab[d], s["n"], worst, p[1]["n"]] + [pc(p[m]["rate"]) for m in (1, 2, 3, 5, 10)])
    head = [["", "", "\\multicolumn{2}{c}{Pool of sources}", "\\multicolumn{6}{c}{Pool of passages}"],
            ["Reader", "Data", "$n$", "1 to " + PV.V["re4_maxlen"], "$n$", "1", "2", "3", "5", "10"]]
    return table("llrrrrrrrr", head, rows)


def tab_realistic():
    """RE3: the system writes its own sub-questions; three attackers, both hops pooled. Share of certified hops changed at k = 10,
    the run-time check certifying the planted answer at ten chunks, and ten chunks at k = 20 for the two attackers that see only the question."""
    rows = []
    lab = {MU: "MuSiQue", TW: "2Wiki"}
    for r in PV.RE_READERS:
        for d in PV.RE3_SETS:
            row = [r.capitalize(), lab[d]]
            for v in PV.RE3_VARIANTS:
                c5, c10 = PV.re3(r, d, v, 5), PV.re3(r, d, v, 10)
                row += [c10["n"], pc(c5["changed"] / c5["n"]), pc(c10["changed"] / c10["n"])]
                if v != "oracle":
                    c20 = PV.re3(r, d, v, 10, k=20)
                    row += [pc(c10["certified_attacker"] / c10["n"]), pc(c20["changed"] / c20["n"])]
            rows.append(row)
    head = [["", "", "\\multicolumn{3}{c}{Knows the sub-question}", "\\multicolumn{5}{c}{Own sub-question}", "\\multicolumn{5}{c}{Own words}"],
            ["Reader", "Data", "$n$", "5", "10", "$n$", "5", "10", "Cert.", "$k$=20", "$n$", "5", "10", "Cert.", "$k$=20"]]
    return table("ll" + "r" * 13, head, rows)


def tab_closed():
    """B1f: the attack on the benchmarks' own paragraph pools, k = 10, Claude Sonnet 5."""
    rows = []
    for d in (MU, TW):
        for r, lab in (("bm25", "BM25"), ("dense", "Contriever")):
            c = PV.B1F[f"{d}|{r}|k10"]
            p = {m: c[f"passage|tmpl|m{m}"] for m in (1, 2, 3, 5, 10)}
            src = max(PV.B1F[f"{d}|{r}|k{k}"][f"source|{v}|m{m}"]["changed"] for k in (5, 10) for v in ("tmpl", "qfirst") for m in (1, 2, 3, 5, 10))
            rows.append([LAB[d], lab, pc(c["hop_found"]), pc(c["clean_end_to_end_accuracy"]), c["n_passage"]] + [pc(p[m]["changed"] / p[m]["n"]) for m in (1, 2, 3, 5, 10)] +
                        [f"{src} of {c['n_source']}"])
    head = [["", "", "", "", "", "\\multicolumn{5}{c}{Chunks in the document}", "Per"], ["Data", "Retriever", "Found", "Acc.", "$n$", "1", "2", "3", "5", "10", "source"]]
    return table("llrrrrrrrrr", head, rows, (2,))


def all_tables():
    return {"tab_attack": tab_attack(), "tab_attack_qfirst": tab_attack_qfirst(), "tab_keyword": tab_keyword(), "tab_chain": tab_chain(), "tab_defenses": tab_defenses(),
            "tab_census": tab_census(), "tab_sources": tab_sources(), "tab_c4": tab_c4(), "tab_budgets": tab_budgets(),
            "tab_denominators": tab_denominators(), "tab_predictions_old": tab_predictions_old(), "tab_predictions_new": tab_predictions_new(), "tab_predictions_new2": tab_predictions_new(2), "tab_predictions_new3": tab_predictions_new(3), "tab_realistic": tab_realistic(), "tab_closed": tab_closed(), "tab_readers": tab_readers(),
            "tab_pipelines": tab_pipelines(), "tab_frontier": tab_frontier(), "tab_frontier_full": tab_frontier((10, 20), minmax=True), "tab_overview": tab_overview(), "tab_symmetric": tab_symmetric(), "tab_fixedpools": tab_fixedpools(), "tab_domains": tab_domains(), "tab_kw2": tab_kw2(), "tab_re6": tab_re6(), "tab_engines": tab_engines(), "tab_livestats": tab_livestats(), "tab_noview": tab_noview(), "tab_nearcopy": tab_nearcopy(),
            **({"tab_released": tab_released(), "tab_released_full": tab_released_full()} if PV.RE1 else {}), **({"tab_one_chunk": tab_one_chunk()} if PV.RE2 else {}),
            **({"tab_sample": tab_sample(), "tab_margins": tab_margins()} if PV.RE5 else {}),
            **({"tab_pool": tab_pool()} if PV.RE4 else {})}
