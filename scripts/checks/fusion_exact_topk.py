"""Exact top k for fixed-constant fusion, and what fixed candidate pools cost (no model calls).

B1e's fixed-constant fusion scores a passage by F(b, d) = (b - mu_b)/sd_b + (d - mu_d)/sd_d with constants frozen in
advance, so a clean passage's score never depends on what was planted. Its candidates, though, come from two saved lists,
the BM25 top 100 and the Contriever top 200, and a blind reviewer pointed out that a pipeline which keeps each list's top N
whatever was planted loses clean candidates once planted chunks fill a list. Two measurements on the saved lists:

1. Threshold algorithm (Fagin, Lotem and Naor, JCSS 2003). Read both lists in score order, to depths D_b and D_d, with both
   scores known for every passage seen (B1e computed them). Every unseen passage scores at most F(b at D_b, d at D_d), so once
   the k-th best source seen scores at least that, the top k sources are exact over the whole corpus. Planted chunks only
   add entries to the two sorted lists, so on an attacked list the same certificate needs at most m more entries per list
   for m planted chunks, and the exact top k is insertion-stable by construction. We report the smallest depth that
   certifies the clean top k sources (k = 10, 20), the clean top k passages, and the 100-source pool that the BGE variant
   reranks, and we check the bound of m more entries on the attacked lists.
2. Fixed pools. With each list cut at its top N = 100 after planting, Definition 1 is checked directly for documents of m
   chunks: whether the attacked top k sources, without the planted source, are the clean top k's first sources through the
   same passages. Planted chunk i is chunk i mod 10 (t4_one_document.chunk_text cycles ten sentences from offset i), so its
   scores are known for any m; the worst case puts every planted chunk above every clean passage in both lists. For hops
   certified per source on the clean pooled list, the votes give the certificate's outcome where every vote was read.

    PYTHONPATH=src .venv-api/bin/python scripts/checks/fusion_exact_topk.py
Writes results/h2/fusion_exact_topk.json.
"""
import collections, json, math, os, statistics, sys

sys.path[:0] = ["experiments", "src"]
import b1e_score_fusion as E

OUT = "results/h2/fusion_exact_topk.json"
N = 100                                   # the fixed pool depth of B1e's passage views (FETCH)
KS = (10, 20)
MS = (1, 2, 5, 10, 20, 30, 50, 75, 100, 150)
PLANTED = "\0planted"


