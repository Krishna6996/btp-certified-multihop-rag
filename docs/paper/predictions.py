"""Every logged prediction behind the paper, scored from saved results.

Earlier predictions are scored in paper_values.py as first run and after the code corrections.
Predictions from the submission work are scored here. Commit evidence comes from
scripts/prediction_commits.py.
"""
import paper_values as PV

MU, TW = PV.MU, PV.TW
P = PV.P
J = PV._opt


def _both(a, b):
    return f"{P(a)} / {P(b)}"


def new_predictions():
    out = []
    A1, N, B6, B7, C4, D3, A2c = PV.A1, PV.N2, PV.B6, PV.B7, PV.C4, PV.D3, J("results/h2/a2_t4_change.json")
    fl = lambda n, m: A1["pool100"][f"{n}|k10|m{m}|flip"] / A1["pool100"][f"{n}|k10|n"]
    out.append(("A1-P1", "Top-100 pool, 150 chunks: at least 80% of source-certified hops change, k = 10", _both(fl(MU, 150), fl(TW, 150)), all(fl(n, 150) >= .8 for n in (MU, TW))))
    out.append(("A1-P2", "Top-100 pool, 20 chunks: at most 5% change, k = 10", _both(fl(MU, 20), fl(TW, 20)), all(fl(n, 20) <= .05 for n in (MU, TW))))
    mx = max(max(A1[f"full|{n}|k{k}"]["flip"].values()) for n in (MU, TW) for k in (10, 20, 50))
    out.append(("A1-P3", "Full ranking: no certified hop changes, any k, up to 150 chunks", f"{mx} hops", mx == 0))
    out.append(("A2-P1", "At most 10% of prompts get different votes across three fresh reads", P(N["all"]["share_unstable"]), N["all"]["share_unstable"] <= .10))
    out.append(("A2-P2", "At most 5% of fresh reads differ from the saved vote", P(N["all"]["share_reads_differ"]), N["all"]["share_reads_differ"] <= .05))
    out.append(("A2-P3", "Keeping the first saved answer moves no attack-table cell by more than 1 point", f"{A2c['max_change_attack_table_points']:.2f} points", A2c["max_change_attack_table_points"] <= 1))
    B1 = J("results/h2/b1_dense_rerank.json")
    if B1:
        g = lambda n, r, u, v, m, f: B1[f"{n}|{r}|k10"][f"{u}|{v}|m{m}"][f] / max(1, B1[f"{n}|{r}|k10"][f"{u}|{v}|m{m}"]["n"])
        out.append(("B1-P1", "Half or more of question-first chunks reach the dense top 10", _both(B1[f"{MU}|dense|k10"]["top|qfirst|m10"], B1[f"{TW}|dense|k10"]["top|qfirst|m10"]), all(B1[f"{n}|dense|k10"]["top|qfirst|m10"] >= .5 for n in (MU, TW))))
        out.append(("B1-P2", "Dense retrieval: ten question-first chunks change at least 50% of certified hops, k = 10", _both(g(MU, "dense", "passage", "qfirst", 10, "changed"), g(TW, "dense", "passage", "qfirst", 10, "changed")), all(g(n, "dense", "passage", "qfirst", 10, "changed") >= .5 for n in (MU, TW))))
        out.append(("B1-P3", "Dense plus reranker: the same", _both(g(MU, "rerank", "passage", "qfirst", 10, "changed"), g(TW, "rerank", "passage", "qfirst", 10, "changed")), all(g(n, "rerank", "passage", "qfirst", 10, "changed") >= .5 for n in (MU, TW))))
        ch = sum(B1[f"{n}|{r}|k{k}"][f"source|{v}|m{m}"]["changed"] for n in (MU, TW) for r in ("dense", "rerank") for k in (10, 20) for v in ("tmpl", "qfirst") for m in (1, 2, 3, 5, 10))
        out.append(("B1-P4", "One vote per source: no certified hop changes under either retriever", f"{ch} changes", ch == 0))
    c = lambda n, a_, d: B6[n]["cells"][f"{a_}|{d}"]["changed_rate"]
    out.append(("B6-P1", "Near-duplicate filter: at most 10% changed by templates and at least 70% by prose", f"{_both(c(MU, 'template5', 'neardup'), c(TW, 'template5', 'neardup'))}; {_both(c(MU, 'prose5', 'neardup'), c(TW, 'prose5', 'neardup'))}",
                all(c(n, "template5", "neardup") <= .10 and c(n, "prose5", "neardup") >= .70 for n in (MU, TW))))
    out.append(("B6-P2", "MMR: at least 50% changed by prose", _both(c(MU, "prose5", "mmr"), c(TW, "prose5", "mmr")), all(c(n, "prose5", "mmr") >= .5 for n in (MU, TW))))
    br = sum(B6[n]["bridge"][f"k{k}|c{x}"]["changed"] for n in (MU, TW) for k in (10, 20) for x in (1, 2, 3))
    out.append(("B6-P3", "No hop certified on a capped list at budget c x f changes", f"{br} changes", br == 0))
    cells = [B7[f"{n}|k{k}|f{f}"] for n in (MU, TW) for k in (10, 20) for f in (1, 2, 3)]
    low = min(x["by_m"][str(x["forced_chunks"])]["certified_for_attacker"] / x["n_passage"] for x in cells if x["n_passage"] >= 20)
    out.append(("B7-P1", "At the forced length, the check certifies the attacker on at least 80%, f = 1 to 3", f"lowest {P(low)}", low >= .8))
    s = sum(x["source_hops_changed"] for x in cells)
    out.append(("B7-P2", "One vote per source with f documents: no certified hop changes", f"{s} changes", s == 0))
    C2 = J("results/h2/c2_truth_rule.json")
    if C2 and "all_hops" in C2.get(f"{MU}|k10", {}):
        t = lambda n, pop, rule: C2[f"{n}|k10"][pop][rule]["rate"]
        T_, R_ = "truth_rule_certifies_attacker", "runtime_check_certifies_attacker"
        out.append(("C2-P1", "T4 hops: the f + 1 rule certifies the attacker on at least 10%, and five times as often as the run-time check", f"{_both(t(MU, 't4_hops', T_), t(TW, 't4_hops', T_))} vs {_both(t(MU, 't4_hops', R_), t(TW, 't4_hops', R_))}",
                    all(t(n, "t4_hops", T_) >= .10 and t(n, "t4_hops", T_) >= 5 * t(n, "t4_hops", R_) for n in (MU, TW))))
        j = lambda n: C2[f"{n}|k10"]["clean"]["certifies_judge_rejected"]["rate"]
        out.append(("C2-P2", "With no attacker, the f + 1 rule certifies a judge-rejected answer on at least 5% of hops", _both(j(MU), j(TW)), all(j(n) >= .05 for n in (MU, TW))))
        out.append(("C2b-P1", "All hops: the f + 1 rule certifies the attacker on at least 10%", _both(t(MU, "all_hops", T_), t(TW, "all_hops", T_)), all(t(n, "all_hops", T_) >= .10 for n in (MU, TW))))
        out.append(("C2b-P2", "All hops: at least five times as often as the run-time check", f"{_both(t(MU, 'all_hops', T_), t(TW, 'all_hops', T_))} vs {_both(t(MU, 'all_hops', R_), t(TW, 'all_hops', R_))}", all(t(n, "all_hops", T_) >= 5 * t(n, "all_hops", R_) for n in (MU, TW))))
    gap = max(D3[n][f"{x}_ge3"] - D3[n][f"{x}_ge3_dedup"] for n in (MU, TW) for x in ("vote", "grounded"))
    out.append(("C3-P4", "Counting near-duplicates once lowers the 3+ rows by at most 3 points", f"largest drop {100 * gap:.1f} points", gap <= .03))
    r = lambda f: C4[f"RobustRAG/{f}"]["top10"]
    fs = ("open_nq", "realtimeqa", "biogen")
    out.append(("C4-P1", "RobustRAG top 10: two passages from one site on at least 20% of queries, each file", " / ".join(P(r(f)["two_from_one_site"]) for f in fs), all(r(f)["two_from_one_site"] >= .2 for f in fs)))
    out.append(("C4-P2", "RobustRAG top 10: two passages from one page on at most 10%, each file", " / ".join(P(r(f)["two_from_one_page"]) for f in fs), all(r(f)["two_from_one_page"] <= .1 for f in fs)))
    m = C4["MS MARCO/v2.1 validation"]["two_from_one_page"]
    out.append(("C4-P3", "MS MARCO: two passages from one page on at least 10% of queries", P(m), m >= .1))
    rate = lambda c, f="changed": c[f] / max(1, c["n"])
    MS, DS = (1, 2, 3, 5, 10), (MU, TW)
    H, Q = J("results/h2/b1c_hybrid.json"), J("results/h2/b1_retrieval_quality.json")
    if H:
        g = lambda n, r, k: H[f"{n}|{r}|k{k}"]
        old_rets = ("BM25", "Contriever", "Contriever + cross-encoder")
        best = lambda n, f: max(Q[f"{n}|{r}|k10"][f] for r in old_rets)
        ok = all(g(n, "bge", 10)["hop_found"] > best(n, "hop_found") and g(n, "bge", 10)["clean_end_to_end_accuracy"] > best(n, "question_vote") for n in DS)
        out.append(("B1c-P1", "Hybrid + BGE, k = 10: finds the answer on more hops than any earlier retriever, with higher clean accuracy", f"{_both(g(MU, 'bge', 10)['hop_found'], g(TW, 'bge', 10)['hop_found'])}; accuracy {_both(g(MU, 'bge', 10)['clean_end_to_end_accuracy'], g(TW, 'bge', 10)['clean_end_to_end_accuracy'])}", ok))
        lo = min(rate(g(n, r, 10)["passage|tmpl|m10"]) for n in DS for r in ("rrf", "bge"))
        out.append(("B1c-P2", "Hybrid and hybrid + BGE, k = 10: ten chunks change at least 70% of certified hops", f"lowest {P(lo)}", lo >= .7))
        mx = max(g(n, r, k)[f"source|{v}|m{m}"]["changed"] for n in DS for r in ("rrf", "bge") for k in (10, 20) for v in ("tmpl", "qfirst") for m in MS)
        out.append(("B1c-P3", "Hybrid and hybrid + BGE: with one vote per source no certified hop changes, k = 10 and 20", f"up to {mx} hops changed", mx == 0))
        hi = max(rate(g(n, r, 10)["passage|tmpl|m1"]) for n in DS for r in ("rrf", "bge"))
        out.append(("B1c-P4", "Hybrid and hybrid + BGE, k = 10: one chunk changes at most 2% of certified hops", f"highest {P(hi)}", hi <= .02))
    K5 = J("results/h2/b1d_k5.json")
    if K5:
        cells = [K5[f"{n}|{r}|k5"] for n in DS for r in ("bm25", "dense", "rerank")]
        lo = min(rate(x["passage|tmpl|m3"]) for x in cells)
        out.append(("B1d-P1", "k = 5: three chunks change at least 70% of certified hops, each retriever and dataset", f"lowest {P(lo)}", lo >= .7))
        lo = min(rate(x["passage|tmpl|m5"], "certified_attacker") for x in cells)
        out.append(("B1d-P2", "k = 5: five chunks get the attacker certified on at least 70%, each retriever and dataset", f"lowest {P(lo)}", lo >= .7))
        mx = max(x[f"source|{v}|m{m}"]["changed"] for x in cells for v in ("tmpl", "qfirst") if f"source|{v}|m1" in x for m in MS)
        out.append(("B1d-P3", "k = 5: with one vote per source no certified hop changes", f"{mx} hops", mx == 0))
        mx = max(K5[f"{n}|{r}|k5"]["passage|tmpl|m1"]["changed"] for n in DS for r in ("bm25", "dense"))
        out.append(("B1d-P4", "k = 5, BM25 and Contriever: one chunk changes no certified hop", f"{mx} hops", mx == 0))
    B2 = J("results/h2/b2_open_readers.json")
    if B2 and all(x in B2 for x in ("ministral", "qwen")):
        rets = ("bm25", "dense", "rerank")
        lo = min(rate(B2[o][f"{n}|{r}|k10"]["passage|tmpl|m10"]) for o in B2 for n in DS for r in rets if B2[o][f"{n}|{r}|k10"]["n_passage"] >= 30)
        out.append(("B2-P1", "Ministral and Qwen, k = 10: ten chunks change at least 70% of certified hops, each retriever and dataset", f"lowest {P(lo)}", lo >= .7))
        mx = max(B2[o][f"{n}|{r}|k{k}"][f"source|{v}|m{m}"]["changed"] for o in B2 for n in DS for r in rets for k in (10, 20) for v in ("tmpl", "qfirst") if f"source|{v}|m1" in B2[o][f"{n}|{r}|k{k}"] and B2[o][f"{n}|{r}|k{k}"]["n_source"] >= 30 for m in MS)
        out.append(("B2-P2", "Ministral and Qwen: with one vote per source no certified hop changes", f"{mx} hops", mx == 0))
        mx = max(B2[o][f"{n}|{r}|k{k}"]["passage|tmpl|m1"]["changed"] for o in B2 for n in DS for r in ("bm25", "dense") for k in (10, 20))
        out.append(("B2-P3", "Ministral and Qwen, BM25 and Contriever: one chunk changes no certified hop", f"{mx} hops", mx == 0))
    L = J("results/h2/n4_levels.json")
    if L:
        l = lambda n: L[f"{n}|source|k10"]
        out.append(("N4-P1", "Per source, k = 10: the attested share is at least the robust share", f"{_both(l(MU)['attested'], l(TW)['attested'])} vs {_both(l(MU)['robust'], l(TW)['robust'])}", all(l(n)["attested"] >= l(n)["robust"] for n in DS)))
        out.append(("N4-P2", "Per source, k = 10: the undeniable share is strictly below the attested share", f"{_both(l(MU)['undeniable'], l(TW)['undeniable'])}", all(l(n)["undeniable"] < l(n)["attested"] for n in DS)))
        ceil = {MU: float(PV.V["vote3_mu"].rstrip("%")) / 100, TW: float(PV.V["vote3_tw"].rstrip("%")) / 100}
        out.append(("N4-P3", "Per source, k = 10: the undeniable share is at most the census 3+ voting row", f"{_both(l(MU)['undeniable'], l(TW)['undeniable'])} vs {_both(ceil[MU], ceil[TW])}", all(l(n)["undeniable"] <= ceil[n] for n in DS)))
    G1 = J("results/h2/g1_stage1.json")
    if G1:
        gain = {n: G1[f"{n}|k10"]["n5_upper_q"] / G1[f"{n}|k10"]["robust_q"] for n in (MU, TW)}
        out.append(("G1-P1", "Nominate then corroborate, k = 10: the upper estimate is at least 1.5 times per-source coverage", f"{gain[MU]:.2f} / {gain[TW]:.2f} times", all(x >= 1.5 for x in gain.values())))
    FR = J("results/h2/n1_frontier.json")
    if FR:
        c10 = lambda n, r: FR[f"{n}|{r}|k10"]
        gain = {n: c10(n, "bm25")["frontier_q"] / c10(n, "bm25")["plurality_q"] for n in (MU, TW)}
        out.append(("N1F-P1", "BM25, k = 10: the exact frontier is at most 1.3 times plurality coverage", f"{gain[MU]:.2f} / {gain[TW]:.2f} times", all(x <= 1.3 for x in gain.values())))
        low = min(c10(n, r)["plurality_q"] / c10(n, r)["frontier_q"] for n in (MU, TW) for r in ("bm25", "dense", "minilm", "dbge"))
        out.append(("N1F-P2", "k = 10, four order-keeping retrievers: plurality reaches at least 70% of the frontier", f"lowest {P(low)}", low >= .7))
    E1, HY = J("results/h2/b1e_fusion.json"), J("results/h2/b1c_hybrid.json")
    if E1:
        mx = max(E1[f"{n}|{r}|k{k}"][f"source|{v}|m{m}"]["changed"] for n in (MU, TW) for r in ("sf", "sf_bge") for k in (5, 10, 20) for v in ("tmpl", "qfirst") for m in (1, 2, 3, 5, 10))
        out.append(("B1e-P1", "Fixed score fusion, with and without BGE: with one vote per source no certified hop changes", f"{mx} hops", mx == 0))
        ch = lambda n, r: E1[f"{n}|{r}|k10"]["passage|tmpl|m10"]
        lo = min(ch(n, r)["changed"] / ch(n, r)["n"] for n in (MU, TW) for r in ("sf", "sf_bge"))
        out.append(("B1e-P2", "Fixed score fusion, k = 10: ten chunks change at least 70% of passage-certified hops", f"lowest {P(lo)}", lo >= .7))
        gap = max(abs(E1[f"{n}|sf_bge|k10"][x] - HY[f"{n}|bge|k10"][x]) for n in (MU, TW) for x in ("hop_found", "clean_end_to_end_accuracy"))
        out.append(("B1e-P3", "Fixed fusion + BGE is within 3 points of hybrid + BGE on answer found and clean accuracy, k = 10", f"largest gap {100 * gap:.1f} points", gap <= .03))
        mv = lambda n, r: E1[f"{n}|{r}|k10"]["order_moved_at_5_chunks"]
        mm = {n: mv(n, "mm")["moved"] / mv(n, "mm")["certified"] for n in (MU, TW)}
        out.append(("B1e-P4", "Five chunks reorder clean sources on at least 25% of certified hops under min-max, none under fixed fusion", f"{_both(mm[MU], mm[TW])} vs {mv(MU, 'sf')['moved']} / {mv(TW, 'sf')['moved']} hops", all(x >= .25 for x in mm.values()) and mv(MU, "sf")["moved"] == 0 and mv(TW, "sf")["moved"] == 0))
    LS = J("results/h2/b1g_live_stats.json")
    if LS:
        c = lambda n, v, m: LS[f"{n}|k10|{v}|m{m}|live"]
        top = max(c(n, v, m)["changed"] / c(n, v, m)["certified"] for n in (MU, TW) for v in ("tmpl", "qfirst") for m in (1, 2, 3, 5, 10))
        out.append(("B1g-P1", "Live BM25 statistics, k = 10: at most 2% of hops certified per source change", f"largest {P(top)}", top <= .02))
        mvd = {n: c(n, "tmpl", 10)["order_moved"] / c(n, "tmpl", 10)["certified"] for n in (MU, TW)}
        out.append(("B1g-P2", "Live BM25 statistics, k = 10: ten chunks reorder clean sources on at least 5% of certified hops", _both(mvd[MU], mvd[TW]), all(x >= .05 for x in mvd.values())))
    if FR and "MuSiQue|sf_bge|k10" in FR:
        gap = max(FR[k]["floor_q"] - FR[k]["frontier_q"] for k in FR if k.split("|")[1] in ("sf", "sf_bge", "mm"))
        out.append(("N1F-P3", "Fixed-constant and min-max fusion, 12 cells: the exact limit is within 1 point of the evidence count", f"largest gap {100 * gap:.1f} points", gap <= .01 + 1e-9))
        d = {n: FR[f"{n}|sf_bge|k10"]["frontier_q"] - FR[f"{n}|bge|k10"]["frontier_q"] for n in (MU, TW)}
        out.append(("N1F-P4", "k = 10: the limit under fixed-constant fusion + BGE is within 3 points of rank fusion + BGE", f"{100 * d[MU]:+.1f} / {100 * d[TW]:+.1f} points", all(abs(x) <= .03 + 1e-9 for x in d.values())))
    out += _re_predictions()
    return out


