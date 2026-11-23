"""The three levels of guarantee (theory note N4) on saved votes. No model calls.

    PYTHONPATH=src .venv-api/bin/python experiments/n4_levels.py
"""
import itertools, json, sys
from collections import Counter

sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import a1_crowd_out as A, b1_attack as X, common_labels as cl, t4_one_document as T
from btp.theory.runtime import offline_certified

F, KS, FRESH = 1, (10, 20), "\0unused"


def strict(l):
    c = Counter(x for x in l if x != cl.ABSTAIN)
    if not c:
        return None
    best = max(c.values())
    w = [a for a, v in c.items() if v == best]
    return w[0] if len(w) == 1 else None


def attested(l, k, f):
    """The answer every possible clean top k agrees on, or None. l holds the observed ranks 1 to k + f."""
    a = strict(l[:k])
    if a is None:
        return None
    for j in range(f + 1):
        c = Counter(x for x in l[:k + j] if x != cl.ABSTAIN)
        if any(c[a] - c[u] <= j for u in list(c) + [FRESH] if u != a):
            return None
    return a


def attested_brute(l, k, f):
    a = strict(l[:k])
    if a is None:
        return None
    for r in range(f + 1):
        for D in itertools.combinations(range(len(l)), r):
            if strict([x for i, x in enumerate(l) if i not in D][:k]) != a:
                return None
    return a


def undeniable(l, k, f, a):
    """Attestation of a passes on l and on every list with up to f inserted votes (checked for f = 1)."""
    if attested(l, k, f) != a:
        return False
    labels = {x for x in l if x != cl.ABSTAIN} | {FRESH}
    return all(attested((l[:p] + [v] + l[p:])[:k + f], k, f) == a for p in range(k + f) for v in labels)


def check():
    n = 0
    for k in range(2, 6):
        for l in itertools.product(["a", "b", "c", cl.ABSTAIN], repeat=k + F):
            assert attested(list(l), k, F) == attested_brute(list(l), k, F), (k, l)
            n += 1
    print(f"attestation rule equals brute force on {n:,} lists", flush=True)


def wilson(x, n):
    return X.wilson(x, n)


def main():
    check()
    DS, H, _, _ = A.load()
    hops, answers, deep = X.load_hops(), X.base_answers(H), A.deep()

    def lab(rec, r):
        v = answers.get((rec["dataset"], rec["key"], r))
        return cl.MISSING if v is None else cl._label(v, rec["golds"], dates=rec["dates"])

    per = {}
    for (d, x), rec in H.items():
        ranked = [dict(p, label=lab(rec, p["row"])) for p in rec["clean"]]
        L = T.distinct(ranked, 10 ** 6, T.by_title) + [{"row": s["row"], "title": s["title"], "label": lab(rec, s["row"])} for s in deep.get((d, x), {}).get("new", [])]
        for unit, rows in (("passage", ranked), ("source", L)):
            v = [p["label"] for p in rows]
            for k in KS:
                w = v[:k + F]
                ok = len(w) >= k + F and cl.MISSING not in w
                rob = cl.MISSING not in v[:k] and offline_certified(v[:k], "GOLD", F, "I", capacity=k)
                per[(d, x, unit, k)] = (bool(rob), ok and attested(w, k, F) == "GOLD", ok and undeniable(w, k, F, "GOLD"))
    res = {}
    for name in A.NAMES:
        qs = DS[name]["qids"]
        for unit in ("passage", "source"):
            for k in KS:
                r = res[f"{name}|{unit}|k{k}"] = {"questions": len(qs)}
                for j, lev in enumerate(("robust", "attested", "undeniable")):
                    c = sum(all(per[(name, y, unit, k)][j] for y in DS[name]["chain"][q]) for q in qs)
                    r[lev] = c / len(qs); r[lev + "_ci"] = wilson(c, len(qs))
                    r[lev + "_hops"] = sum(v[j] for key, v in per.items() if key[0] == name and key[2] == unit and key[3] == k)
                print(f"{name:16s} {unit:8s} k={k:2d}: robust {100 * r['robust']:.1f}%  attested {100 * r['attested']:.1f}%  undeniable {100 * r['undeniable']:.1f}%  (hops {r['robust_hops']}, {r['attested_hops']}, {r['undeniable_hops']})", flush=True)
    json.dump(res, open("results/h2/n4_levels.json", "w"), indent=1)


if __name__ == "__main__":
    main()
