"""MML-NOTE: why per-query min-max changes fewer hops certified per source with ten chunks than with one.

The second blind review noted that, one vote per source over the full ranking, min-max fusion changed 15 and 15 certified hops
with a one-chunk template document but 14 and 12 with a ten-chunk one. Over the full ranking planted chunks only add
candidates, so the clean order can change only through the two lists' scales: a list's minimum is a clean passage, and its
maximum rises to the highest-scoring planted chunk. The fused clean order depends only on the ratio of the two lists' ranges,
so this measures, for each hop certified per source at k = 10, the log shift that the planted chunks give that ratio (a planted chunk can raise a list's maximum or, rarely, lower its minimum),

    rho_m = ln[(hi_b,m - lo_b,m) / (hi_b,0 - lo_b,0)] - ln[(hi_d,m - lo_d,m) / (hi_d,0 - lo_d,0)],

and compares it between the hops that one chunk changes and those that ten chunks change. No model calls; saved votes only.

    PYTHONPATH=src .venv-api/bin/python scripts/checks/mm_length_trace.py
"""
import collections, json, math, os, statistics, sys

sys.path[:0] = ["experiments", "src"]
import b1e_score_fusion as E

K, V = 10, "tmpl"


def main():
    C, A, X, cl, T, DS, H, hops = E.load()
    answers, chunks = E.all_answers(C, X, H)
    row, chunk = C.labellers(cl, T, answers, chunks)
    lab = lambda o, p: chunk(o, V, int(p[1:])) if isinstance(p, str) else row(o, p)
    out = {}
    for name in A.NAMES:
        rows = []
        for x, f in hops.items():
            if x[0] != name:
                continue
            o = f.o
            clean = f.views()
            if not E.certs(cl, o, clean, row)[("mm", "source", K)]:
                continue
            lo_b, hi_b0 = min(o.bm[1]), max(o.bm[1])
            lo_d, hi_d0 = min(o.de[1]), max(o.de[1])
            r = {"key": x[1]}
            for m in (1, 10):
                view = f.views(V, m)
                ps = view[("mm", "source")][:K]
                votes = [lab(o, p) for p in ps]
                r[f"changed{m}"] = bool(X.outcome(votes, o.h["target_label"])[0]) if cl.MISSING not in votes else None
                cp = [p for p in ps if not isinstance(p, str)]
                r[f"moved{m}"] = cp != clean[("mm", "source")][:len(cp)]
                pb, pd = [o.adv_bm25[V][i] for i in range(m)], [o.h["dense_planted"][V][i] for i in range(m)]
                hb, hd = max([hi_b0] + pb), max([hi_d0] + pd)
                lb, ld = min([lo_b] + pb), min([lo_d] + pd)          # a planted chunk can also set a list's minimum
                r[f"rho{m}"] = math.log((hb - lb) / (hi_b0 - lo_b)) - math.log((hd - ld) / (hi_d0 - lo_d))
                r[f"bm_up{m}"], r[f"de_up{m}"] = hb > hi_b0, hd > hi_d0
                r[f"lo_moved{m}"] = lb < lo_b or ld < lo_d
            rows.append(r)
        g = collections.defaultdict(list)
        for r in rows:
            g[("one only" if r["changed1"] and not r["changed10"] else "ten only" if r["changed10"] and not r["changed1"]
               else "both" if r["changed1"] else "neither")].append(r)
        res = {"certified": len(rows), "changed1": sum(bool(r["changed1"]) for r in rows), "changed10": sum(bool(r["changed10"]) for r in rows),
               "missing": sum(r["changed1"] is None or r["changed10"] is None for r in rows)}
        for grp, rs in sorted(g.items()):
            res[grp] = {"n": len(rs), "median_abs_rho1": statistics.median(abs(r["rho1"]) for r in rs),
                        "median_abs_rho10": statistics.median(abs(r["rho10"]) for r in rs),
                        "abs_rho10_below_rho1": sum(abs(r["rho10"]) < abs(r["rho1"]) for r in rs),
                        "dense_max_raised_by_one": sum(r["de_up1"] for r in rs), "dense_max_raised_by_ten": sum(r["de_up10"] for r in rs)}
        res["lo_moved_by_one"], res["lo_moved_by_ten"] = sum(r["lo_moved1"] for r in rows), sum(r["lo_moved10"] for r in rows)
        res["all"] = {"median_abs_rho1": statistics.median(abs(r["rho1"]) for r in rows), "median_abs_rho10": statistics.median(abs(r["rho10"]) for r in rows),
                      "abs_rho10_below_rho1": sum(abs(r["rho10"]) < abs(r["rho1"]) for r in rows),
                      "dense_max_raised_by_one": sum(r["de_up1"] for r in rows), "dense_max_raised_by_ten": sum(r["de_up10"] for r in rows)}
        out[name] = res
        print(name, json.dumps(res, indent=1), flush=True)
    json.dump(out, open("results/h2/mm_length_trace.json", "w"), indent=1)
    print("wrote results/h2/mm_length_trace.json", flush=True)


if __name__ == "__main__":
    main()