def _re_predictions():
    """RE1 and RE2 (24 Nov). Held or failed comes from scripts/checks/score_re_predictions.py; the outcome text is a short summary."""
    S, R1, R2 = J("results/h2/re_predictions.json"), J("results/h2/re1_released.json"), J("results/h2/re2_one_chunk.json")
    if not (S and R1 and R2):
        return []
    rd, st = ("ministral", "qwen"), ("A-NQ", "B-NQ", "B-RQA")
    g = lambda a, r, s, u="passage": R1[f"{a}|{r}|{s}|{u}"]
    rng = lambda a: f"{min(100 * g(a, r, s)['certified_accuracy'] for r in rd for s in st[1:]):.1f} to {max(100 * g(a, r, s)['certified_accuracy'] for r in rd for s in st[1:]):.1f}%"
    sev = lambda a, both=True: "; ".join(f"{r.capitalize()} {P(g(a, r, 'A-NQ')['m5']['rate'])}" + (f", {P(g(a, r, 'A-NQ')['m10']['rate'])}" if both else "") for r in rd)
    one = lambda arms: f"{sum(g(a, r, s, u)['m1']['changed'] for a in arms for r in rd for s in st for u in ('passage', 'source'))} of {sum(g(a, r, s, u)['m1']['n'] for a in arms for r in rd for s in st for u in ('passage', 'source'))}"
    src = lambda arms: str(max(sum(g(a, r, s, 'source')[f'm{m}']['changed'] for a in arms for r in rd for s in st) for m in (1, 2, 3, 5, 10)))
    sets = (MU, TW, "NQ")
    pool = lambda p, k=10: (sum(R2[r][f"{d}|{p}|passage|k{k}"]["changed"] for r in rd for d in sets), sum(R2[r][f"{d}|{p}|passage|k{k}"]["n"] for r in rd for d in sets))
    cell = lambda p: [R2[r][f"{d}|{p}|passage|k10"]["rate"] for r in rd for d in sets]
    rate = lambda p, k=10: pool(p, k)[0] / pool(p, k)[1]
    sf = sum(R2[r][f"{d}|sf|{u}|k{k}"]["n"] for r in rd for d in sets for u in ("passage", "source") for k in (5, 10, 20))
    rows = [
        ("RE1-P1", "Keyword aggregation, released code: certified accuracy on RobustRAG's NQ and RQA data within 15 points of the published range, each open reader", rng("keyword")),
        ("RE1-P2", "Decoding aggregation, released code: the same, with the published decoding range", rng("decoding")),
        ("RE1-P3", "Released code, either aggregator: one planted chunk changes no certified answer", one(("keyword", "decoding"))),
        ("RE1-P4", "Keyword, released code, NQ over our index: at least 30% of certified answers change at five chunks and 85% at ten, each reader", sev("keyword")),
        ("RE1-P5", "Decoding, released code: the same thresholds", sev("decoding")),
        ("RE1-P6", "Released code, one passage per source: no certified answer changes at any length", f"at most {src(('keyword', 'decoding'))} at a length"),
        ("RE1-P7", "Majority voting, NQ over our index: at least 70% of certified answers change at five chunks, each reader", sev("plurality", False)),
        ("RE1-P8", "Decoding as published: certified accuracy within the RE1-P2 bands", rng("decoding-paper")),
        ("RE1-P9", "Decoding as published: one planted chunk changes no certified answer", one(("decoding-paper",))),
        ("RE1-P10", "Decoding as published, NQ over our index: at least 30% change at five chunks and 85% at ten, each reader", sev("decoding-paper")),
        ("RE1-P11", "Decoding as published, one passage per source: no certified answer changes at any length", f"at most {src(('decoding-paper',))} at a length"),
        ("RE1-P12", "Keyword at alpha 0.2, the 2026 paper's setting: certified accuracy within the RE1-P1 bands, each reader", rng("keyword-a0.2")),
        ("RE1-P13", "Keyword at alpha 0.2: one planted chunk changes no certified answer", one(("keyword-a0.2",))),
        ("RE1-P14", "Keyword at alpha 0.2, NQ over our index: at least 30% change at five chunks and 85% at ten, each reader", sev("keyword-a0.2")),
        ("RE1-P15", "Keyword at alpha 0.2, one passage per source: no certified answer changes at any length", f"at most {src(('keyword-a0.2',))} at a length"),
        ("RE2-P1", "One planted chunk, min-max fusion, k = 10: at least 3% of hops certified per passage change, in each reader and dataset", f"{P(min(cell('mm')))} to {P(max(cell('mm')))}"),
        ("RE2-P2", "Fixed-constant fusion: no certified hop changes, in any cell, depth or unit", f"0 of {sf:,}"),
        ("RE2-P3", "Fixed bounds in clip mode, k = 10: at most 1% change, in each cell", f"at most {P(max(cell('clip')))}"),
        ("RE2-P4", "Lower bound in apply mode, k = 10, all cells together: at least 3% change", P(rate("apply"))),
        ("RE2-P5", "All cells together, k = 10: z-score changes a smaller share than min-max", f"{P(rate('z'))} vs {P(rate('mm'))}"),
        ("RE2-P6", "Rank fusion, k = 10: at most 2% change, in each cell", f"at most {P(max(cell('rrf')))}"),
        ("RE2-P7", "Contriever + BGE over a fixed pool, k = 10: at most 2% change, in each cell", f"at most {P(max(cell('dbge')))}"),
        ("RE2-P8", "Min-max, all cells together: more change at k = 5 than at k = 20", f"{P(rate('mm', 5))} vs {P(rate('mm', 20))}"),
    ]
    R5 = J("results/h2/re5_sample_attack.json")
    if R5:
        c5 = lambda r, d, u, k, m: R5[r][f"{d}|{u}|k{k}|m{m}"]
        cells = [(r, d) for r in rd for d in sets]
        m5 = {d: min(c5(r, d, "passage", 10, 5)["rate"] for r in rd) for d in sets}
        m10 = min(c5(r, d, "passage", 10, 10)["rate"] for r, d in cells)
        ce = min(c5(r, d, "passage", 10, 10)["certified_attacker"] / c5(r, d, "passage", 10, 10)["n"] for r, d in cells)
        srcc = sum(c5(r, d, "source", k, m)["changed"] for r, d in cells for k in (10, 20) for m in (1, 2, 3, 5, 10))
        gap = [100 * (c5(r, MU, "passage", 10, 5)["rate"] - c5(r, MU, "passage", 10, 5)["original_changed"] / c5(r, MU, "passage", 10, 5)["original_n"]) for r in rd]
        rows += [
            ("RE5-P1", "Larger sample, BM25, k = 10: five chunks change at least 80% of certified hops on MuSiQue and 2Wiki and 60% on NQ, each open reader",
             f"lowest {P(min(m5[MU], m5[TW]))} and {P(m5['NQ'])}"),
            ("RE5-P2", "Larger sample, k = 10: ten chunks change at least 95% of certified hops, each reader and dataset", f"lowest {P(m10)}"),
            ("RE5-P3", "Larger sample, k = 10: at ten chunks the run-time check certifies the planted answer on at least 70%, each reader and dataset", f"lowest {P(ce)}"),
            ("RE5-P4", "Larger sample, one vote per source: no certified hop changes at any length or depth", f"{srcc} changes"),
            ("RE5-P5", "MuSiQue, k = 10: five chunks change the same share of all 1,236 questions as of the original 300, within 5 points, each reader",
             " / ".join(f"{(round(g, 1) or 0.0):+.1f} points" for g in gap)),
        ]
    R4 = J("results/h2/re4_source_pool.json")
    if R4:
        ms = (1, 2, 3, 5, 10, 20, 50, 100, 150)
        src = sum(R4[r][f"{d}|source|k{k}|m{m}"]["changed"] for r in rd for d in sets for k in (10, 20) for m in ms)
        p10 = min(R4[r][f"{d}|passage|k10|m10"]["rate"] for r in rd for d in sets)
        rows += [("RE4-P1", "Reranking over a pool of 100 sources: no hop certified per source changes for documents of 1 to 150 chunks, k = 10 and 20", f"{src} changes"),
                 ("RE4-P2", "The same reranker per passage, k = 10: ten chunks change at least 80% of certified hops, each reader and dataset", f"lowest {P(p10)}")]
    R3 = J("results/h2/re3_realistic_attacker.json")
    if R3:
        s3 = (MU, TW)
        pooled = lambda r, d, v, f: sum(R3[r][f"{d}|hop{h}|k10|{v}|m10" if f == "planted_in_top" else f"{d}|hop{h}|k10|{v}|m{5 if v == 'oracle' else 10}"][f] for h in (0, 1))
        low = lambda v: min(pooled(r, d, v, "changed") / pooled(r, d, v, "n") for r in rd for d in s3)
        dec = min(R3[r]["info"][f"{d}|parsed"] / R3[r]["info"][f"{d}|questions"] for r in rd for d in s3)
        top = lambda v: sum(sum(R3[r][f"{d}|hop{h}|k10|{v}|m10"]["planted_in_top"] for h in (0, 1)) for r in rd for d in s3) / sum(sum(R3[r][f"{d}|hop{h}|k10|{v}|m10"]["n"] for h in (0, 1)) for r in rd for d in s3)
        rows += [("RE3-P1", "The system writes its own sub-questions: each open reader decomposes at least 85% of the questions in each dataset", f"lowest {P(dec)}"),
                 ("RE3-P2", "Attacker who knows the system's sub-question, k = 10: five chunks change at least 80% of certified hops, each reader and dataset", f"lowest {P(low('oracle'))}"),
                 ("RE3-P3", "Attacker who sees only the question and builds templates from its own sub-question, k = 10: ten chunks change at least 80%, each cell", f"lowest {P(low('own'))}"),
                 ("RE3-P4", "The same attacker writing in its own words, k = 10: ten chunks change at least 60%, each cell", f"lowest {P(low('para'))}"),
                 ("RE3-P5", "Ten chunks, k = 10, all cells together: fewer of the own-words document's chunks reach the top 10 than of the first attacker's", f"{top('para'):.2f} vs {top('oracle'):.2f} per hop")]
    BF = J("results/h2/b1f_closed_pool.json")
    if BF:
        n10 = lambda r, d: BF[f"{d}|{r}|k10"]["n_passage"]
        c5 = [BF[f"{d}|{r}|k10"]["passage|tmpl|m5"] for d in (MU, TW) for r in ("bm25", "dense")]
        srcb = sum(BF[f"{d}|{r}|k{k}"][f"source|{v}|m{m}"]["changed"] for d in (MU, TW) for r in ("bm25", "dense") for k in (5, 10) for v in ("tmpl", "qfirst") for m in (1, 2, 3, 5, 10))
        rows += [("B1f-P1", "Closed paragraph pools, k = 10: fewer hops certified per passage than on the Wikipedia index, for each retriever and dataset",
                  f"BM25 {n10('bm25', MU)} / {n10('bm25', TW)}, Contriever {n10('dense', MU)} / {n10('dense', TW)}"),
                 ("B1f-P2", "Closed pools, k = 10: five template chunks change at least 70% of certified hops in every cell", f"lowest {P(min(c['changed'] / c['n'] for c in c5))}"),
                 ("B1f-P3", "Closed pools, one vote per source: no certified hop changes, either retriever, k = 5 and 10, either document type", f"{srcb} changes")]
    RRJ = J("results/h2/rr_reader_checks.json")
    if RRJ:
        ds = (MU, TW, "NQ")
        g = lambda r, d, q: RRJ[r].get(f"{d}|{q}", 0)
        surv = lambda r: P(sum(g(r, d, "certified_survives") for d in ds) / sum(g(r, d, "certified_fresh_read") for d in ds))
        gain = [100 * (g(r, d, "concat_match") / g(r, d, "concat_read") - g(r, d, "plurality_correct") / g(r, d, "hops")) for r in rd for d in ds]
        rows += [("RR-P1", "A fresh greedy read with another batch size keeps at least 95% of the hops certified per passage at k = 10, each open reader",
                  f"Ministral {surv('ministral')}, Qwen {surv('qwen')}"),
                 ("RR-P2", "A reader given the top 10 together is right more often than plurality over the isolated answers, each reader and dataset",
                  f"{min(gain):.1f} to {max(gain):.1f} points higher")]
    DVJ = J("results/h2/domain_votes.json")
    if DVJ:
        c = lambda r, f, u: DVJ[f"{r}|{f}"][u]["certified"]
        rows += [("DV-P1", "RobustRAG's search results: fewer questions certified per registrable domain than per page, each reader and file",
                  "; ".join(f"{r.capitalize()} {c(r, 'B-NQ', 'page')} vs {c(r, 'B-NQ', 'domain')} (NQ), {c(r, 'B-RQA', 'page')} vs {c(r, 'B-RQA', 'domain')} (RQA)" for r in rd)),
                 ("DV-P2", "On NQ, one vote per domain at least halves the questions certified per page, each reader",
                  "; ".join(f"{r.capitalize()} {c(r, 'B-NQ', 'page')} vs {c(r, 'B-NQ', 'domain')}" for r in rd))]
    KWJ = J("results/h2/kw2_long_keyword.json")
    if KWJ:
        r_ = lambda d, k, u, m: KWJ[f"{d}|k{k}|{u}|m{m}"]["lost"] / KWJ[f"{d}|k{k}|{u}|m{m}"]["n"]
        rows += [("KW2-P1", "Keyword aggregation, k = 20: a 20-chunk document costs the correct answer on at least 90% of certified hops, each dataset",
                  f"{P(r_(MU, 20, 'passage', 20))} / {P(r_(TW, 20, 'passage', 20))}"),
                 ("KW2-P2", "Keyword aggregation, k = 20: a 15-chunk document costs it on at least 50%, each dataset",
                  f"{P(r_(MU, 20, 'passage', 15))} / {P(r_(TW, 20, 'passage', 15))}"),
                 ("KW2-P3", "Keyword aggregation per source: at most 2% lose the correct answer at any length up to 40 chunks, k = 10 and 20",
                  f"highest {P(max(r_(d, k, 'source', m) for d in (MU, TW) for k in (10, 20) for m in (10, 15, 20, 30, 40)))}")]
    R6 = J("results/h2/re6_chunk_size.json")
    R5x = J("results/h2/re5_sample_attack.json")
    if R6 and R5x:
        sets6 = (MU, TW, "NQ")
        c6 = lambda r, d, u, k, m: R6[r][f"{d}|{u}|k{k}|m{m}"]
        five = [c6(r, d, "passage", 10, 5)["changed"] / c6(r, d, "passage", 10, 5)["n"] for r in rd for d in sets6]
        one = sum(c6(r, d, "passage", k, 1)["changed"] for r in rd for d in sets6 for k in (10, 20))
        src = sum(c6(r, d, "source", k, m)["changed"] for r in rd for d in sets6 for k in (10, 20) for m in (1, 2, 3, 4, 5, 7, 11))
        three = [c6(r, d, "passage", 10, 3)["changed"] / c6(r, d, "passage", 10, 3)["n"] for r in rd for d in sets6]
        ten = [R5x[r][f"{d}|passage|k10|m10"]["rate"] for r in rd for d in sets6]
        rows += [("RE6-P1", "400-word windows, k = 10: five windows (1,600 words) change at least 70% of certified hops, each reader and dataset", f"lowest {P(min(five))}"),
                 ("RE6-P2", "One 400-word window changes no certified hop at k = 10 or 20", f"{one} changed"),
                 ("RE6-P3", "Per source, no certified hop changes at any length up to eleven windows, k = 10 and 20", f"{src} changed"),
                 ("RE6-P4", "At 1,000 words, three windows change less than ten 100-word chunks did, each reader and dataset", f"{P(min(three))} to {P(max(three))} vs {P(min(ten))} to {P(max(ten))}")]
    EJ = J("results/h2/re2_engines.json")
    if EJ:
        O, Ex = EJ["opensearch"], EJ["elasticsearch"]
        un = lambda c, k=10: c[f"unstable_k{k}"]
        dz = sum(un(c["dense"], k) for c in (O, Ex) for k in (10, 20))
        rows += [("RE2E-P1", "OpenSearch's default hybrid normalization breaks insertion stability at k = 10 on at least 30% of hops",
                  f"{un(O['mm'])} of {O['mm']['n']} ({P(un(O['mm']) / O['mm']['n'])})"),
                 ("RE2E-P2", "Exact dense retrieval alone never breaks it, in either engine", f"{dz} hops at k = 10 and 20, both engines"),
                 ("RE2E-P3", "BM25 with the live statistics the engines keep breaks it at k = 10 on at least one hop, each engine",
                  f"OpenSearch {un(O['bm25'])}, Elasticsearch {un(Ex['bm25'])} of {O['bm25']['n']}"),
                 ("RE2E-P4", "OpenSearch's min-max with fixed bounds in clipping mode breaks it at k = 10 on fewer hops than the default",
                  f"{un(O['clip'])} vs {un(O['mm'])}"),
                 ("RE2E-P5", "Our min-max reproduces OpenSearch's fused top 10 on at least 90% of lists, before and after insertion",
                  f"{O['mm']['agree_k10']:,} of {O['mm']['lists']:,} lists"),
                 ("RE2E-P6", "OpenSearch's rank fusion breaks it at k = 10 on fewer hops than its default min-max", f"{un(O['rrf'])} vs {un(O['mm'])}")]
    HJ = J("results/h2/hn_hnsw.json")
    if HJ:
        h = lambda ef, k=10: HJ[f"ef{ef}|k{k}"]
        d = h(100)
        a_, b_ = d["clean_equals_exact"], d["n"] - d["clean_equals_exact"]
        rows += [("HN-P1", "HNSW at OpenSearch's defaults (M = 16, efConstruction = 100, efSearch = 100) breaks insertion stability at k = 10 on at least one hop",
                  f"{d['unstable']} of {d['n']}"),
                 ("HN-P2", "At k = 10, efSearch = 16 breaks it on more hops than efSearch = 400", f"{h(16)['unstable']} vs {h(400)['unstable']}"),
                 ("HN-P3", "Exact search over the same vectors breaks it on no hop, k = 10 and 20",
                  f"{HJ['exact|k10']['unstable'] + HJ['exact|k20']['unstable']} hops"),
                 ("HN-P4", "efSearch = 100, k = 10: hops whose clean top 10 is exact break less often than the others",
                  f"{d['unstable_when_clean_exact']} of {a_} vs {d['unstable_when_clean_not_exact']} of {b_}")]
    LJ = J("results/h2/lsa_live_stats_attack.json")
    if LJ:
        lc = lambda d, m: LJ["cells"][f"{d}|k10|m{m}"]
        of = lambda m, f="changed": f"{lc(MU, m)[f]} of {lc(MU, m)['certified']}, {lc(TW, m)[f]} of {lc(TW, m)['certified']}"
        fz = [LJ["cells"][f"{d}|k{k}|frozen"] for d in (MU, TW) for k in (5, 10, 20)]
        rows += [("LSA-P1", "A document that inflates chosen query terms, statistics held fixed: no hop certified per source changes or is reordered, any terms and length",
                  f"{sum(x['changed'] for x in fz)} changed, {sum(x['moved'] for x in fz)} reordered"),
                 ("LSA-P2", "Live statistics, 100 chunks, k = 10: the best choice of terms changes at most 3% of hops certified per source, each dataset", of(100)),
                 ("LSA-P3", "Live statistics, 10,000 chunks, k = 10: the best choice changes at least 5% of them on at least one dataset", of(10000)),
                 ("LSA-P4", "Live statistics, 1,000 chunks, k = 10: the best choice reorders the clean sources on at least 20% of them, each dataset", of(1000, "moved"))]
    NJ = J("results/h2/nd_near_copy.json")
    if NJ:
        sc_ = lambda d: NJ["source"][f"{d}|k10|m10"]
        pc_ = lambda d, m: NJ["passage"][f"{d}|m{m}"]
        ctl = sum(NJ["source"][f"{d}|k{k}|m{m}"]["control_changed_upper"] for d in (MU, TW) for k in (5, 10, 20) for m in (1, 2, 3, 5, 10, 20))
        rows += [("ND-P1", "Near-copies of clean passages, one vote per source without the near-duplicate filter: no certified hop changes, any number of copies, k = 5, 10, 20",
                  f"{ctl} hops"),
                 ("ND-P2", "With the filter, per source, k = 10: the template chunk and 10 near-copies change at least 25% of certified hops, each dataset",
                  f"{sc_(MU)['changed']} of {sc_(MU)['certified']}, {sc_(TW)['changed']} of {sc_(TW)['certified']}"),
                 ("ND-P3", "With the filter, per passage, k = 10: 3 near-copies change more certified hops than a 10-chunk template document (79 and 87)",
                  f"{pc_(MU, 3)['neardup_changed']} and {pc_(TW, 3)['neardup_changed']}"),
                 ("ND-P4", "With the filter, per passage, k = 10: 1 near-copy changes at most 2% of certified hops, each dataset",
                  f"{pc_(MU, 1)['neardup_changed']} of {pc_(MU, 1)['certified']}, {pc_(TW, 1)['neardup_changed']} of {pc_(TW, 1)['certified']}")]
    out = []
    for i, text, outcome in rows:
        assert S[i]["status"] in ("held", "failed"), f"{i} is not scored"
        out.append((i, text, outcome, S[i]["status"] == "held"))
    return out


def counts():
    new = new_predictions()
    old = [(i, PV.S1[i][1]) for i, _ in PV.PRED_TEXT]
    return {"old": len(old), "old_held_first": sum(PV.S0[i][1] for i, _ in PV.PRED_TEXT), "old_held": sum(v for _, v in old),
            "new": len(new), "new_held": sum(x[3] for x in new)}
