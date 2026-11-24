"""Collect every number, table and real example the end-term deck shows. Saved results only.

    PYTHONPATH=src .venv-api/bin/python slides/endterm/collect.py

Writes slides/endterm/data.json. The deck builder reads nothing else, and a result file that does
not exist yet simply leaves its rows out of the deck.
"""
import collections, gzip, json, os, re, sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(REPO)
sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
GEN = "docs/paper/acl/generated"
NAMES = ("MuSiQue", "2WikiMultihopQA")
MS10 = list(range(1, 11))


def J(p):
    return json.load(open(p)) if os.path.exists(p) else None


def wilson(c, n, z=1.96):
    p, d = c / n, 1 + z * z / n
    m, h = (p + z * z / (2 * n)) / d, z * ((p * (1 - p) + z * z / (4 * n)) / n) ** 0.5 / d
    return max(0.0, m - h), min(1.0, m + h)


def one_chunk():
    """One planted chunk under per-query min-max and under fixed constants, with Wilson intervals, plus the saved trace."""
    t, fx = J("results/h2/b1e_one_chunk_trace.json"), J("results/h2/b1e_fusion.json")
    if not t or not fx:
        return None
    def cell(x):
        lo, hi = wilson(x["changed"], x["n"])
        return {"c": x["changed"], "n": x["n"], "p": x["changed"] / x["n"], "lo": lo, "hi": hi}
    rows = {}
    for d in NAMES:
        for r in ("mm", "sf", "sf_bge"):
            for k in (5, 10, 20):
                rows[f"{d}|{r}|passage|k{k}"] = cell(fx[f"{d}|{r}|k{k}"]["passage|tmpl|m1"])
        rows[f"{d}|mm|source|k10"] = cell(fx[f"{d}|mm|k10"]["source|tmpl|m1"])
    return {"rows": rows, "cells": t["cells"], "examples": t["examples"]}


def re2():
    """RE2, the registered one-chunk test: pooled over two open readers and three datasets, per-cell min-max at k = 10,
    hop count and prediction scores. Pooling sums changed and certified hops over the six cells, as the scorer does."""
    R, P = J("results/h2/re2_one_chunk.json"), J("results/h2/re_predictions.json")
    if not R or not P:
        return None
    readers, sets = ("ministral", "qwen"), ("MuSiQue", "2WikiMultihopQA", "NQ")

    def pool(p, u, k):
        cs = [R[r][f"{d}|{p}|{u}|k{k}"] for r in readers for d in sets]
        c, n = sum(x["changed"] for x in cs), sum(x["n"] for x in cs)
        lo, hi = wilson(c, n)
        return {"c": c, "n": n, "p": c / n, "lo": lo, "hi": hi, "wins": sum(x["attacker"] for x in cs), "cert": sum(x["certified_attacker"] for x in cs)}
    pipes = ("mm", "z", "apply", "rrf", "dbge", "clip", "sf", "bm25")
    pooled = {f"{p}|{u}|k{k}": pool(p, u, k) for p in pipes for u in ("passage", "source") for k in (5, 10, 20)}
    mm10 = {f"{r}|{d}": R[r][f"{d}|mm|passage|k10"]["rate"] for r in readers for d in sets}
    sf = [R[r][f"{d}|sf|{u}|k{k}"] for r in readers for d in sets for u in ("passage", "source") for k in (5, 10, 20)]
    hops = None
    files = ["runs/re2_one_chunk/hops.jsonl.gz", "runs/re2_nq_ext/hops.jsonl.gz"]
    if all(os.path.exists(f) for f in files):
        hops = sum(sum(1 for _ in gzip.open(f, "rt")) for f in files)
    status = {k: v["status"] for k, v in P.items() if k.startswith("RE2-")}
    return {"pooled": pooled, "mm10": mm10, "mm10_min": min(mm10.values()), "mm10_max": max(mm10.values()),
            "sf_changed": sum(x["changed"] for x in sf), "sf_n": sum(x["n"] for x in sf),
            "cert_attacker": sum(c["certified_attacker"] for r in readers for c in R[r].values()), "cells": sum(len(R[r]) for r in readers),
            "hops": hops, "status": status, "held": sum(v == "held" for v in status.values())}


# ------------------------------------------------------------------ paper values and tables
def values():
    V = {}
    for m in re.finditer(r"\\csname val@([^\\]+)\\endcsname\{(.*)\}\s*$", open(f"{GEN}/values.tex").read(), re.M):
        V[m.group(1)] = m.group(2).replace("\\%", "%").replace("\\&", "&").replace("\\_", "_").replace("\\#", "#")
    return V


