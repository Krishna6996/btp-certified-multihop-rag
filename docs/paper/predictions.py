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
    return out


def counts():
    new = new_predictions()
    old = [(i, PV.S1[i][1]) for i, _ in PV.PRED_TEXT]
    return {"old": len(old), "old_held_first": sum(PV.S0[i][1] for i, _ in PV.PRED_TEXT), "old_held": sum(v for _, v in old),
            "new": len(new), "new_held": sum(x[3] for x in new)}
