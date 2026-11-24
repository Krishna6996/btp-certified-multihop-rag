"""Fixed-constant fusion with constants fitted on the other dataset (no model calls).

B1e fitted mu and sigma for BM25 and Contriever once, from every clean candidate of the 1,200 evaluation hops, with no
labels. A blind reviewer asked whether retrieval quality holds with constants fitted on held-out queries. Since
F(p) = (b - mu_b)/sigma_b + (d - mu_d)/sigma_d, the ranking depends only on the ratio sigma_b/sigma_d, the weight of the
Contriever score relative to the BM25 score. This refits the constants on one dataset's candidates, ranks the other
dataset's hops with them, and reports how many top-10 lists change and the share of hops with an answer-bearing passage
in the top 10 (Found), where every top-10 passage has a saved label.

    PYTHONPATH=src .venv-api/bin/python scripts/checks/fusion_crossfit.py
Writes results/h2/fusion_crossfit.json.
"""
import json, os, sys

sys.path[:0] = ["experiments", "src"]
import b1e_score_fusion as E

OUT = "results/h2/fusion_crossfit.json"


def ms(v):
    m = sum(v) / len(v)
    return m, (sum((y - m) ** 2 for y in v) / len(v)) ** 0.5


def main():
    C, A, X, cl, T, DS, H, FH = E.load()
    answers, chunks = E.all_answers(C, X, H)
    row, _ = C.labellers(cl, T, answers, chunks)
    names = sorted({x[0] for x in FH})
    fit = {}
    for n in names:
        bs, ds = [], []
        for x, f in FH.items():
            if x[0] == n:
                bs += list(f.b.values()); ds += list(f.d.values())
        (mb, sb), (md, sd) = ms(bs), ms(ds)
        fit[n] = {"mu_b": mb, "sd_b": sb, "mu_d": md, "sd_d": sd, "ratio": sb / sd, "pairs": len(bs)}
    glob = json.load(open(E.CONST))
    res = {"fit": fit, "pooled_ratio": glob["sd_b"] / glob["sd_d"], "datasets": {}}
    for n in names:
        other = [m for m in names if m != n][0]
        c = fit[other]
        moved = found0 = found1 = known = 0
        hops = [(x, f) for x, f in FH.items() if x[0] == n]
        for x, f in hops:
            pool = set(C.merged(*f.o.bm, [])[:E.FETCH]) | set(C.merged(*f.o.de, [])[:E.FETCH])       # the passage view's candidates, as in Table 2
            rank = lambda cst: sorted(pool, key=lambda p: (-((f.b[p] - cst["mu_b"]) / cst["sd_b"] + (f.d[p] - cst["mu_d"]) / cst["sd_d"]), str(p)))[:10]
            t0, t1 = rank(glob), rank(c)
            moved += t0 != t1
            l0, l1 = [row(f.o, p) for p in t0], [row(f.o, p) for p in t1]
            if cl.MISSING in l0 or cl.MISSING in l1:
                continue
            known += 1
            found0 += "GOLD" in l0; found1 += "GOLD" in l1
        res["datasets"][n] = {"hops": len(hops), "top10_changed": moved, "labelled": known,
                              "found_pooled_constants": found0 / known, "found_other_dataset_constants": found1 / known}
        print(f"{n}: constants from {other} (sigma_b/sigma_d {c['ratio']:.2f}, pooled {res['pooled_ratio']:.2f}): top 10 changed on {moved} of {len(hops)} hops; "
              f"Found {100 * found0 / known:.1f}% with the pooled constants and {100 * found1 / known:.1f}% with the other dataset's, on {known} hops with every vote read", flush=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(res, open(OUT, "w"), indent=1)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