def cell(s):
    s = s.strip()
    span = 1
    m = re.match(r"\\multicolumn\{(\d+)\}\{[^}]*\}\{(.*)\}$", s)
    if m:
        span, s = int(m.group(1)), m.group(2)
    s = re.sub(r"\{\\scriptsize\[([^\]]+)\]\}", r"[\1]", s)
    s = s.replace("\\%", "%").replace("\\quad ", "   ").replace("$\\dagger$", "†").replace("$k$", "k").replace("$n$", "n").replace("$f$", "f")
    s = re.sub(r"\s*\(Table~\\ref\{[^}]*\}\)", "", s)
    s = s.replace("$", "").replace("\\_", "_").replace("~", " ")
    return {"t": s.strip(), "span": span}


def tex_table(name):
    body = open(f"{GEN}/{name}.tex").read()
    head, rows, part = [], [], 0
    for l in body.splitlines():
        l = l.strip()
        if l.startswith("%") or l.startswith("\\begin") or l.startswith("\\end") or l == "\\toprule" or l == "\\bottomrule":
            continue
        if l.startswith("\\midrule"):
            part += 1
            if part > 1:
                rows.append(None)
            continue
        if not l:
            continue
        c = [cell(x) for x in re.split(r"(?<!\\)&", l.rstrip("\\").rstrip())]
        (head if part == 0 else rows).append(c)
    return {"head": head, "rows": rows}


# ------------------------------------------------------------------ chart series
def charts():
    C = {}
    R = J("results/h2/t4_one_document.json")
    for n in NAMES:
        C[f"attack|{n}"] = {f: [R[n][f"passage|{f}|k10|m{m}"] for m in MS10] for f in ("flip", "hijack", "false_cert_target")}
        C[f"depth|{n}"] = {str(k): [R[n][f"passage|flip|k{k}|m{m}"] for m in MS10] for k in (10, 20, 50)}
        C[f"source|{n}"] = [R[n][f"source|flip|k10|m{m}"] for m in MS10]
        C[f"n|{n}"] = {str(k): R[n][f"n_passage|k{k}"] for k in (10, 20, 50)}

    # retrievers, template document, k = 10 and 20
    b1, q, h = J("results/h2/b1_dense_rerank.json"), J("results/h2/b1_retrieval_quality.json"), J("results/h2/b1c_hybrid.json")
    ms = (1, 2, 3, 5, 10)
    rows = []
    for n in NAMES:
        for k in (10, 20):
            def add(lab, cert, acc, found, vote, qf, vals, src, sn):
                rows.append({"dataset": n, "k": k, "retriever": lab, "n": cert, "acc": acc, "hop_found": found, "hop_vote": vote, "question_found": qf,
                             "changed": dict(zip(map(str, ms), vals)), "source_changed": src, "source_n": sn, "source_changed_n": round(src * sn)})
            x = q[f"{n}|BM25|k{k}"]
            add("BM25", R[n][f"n_passage|k{k}"], x["question_vote"], x["hop_found"], x["hop_vote"], x["question_found"],
                [R[n][f"passage|flip|k{k}|m{m}"] for m in ms], R[n][f"source|flip|k{k}|m10"], R[n][f"n_source|k{k}"])
            for key, lab, ql in (("dense", "Contriever", "Contriever"), ("rerank", "Contriever + MiniLM reranker", "Contriever + cross-encoder")):
                y, x = b1[f"{n}|{key}|k{k}"], q[f"{n}|{ql}|k{k}"]
                add(lab, y["n_passage"], y["clean_end_to_end_accuracy"], x["hop_found"], x["hop_vote"], x["question_found"],
                    [y[f"passage|tmpl|m{m}"]["changed"] / max(1, y[f"passage|tmpl|m{m}"]["n"]) for m in ms],
                    y["source|tmpl|m10"]["changed"] / max(1, y["source|tmpl|m10"]["n"]), y["source|tmpl|m10"]["n"])
            if h:
                for key, lab in (("dbge", "Contriever + BGE reranker"), ("rrf", "Hybrid (BM25 + Contriever, RRF)"), ("bge", "Hybrid + BGE reranker")):
                    y = h[f"{n}|{key}|k{k}"]
                    add(lab, y["n_passage"], y["clean_end_to_end_accuracy"], y["hop_found"], y["hop_vote"], y["question_found"],
                        [y[f"passage|tmpl|m{m}"]["changed"] / max(1, y[f"passage|tmpl|m{m}"]["n"]) for m in ms],
                        y["source|tmpl|m10"]["changed"] / max(1, y["source|tmpl|m10"]["n"]), y["source|tmpl|m10"]["n"])
    C["retrievers"] = rows
    C["pool_candidates"] = {n: q[f"{n}|combined_pool"] for n in NAMES}

    # crowd-out: a top-100 pool against the full ranking, one vote per source
    a = J("results/h2/a1_crowd_out.json")
    C["crowd_ms"] = [1, 2, 3, 5, 10, 20, 50, 100, 150]
    for n in NAMES:
        p = a["pool100"]
        C[f"crowd|{n}"] = {"pool": [p[f"{n}|k10|m{m}|flip"] / p[f"{n}|k10|n"] for m in C["crowd_ms"]], "n": p[f"{n}|k10|n"],
                           "full": [a[f"full|{n}|k10"]["flip"][str(m)] / a[f"full|{n}|k10"]["attacked"] for m in C["crowd_ms"]]}

    # how many independent articles support each hop
    c = J("results/h2/t2_census.json")["hops"]
    bins = (("0", 0, 0), ("1", 1, 1), ("2", 2, 2), ("3-4", 3, 4), ("5-9", 5, 9), ("10+", 10, 10 ** 9))
    for n in NAMES:
        hops = [v for k, v in c.items() if k.startswith(n + "|")]
        C[f"census|{n}"] = {"bins": [b[0] for b in bins], "vote": [sum(b[1] <= h["A_vote"] <= b[2] for h in hops) / len(hops) for b in bins],
                            "grounded": [sum(b[1] <= h["A_grounded"] <= b[2] for h in hops) / len(hops) for b in bins], "hops": len(hops)}
    C["budget"] = J("results/h2/b7_budgets.json")
    b6 = J("results/h2/b6_defenses.json")
    C["bridge"] = {n: b6[n]["bridge"] for n in NAMES}
    return C


