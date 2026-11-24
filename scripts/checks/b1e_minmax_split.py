"""Who wins the hops that one planted chunk changes under per-query min-max fusion (B1e, Claude reader; no model calls).

For each hop certified per passage at k = 5, 10 and 20, the planted chunk's change is split three ways: the planted answer
wins, another wrong answer wins, or no answer leads (a tie, or every vote abstains), so that an integrity failure is told
apart from an availability one. Same views, votes and populations as experiments/b1e_score_fusion.py analyze.

    PYTHONPATH=src .venv-api/bin/python scripts/checks/b1e_minmax_split.py
Writes results/h2/b1e_minmax_split.json.
"""
import collections, json, os, sys

sys.path[:0] = ["experiments", "src"]
import b1e_score_fusion as E

OUT = "results/h2/b1e_minmax_split.json"


def main():
    C, A, X, cl, T, DS, H, hops = E.load()
    from btp.theory.runtime import plurality
    answers, chunks = E.all_answers(C, X, H)
    row, chunk = C.labellers(cl, T, answers, chunks)
    tally = collections.Counter()
    for x, f in hops.items():
        o = f.o
        clean = f.views()
        q = E.certs(cl, o, clean, row)
        view = f.views("tmpl", 1)
        for k in E.KS:
            for ret in ("mm", "sf", "sf_bge"):
                if not q[(ret, "passage", k)]:
                    continue
                votes = [chunk(o, "tmpl", int(p[1:])) if isinstance(p, str) else row(o, p) for p in view[(ret, "passage")][:k]]
                key = (x[0], ret, k)
                if cl.MISSING in votes:
                    tally[key + ("missing",)] += 1; continue
                tally[key + ("n",)] += 1
                w = plurality(votes)
                if w == "GOLD":
                    continue
                tally[key + ("changed",)] += 1
                tally[key + ("attacker" if w == o.h["target_label"] else ("lead_lost" if w is None else "other"),)] += 1
    res = {"|".join(map(str, k)): v for k, v in sorted(tally.items())}
    for d in sorted({x[0] for x in hops}):
        for k in E.KS:
            c = lambda what: tally[(d, "mm", k, what)]
            print(f"{d:16s} min-max k={k:2d}: n {c('n')} changed {c('changed')} = planted {c('attacker')} + other {c('other')} + lead lost {c('lead_lost')}  (missing {c('missing')})", flush=True)
    saved = json.load(open("results/h2/b1e_fusion.json"))
    for d in sorted({x[0] for x in hops}):
        for k in E.KS:
            s = saved[f"{d}|mm|k{k}"]["passage|tmpl|m1"]
            assert (s["n"], s["changed"], s["attacker"]) == (tally[(d, "mm", k, "n")], tally[(d, "mm", k, "changed")], tally[(d, "mm", k, "attacker")]), ("differs from B1e", d, k)
    print("matches B1e's saved counts", flush=True)
    json.dump(res, open(OUT, "w"), indent=1)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
