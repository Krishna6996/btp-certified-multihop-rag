"""The exact certification frontier (theory note N1) on real retrieved lists. Saved reads only, no model calls.

For a clean list c of k votes with one vote per source, let P = c[:k - f]. Under injection, some neutral rule (one with no
prior about which answer is right, and free to use rank) certifies t at c if and only if every renaming m that moves t has
LCS(P, m(P)) < |P| - f. So this file measures the most that ANY prior-free aggregator could certify from each retrieved list,
next to what plain plurality certifies and the simpler evidence floor (N2), N_t(P) >= f + 1.

N1F-EXT adds B1e's three fusion pipelines (fixed constants, fixed constants + BGE, per-query min-max), labelled with B1e's
extra reads. The 24 earlier cells are recomputed with the earlier labels and must equal the saved file, or nothing is written.

    PYTHONPATH=src .venv-api/bin/python experiments/n1_frontier.py
"""
import collections, importlib.util, itertools, json, os, sys

sys.path.insert(0, "experiments")
import b1c_hybrid as C

A, X, cl, T = C.repo()
from btp.theory.runtime import offline_certified

F, KS = 1, (10, 20)
RETS = (("bm25", "BM25", True), ("dense", "Contriever", True), ("minilm", "Contriever + MiniLM", True), ("dbge", "Contriever + BGE", True),
        ("rrf", "Hybrid (RRF)", False), ("bge", "Hybrid + BGE", False),        # last field: the ranking keeps clean passages in order
        ("sf", "Fixed fusion", True), ("sf_bge", "Fixed fusion + BGE", True), ("mm", "Per-query min-max", False))
FUSION = ("sf", "sf_bge", "mm")                                                  # added in N1F-EXT, from B1e's views


def can_move(P, f, t, bot):
    """Is there a renaming m with m(t) != t and LCS(P, m(P)) >= |P| - f? Delete f positions from each copy and align the rest."""
    idx = range(len(P))
    for D in itertools.combinations(idx, f):
        a_pos = [i for i in idx if i not in D]
        for E in itertools.combinations(idx, f):
            b_pos = [i for i in idx if i not in E]
            fwd, back, ok = {}, {}, True
            for a, b in zip(a_pos, b_pos):
                src, dst = P[b], P[a]                  # the alignment needs m(P[b]) = P[a]
                if (src == bot) != (dst == bot):
                    ok = False; break
                if src == bot:
                    continue
                if fwd.setdefault(src, dst) != dst or back.setdefault(dst, src) != src:
                    ok = False; break
            if ok and fwd.get(t) != t:                 # t is moved, or is free to go to an unused label
                return True
    return False


def check():
    spec = importlib.util.spec_from_file_location("verify_theory", os.path.join("scripts", "verify_theory.py"))
    V = importlib.util.module_from_spec(spec); spec.loader.exec_module(V)
    n = 0
    for f in (1, 2):
        for k in range(2 * f, 7):
            for used in (["a", "b"], ["a", "b", "c"]):
                if len(used) == 3 and k > 5:
                    continue
                ms = V.renamings_moving("a", used + ["w", "x"][:2])
                for c in itertools.product(used + [V.BOT], repeat=k):
                    P = c[:k - f]
                    truth = all(V.lcs(P, V.apply(m, P)) < len(P) - f for m in ms)
                    assert truth == (not can_move(list(P), f, "a", V.BOT)), (f, k, c)
                    n += 1
    print(f"alignment test equals the brute-force N1 condition on {n:,} lists", flush=True)


def judge(lists, k):
    """Plurality, evidence floor and exact frontier, each required on every list a pipeline can present."""
    plu, flo, fro = True, True, True
    for v in lists:
        if len(v) < k or cl.MISSING in v[:k]:
            return False, False, False
        c = v[:k]; P = c[:k - F]
        plu = plu and bool(offline_certified(c, "GOLD", F, "I", capacity=k))
        flo = flo and P.count("GOLD") >= F + 1
        fro = fro and not can_move(P, F, "GOLD", cl.ABSTAIN)
    assert not plu or fro, "plurality certified a list outside the frontier"
    assert not fro or flo, "the frontier exceeded the evidence floor"
    return plu, flo, fro