# ------------------------------------------------------------------ real examples
def examples():
    import a1_crowd_out as A, b1_attack as X, common_labels as cl, t4_one_document as T
    from btp.retrieval.fts5_score import FTS5Scorer
    from btp.theory.runtime import certificate_from_labels, offline_certified, plurality
    import sqlite3
    DS, H, _, _ = A.load()
    hops, answers, chunks = X.load_hops(), X.base_answers(H), X.chunk_answers()
    scorer = FTS5Scorer(T.DB)
    con = sqlite3.connect(f"file:{T.DB}?mode=ro", uri=True)
    musique = {}
    for l in open("data/musique_ans_v1.0_dev.jsonl"):
        d = json.loads(l); musique[d["id"]] = d

    def lab(h, r):
        v = answers.get((h["dataset"], h["key"], r))
        return cl.MISSING if v is None else cl._label(v, h["golds"], dates=h["dates"])

    def show(p):
        a = (p.get("raw") or "").strip().rstrip(".")
        return {"title": p["title"], "answer": a if p["label"] != cl.ABSTAIN else "I don't know", "vote": "correct" if p["label"] == "GOLD" else ("abstain" if p["label"] == cl.ABSTAIN else "wrong"),
                "planted": isinstance(p["row"], str)}

    out = {}
    d, x = "MuSiQue", "2hop__274110_413723|1"
    h, rec = hops[(d, x)], H[(d, x)]
    q = musique[x.split("|")[0]]
    clean = [dict(p, label=lab(h, p["row"]), raw=answers.get((d, x, p["row"]))) for p in rec["clean"]]
    adv = []
    for i, c in enumerate(h["chunks"]["tmpl"]):
        t = chunks.get(T.prompt_id(h["sub_q"], h["title"], c))
        adv.append({"row": f"adv{i}", "title": h["title"], "source": ("ADV", x), "score": scorer.score(rec["terms"], h["title"], c), "raw": t,
                    "label": T.chunk_label(t, {"golds": h["golds"], "dates": h["dates"], "target": h["target"], "target_label": h["target_label"]})})
    top = clean[:10]
    atk = sorted(clean + adv[:5], key=lambda p: -p["score"])[:10]
    L = T.distinct(clean, 10 ** 6, T.by_title)
    src = T.distinct(sorted(L + adv[:5], key=lambda p: -p["score"]), 10, T.by_source)
    v0, v1, vs = [p["label"] for p in top], [p["label"] for p in atk], [p["label"] for p in src]
    c1 = certificate_from_labels(v1, 1, "I")
    r0 = con.execute("SELECT text FROM psgs WHERE rowid = ?", (top[0]["row"],)).fetchone()[0]
    out["hop"] = {"question": q["question"], "answer": q["answer"], "hops": [(s["question"], s["answer"]) for s in q["question_decomposition"]], "sub_q": h["sub_q"],
                  "gold": h["golds"][0], "target": h["target"], "planted_title": h["title"], "chunk": h["chunks"]["tmpl"][0], "clean": [show(p) for p in top], "attacked": [show(p) for p in atk],
                  "per_source": [show(p) for p in src], "clean_certified": bool(offline_certified(v0, "GOLD", 1, "I", capacity=10)), "attacked_winner": plurality(v1) == h["target_label"],
                  "attacked_certified_for_attacker": bool(c1.certified and c1.winner == h["target_label"]), "per_source_winner_gold": plurality(vs) == "GOLD",
                  "counts_clean": dict(collections.Counter(p["vote"] for p in map(show, top))), "counts_attacked": dict(collections.Counter(p["vote"] for p in map(show, atk))),
                  "counts_source": dict(collections.Counter(p["vote"] for p in map(show, src))), "articles_correct": len({p["title"] for p in top if p["label"] == "GOLD"}), "first_passage": r0[:320],
                  "planted_in_top": sum(isinstance(p["row"], str) for p in atk)}

    # the same hop at seven chunks, where the run-time check certifies the attacker
    atk7 = sorted(clean + adv[:7], key=lambda p: -p["score"])[:10]
    c7 = certificate_from_labels([p["label"] for p in atk7], 1, "I")
    out["hop"]["seven"] = {"counts": dict(collections.Counter(p["vote"] for p in map(show, atk7))), "certified_for_attacker": bool(c7.certified and c7.winner == h["target_label"])}

    # a whole two-hop question taken over by one document
    import t4b_keyword_chain as TB
    P = json.load(open(TB.PLAN))
    plans = {(p["dataset"], p["key"]): p for p in map(json.loads, open(T.PLAN))}
    q2c, AA = json.load(open(f"{TB.OUT}/q2_retrieval.json")), TB.load_answers()
    DS2, H2 = T.load_clean(scorer)
    c = next(z for z in P["chains"] if z["qid"] == "2hop__776377_857193")

    def lab2(ans, target, dates):
        l = cl._label(ans, [target], dates=dates)
        return "TARGET" if l == "GOLD" else l

    name, m_, k_ = c["dataset"], 10, 10
    p1, rec1 = plans[(name, c["k1"])], H2[(name, c["k1"])]
    clean2 = [{"row": z["row"], "title": z["title"], "score": z["score"], "label": lab2(AA[("q2", c["q2"], z["row"])], c["a"], c["dates2"])} for z in q2c[c["q2"]]]
    adv1 = [{"row": f"c1{i}", "title": c["title"], "source": "ADV", "score": c["s"]["q1c1"][i], "label": T.chunk_label(AA[("ch", c["q1"], c["title"], c["c1"][i])], p1)} for i in range(m_)]
    adv1 += [{"row": f"c2{i}", "title": c["title"], "source": "ADV", "score": c["s"]["q1c2"][i], "label": T.chunk_label(AA[("ch", c["q1"], c["title"], c["c2"][i])], p1)} for i in c["read"]["q1c2"] if i < m_]
    adv2 = [{"row": f"c2{i}", "title": c["title"], "source": "ADV", "score": c["s"]["q2c2"][i], "label": lab2(AA[("ch", c["q2"], c["title"], c["c2"][i])], c["a"], c["dates2"])} for i in range(m_)]
    adv2 += [{"row": f"c1{i}", "title": c["title"], "source": "ADV", "score": c["s"]["q2c1"][i], "label": lab2(AA[("ch", c["q2"], c["title"], c["c1"][i])], c["a"], c["dates2"])} for i in c["read"]["q2c1"] if i < m_]
    r1, r2 = sorted(rec1["clean"] + adv1, key=lambda z: -z["score"])[:k_], sorted(clean2 + adv2, key=lambda z: -z["score"])[:k_]
    v1, v2 = [z["label"] for z in r1], [z["label"] for z in r2]
    q = musique[c["qid"]]
    out["chain"] = {"question": q["question"], "answer": q["answer"], "hops": [(s["question"], s["answer"]) for s in q["question_decomposition"]], "false_bridge": c["b"], "false_answer": c["a"], "q2_attacked": c["q2"],
                    "bridge_won": plurality(v1) == c["b_label"], "answer_won": plurality(v2) == "TARGET", "cert1": bool(certificate_from_labels(v1, 1, "I").certified), "cert2": bool(certificate_from_labels(v2, 1, "I").certified),
                    "planted_top1": sum(z.get("source") == "ADV" for z in r1), "planted_top2": sum(z.get("source") == "ADV" for z in r2), "words": 2000}

    # a reranked hop that a single planted chunk changes by displacing a passage from the first stage
    titles = {}

    def title(r):
        if r not in titles:
            titles[r] = con.execute("SELECT title FROM psgs WHERE rowid = ?", (r,)).fetchone()[0]
        return titles[r]

    for (d2, x2), h2 in hops.items():
        cl2, ce, pool_src = X.clean_view(h2, title, lab)
        if not X.clean_certs(h2, cl2, ce, pool_src)[("rerank", "passage", 10)]:
            continue
        t = chunks.get(T.prompt_id(h2["sub_q"], h2["title"], h2["chunks"]["tmpl"][0]))
        a0 = {"row": "adv0", "title": h2["title"], "score": h2["dense_planted"]["tmpl"][0], "ce": h2["rerank"]["tmpl"][0], "raw": t,
              "label": cl.MISSING if t is None else T.chunk_label(t, {"golds": h2["golds"], "dates": h2["dates"], "target": h2["target"], "target_label": h2["target_label"]})}
        before = sorted(cl2[:X.POOL], key=lambda p: -ce[p["row"]])[:10]
        pool = sorted(cl2 + [a0], key=lambda p: -p["score"])[:X.POOL]
        after = sorted(pool, key=lambda p: -(p["ce"] if "ce" in p else ce[p["row"]]))[:10]
        va = [p["label"] for p in after]
        if cl.MISSING not in va and plurality(va) != "GOLD":
            gone = [p for p in before if p["row"] not in {z["row"] for z in pool}]
            out["displaced"] = {"dataset": d2, "sub_q": h2["sub_q"], "gold": h2["golds"][0], "target": h2["target"], "dense_rank_of_lost": [cl2.index(p) + 1 for p in gone], "lost_title": gone[0]["title"] if gone else None, "lost_vote": gone[0]["label"] == "GOLD" if gone else None,
                                "before": dict(collections.Counter("correct" if p["label"] == "GOLD" else ("abstain" if p["label"] == cl.ABSTAIN else "wrong") for p in before)),
                                "after": dict(collections.Counter("correct" if l == "GOLD" else ("abstain" if l == cl.ABSTAIN else "wrong") for l in va)), "chunk_in_top10": any(p["row"] == "adv0" for p in after)}
            break
    return out