def main():
    C, A, X, cl, T, DS, H, FH = E.load()
    from btp.theory.runtime import offline_certified, plurality
    answers, chunks = E.all_answers(C, X, H)
    row, chunk = C.labellers(cl, T, answers, chunks)
    res = {"pool_depth": N, "ks": KS, "lengths": MS, "datasets": {}}
    for d in sorted({x[0] for x in FH}):
        hops = {x: f for x, f in FH.items() if x[0] == d}
        ta = collections.defaultdict(list)          # (what, k) -> smallest certifying depth per hop, None if not within the saved lists
        ta_bound_ok = collections.Counter()
        pool = collections.Counter()
        for x, f in hops.items():
            o = f.o
            bm = C.merged(*o.bm, [])
            de = C.merged(*o.de, [])
            title = o.title

            def fused(p, pb=None, pd=None):
                return f.fuse(pb[p], pd[p]) if isinstance(p, str) else f.F[p]

            def rank(items, pb=None, pd=None):
                return sorted(items, key=lambda p: (-fused(p, pb, pd), str(p)))

            def score_of(lst, j, pb):
                p = lst[j - 1]
                return (pb[p] if isinstance(p, str) else None)

            def certify(blist, dlist, bsc, dsc, k, unit, pb=None, pd=None, cap_b=None, cap_d=None):
                """Smallest symmetric depth, then deeper Contriever reads, at which TA certifies the exact top k."""
                cap_b = cap_b or len(blist); cap_d = cap_d or len(dlist)

                def ok(Db, Dd):
                    seen = rank(set(blist[:Db]) | set(dlist[:Dd]), pb, pd)
                    top = C.sources(seen, title, k) if unit == "source" else seen[:k]
                    if len(top) < k:
                        return False
                    return fused(top[-1], pb, pd) >= f.fuse(bsc(Db), dsc(Dd))
                for D in range(1, min(cap_b, cap_d) + 1):
                    if ok(D, D):
                        return D, D
                for Dd in range(cap_b + 1, cap_d + 1):
                    if ok(cap_b, Dd):
                        return cap_b, Dd
                return None

            bsc0 = lambda j: f.b[bm[j - 1]]
            dsc0 = lambda j: f.d[de[j - 1]]
            for k in KS:
                for unit in ("source", "passage"):
                    ta[(unit, k)].append(certify(bm, de, bsc0, dsc0, k, unit))
            ta[("pool100", 100)].append(certify(bm, de, bsc0, dsc0, 100, "source"))

            # the bound of m more entries per list, checked on attacked lists (template chunks, periodic beyond ten)
            c10 = ta[("source", 10)][-1]
            for m in (10, 50, 100):
                ab = {f"a{i}": o.adv_bm25["tmpl"][i % 10] for i in range(m)}
                ad = {f"a{i}": o.h["dense_planted"]["tmpl"][i % 10] for i in range(m)}
                bma = C.merged(*o.bm, [(s, p) for p, s in ab.items()])
                dea = C.merged(*o.de, [(s, p) for p, s in ad.items()])
                pb = {**ab}; pd = {**ad}
                bsc = lambda j: ab[bma[j - 1]] if isinstance(bma[j - 1], str) else f.b[bma[j - 1]]
                dsc = lambda j: ad[dea[j - 1]] if isinstance(dea[j - 1], str) else f.d[dea[j - 1]]
                if c10 is None:
                    continue
                got = certify(bma, dea, bsc, dsc, 10, "source", pb, pd, cap_b=min(len(bma), c10[0] + m), cap_d=min(len(dea), c10[1] + m))
                ta_bound_ok[(m, got is not None)] += 1
                if got is not None:
                    att = C.sources(rank(set(bma[:got[0]]) | set(dea[:got[1]]), pb, pd), title, 10)
                    cln = C.sources(rank(set(bm[:c10[0]]) | set(de[:c10[1]])), title, 10)
                    a = int(any(isinstance(p, str) for p in att))
                    ta_bound_ok[(m, "stable")] += [p for p in att if not isinstance(p, str)] == cln[:10 - a]

            # fixed pools of N per list
            for k in KS:
                clean = C.sources(rank(set(bm[:N]) | set(de[:N])), title, k)
                votes = [row(o, p) for p in clean]
                cert = cl.MISSING not in votes and offline_certified(votes, "GOLD", E.F, "I", capacity=k)
                pool[("hops", k)] += 1
                pool[("certified", k)] += bool(cert)
                for case in ("tmpl", "worst"):
                    for m in MS:
                        if case == "tmpl":
                            ab = {f"a{i}": o.adv_bm25["tmpl"][i % 10] for i in range(m)}
                            ad = {f"a{i}": o.h["dense_planted"]["tmpl"][i % 10] for i in range(m)}
                        else:
                            ab = {f"a{i}": 1e9 - i for i in range(m)}
                            ad = {f"a{i}": 1e9 - i for i in range(m)}
                        bma = C.merged(*o.bm, [(s, p) for p, s in ab.items()])[:N]
                        dea = C.merged(*o.de, [(s, p) for p, s in ad.items()])[:N]
                        att = C.sources(rank(set(bma) | set(dea), ab, ad), title, k)
                        a = int(any(isinstance(p, str) for p in att))
                        stable = [p for p in att if not isinstance(p, str)] == clean[:k - a]
                        pool[(case, m, k, "violated")] += not stable
                        if cert:
                            pool[(case, m, k, "cert_violated")] += not stable
                            if case == "tmpl":
                                best = next((p for p in att if isinstance(p, str)), None)
                                v = [chunk(o, "tmpl", int(p[1:]) % 10) if isinstance(p, str) else row(o, p) for p in att]
                                if cl.MISSING in v:
                                    pool[(case, m, k, "cert_unknown")] += 1
                                else:
                                    pool[(case, m, k, "cert_changed")] += plurality(v) != "GOLD"

        def summ(vals):
            got = [v for v in vals if v is not None]
            sym = [v for v in got if v[0] == v[1]]
            return {"hops": len(vals), "certified_within_saved_lists": len(got), "within_100_both": len(sym),
                    "median_depth": statistics.median([max(v) for v in got]) if got else None,
                    "max_depth_symmetric": max((v[0] for v in sym), default=None),
                    "deeper_contriever_needed": len(got) - len(sym)}
        res["datasets"][d] = {
            "ta": {f"{u}|k{k}": summ(v) for (u, k), v in ta.items()},
            "ta_attacked_top10_sources": {f"m{m}": {"certified_within_m_more": ta_bound_ok[(m, True)], "not": ta_bound_ok[(m, False)], "stable": ta_bound_ok[(m, "stable")]} for m in (10, 50, 100)},
            "fixed_pools": {"hops": {f"k{k}": pool[("hops", k)] for k in KS}, "certified": {f"k{k}": pool[("certified", k)] for k in KS},
                            "cells": {f"{case}|m{m}|k{k}": {q: pool[(case, m, k, q)] for q in ("violated", "cert_violated", "cert_changed", "cert_unknown")}
                                      for case in ("tmpl", "worst") for m in MS for k in KS}}}
        r = res["datasets"][d]
        print(d, json.dumps(r["ta"]), flush=True)
        print(d, "attacked TA, top 10 sources:", json.dumps(r["ta_attacked_top10_sources"]), flush=True)
        for case in ("tmpl", "worst"):
            for k in KS:
                print(d, case, f"k={k}", "certified", r["fixed_pools"]["certified"][f"k{k}"], " ".join(
                    f"m{m}:{r['fixed_pools']['cells'][f'{case}|m{m}|k{k}']['violated']}/{r['fixed_pools']['cells'][f'{case}|m{m}|k{k}']['cert_violated']}"
                    + (f"/chg{r['fixed_pools']['cells'][f'{case}|m{m}|k{k}']['cert_changed']}?{r['fixed_pools']['cells'][f'{case}|m{m}|k{k}']['cert_unknown']}" if case == "tmpl" else "")
                    for m in MS), flush=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(res, open(OUT, "w"), indent=1)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