def main():
    check()
    import b1e_score_fusion as E
    _, _, _, _, _, DS, H, fused = E.load()
    hops = {x: f.o for x, f in fused.items()}
    deep = A.deep()
    answers, chunks = C.all_answers(X, H)
    row, _ = C.labellers(cl, T, answers, chunks)
    answers_e, chunks_e = E.all_answers(C, X, H)          # B1e's extra reads, for passages only the fused lists reach
    row_e, _ = C.labellers(cl, T, answers_e, chunks_e)
    per, unread = {}, collections.Counter()
    for x, o in hops.items():
        rec, h = H[x], o.h
        lab = lambda _h, r: row(o, r)
        ranked = [dict(p, label=row(o, p["row"])) for p in rec["clean"]]
        L = T.distinct(ranked, 10 ** 6, T.by_title) + [{"row": s["row"], "title": s["title"], "label": row(o, s["row"])} for s in deep.get(x, {}).get("new", [])]
        clean, ce, pool_src = X.clean_view(h, lambda r: o.titles[r], lab)
        rr = h["rerank"]
        src = sorted(pool_src, key=lambda p: -ce[p["row"]])
        last = rr["first_sources"][-1] if len(rr["first_sources"]) == X.POOL else None
        view = o.views()
        lv = lambda key: [row(o, p) for p in view[key]]
        lists = {"bm25": [[p["label"] for p in L]], "dense": [[p["label"] for p in X.distinct(clean, max(KS))]],
                 "minilm": [[p["label"] for p in src[:max(KS)]], [p["label"] for p in src if p["row"] != last][:max(KS)]],
                 "dbge": [lv(("dbge", "source")), lv(("dbge", "source_without_last"))], "rrf": [lv(("rrf", "source"))],
                 "bge": [lv(("bge", "source")), lv(("bge", "source_without_last"))]}
        fv = fused[x].views()
        le = lambda key: [row_e(o, p) for p in fv[key]]
        lists.update({"sf": [le(("sf", "source"))], "sf_bge": [le(("sf_bge", "source")), le(("sf_bge", "source_without_last"))], "mm": [le(("mm", "source"))]})
        for r, ls in lists.items():
            for k in KS:
                per[(x[0], x[1], r, k)] = judge(ls, k)
                unread[(x[0], r, k)] += any(len(v) < k or cl.MISSING in v[:k] for v in ls)
    res = {}
    print(f"{'dataset':16s} {'retriever':21s} {'k':>2s} {'plurality':>10s} {'frontier':>9s} {'floor':>7s}  plurality share of frontier   (hops)")
    for name in A.NAMES:
        qs, keys = DS[name]["qids"], [y for (d, y) in hops if d == name]
        for r, lab_, stable in RETS:
            for k in KS:
                both = lambda j: sum(all(per[(name, y, r, k)][j] for y in DS[name]["chain"][q]) for q in qs) / len(qs)
                hop = lambda j: sum(per[(name, y, r, k)][j] for y in keys)
                z = res[f"{name}|{r}|k{k}"] = {"retriever": lab_, "keeps_order": stable, "questions": len(qs), "plurality_q": both(0), "floor_q": both(1), "frontier_q": both(2), "plurality_h": hop(0), "floor_h": hop(1), "frontier_h": hop(2)}
                print(f"{name:16s} {lab_:21s} {k:2d} {100 * z['plurality_q']:9.1f}% {100 * z['frontier_q']:8.1f}% {100 * z['floor_q']:6.1f}%  {100 * z['plurality_q'] / max(1e-9, z['frontier_q']):6.1f}%   ({z['plurality_h']}, {z['frontier_h']}, {z['floor_h']})", flush=True)
    old = json.load(open("results/h2/n1_frontier.json"))
    changed = [key for key in old if old[key] != res.get(key)]
    if changed:
        sys.exit(f"earlier cells changed, nothing written: {changed}")
    print(f"the {len(old)} earlier cells are unchanged", flush=True)
    print("hops whose list holds an unread passage, by pipeline and depth:", {f"{d}|{r}|k{k}": n for (d, r, k), n in sorted(unread.items()) if n}, flush=True)
    json.dump(res, open("results/h2/n1_frontier.json", "w"), indent=1)


if __name__ == "__main__":
    main()