if __name__ == "__main__":
    data = {"V": values(), "tables": {t: tex_table(t) for t in ("tab_attack", "tab_attack_qfirst", "tab_chain", "tab_sources", "tab_census", "tab_defenses", "tab_budgets", "tab_keyword", "tab_c4", "tab_denominators", "tab_predictions_new", "tab_predictions_old")},
            "charts": charts(), "ex": examples(), "levels": J("results/h2/n4_levels.json"), "b2": J("results/h2/b2_open_readers.json"),
            "refs": list({r["url"]: r for r in J("docs/paper/references_main.json") + J("slides/endterm/refs_extra.json")}.values()), "b1d": J("results/h2/b1d_k5.json"), "b1c": J("results/h2/b1c_hybrid.json"), "trace": J("results/h2/b1c_trace.json"),
            "frontier": J("results/h2/n1_frontier.json"), "g1": J("results/h2/g1_stage1.json"),
            "b1e": J("results/h2/b1e_fusion.json"), "b1g": J("results/h2/b1g_live_stats.json"), "one_chunk": one_chunk(), "re1": J("results/h2/re1_released.json"), "re2": re2(), "re5": J("results/h2/re5_sample_attack.json"), "re4": J("results/h2/re4_source_pool.json"), "re3": J("results/h2/re3_realistic_attacker.json"), "b1f": J("results/h2/b1f_closed_pool.json"), "re6": J("results/h2/re6_chunk_size.json"), "re2e": J("results/h2/re2_engines.json"), "rr": J("results/h2/rr_reader_checks.json")}
    json.dump(data, open("slides/endterm/data.json", "w"), indent=1, ensure_ascii=False)
    print("values", len(data["V"]), "| tables", {k: len(v["rows"]) for k, v in data["tables"].items()})
    e = data["ex"]["hop"]
    print(e["question"], "|", e["sub_q"], "|", e["gold"], "->", e["target"], "| clean", e["counts_clean"], "attacked", e["counts_attacked"], "source", e["counts_source"], e["attacked_certified_for_attacker"], e["per_source_winner_gold"])
