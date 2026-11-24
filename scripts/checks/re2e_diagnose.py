"""Descriptive checks on RE2E's engine outputs (no model calls, nothing registered).

1. OpenSearch's z_score against two implementations: the textbook z-score of RE2, and one that follows the engine's
   documented behaviour as read off its own scores (sample standard deviation, scores at or below the list's mean floored
   at 0.001, a missing score counted as 0, arithmetic mean of the two lists). Agreement uses re2_engines.agree.
2. The five min_max lists that our implementation does not reproduce, and whether OpenSearch's floor of 0.001 for a
   list's minimum explains them.
3. Live statistics under BM25 alone: of the hops whose order of old passages changes, on how many does the set of old
   passages in the top k change (which moves votes), against only their order (which moves no vote under plurality).
4. Clipping mode: whether each hop that clipping makes unstable at k lost a clean fused top-k passage's subquery score
   (the fixed-pool channel) or only saw its BM25 scores move (the live-statistics channel).

    python3 scripts/checks/re2e_diagnose.py
Writes results/h2/re2e_diagnose.json.
"""
import collections, json, os, sys

sys.path[:0] = ["experiments"]
import re2_engines as E

OUT = "results/h2/re2e_diagnose.json"
FLOOR = 0.001


def rows(kind):
    lines = [json.loads(l) for l in open(f"{E.OUT}/{kind}.jsonl")]
    return lines[0]["meta"], [r for r in lines[1:] if r["restored"]]


def z_engine(bm, de):
    """OpenSearch z_score as read off its returned scores."""
    def norm(L):
        v = [x[1] for x in L]
        n = len(v)
        m = sum(v) / n
        sd = (sum((x - m) ** 2 for x in v) / (n - 1)) ** 0.5 if n > 1 else 0.0
        return {x[0]: max((x[1] - m) / sd, FLOOR) if sd else 1.0 for x in L}
    zb, zd = norm(bm), norm(de)
    s = {p: (zb.get(p, 0.0) + zd.get(p, 0.0)) / 2 for p in set(zb) | set(zd)}
    return sorted(s, key=lambda p: (-s[p], str(p)))


def mm_engine(bm, de):
    """min_max with the engine's floor: a list's minimum scores 0.001, not 0."""
    def norm(L):
        v = [x[1] for x in L]
        lo, hi = min(v), max(v)
        return {x[0]: (((x[1] - lo) / (hi - lo)) or FLOOR) if hi > lo else 1.0 for x in L}
    nb, nd = norm(bm), norm(de)
    s = {p: (nb.get(p, 0.0) + nd.get(p, 0.0)) / 2 for p in set(nb) | set(nd)}
    return sorted(s, key=lambda p: (-s[p], str(p)))


def main():
    res = {}
    meta, R = rows("opensearch")
    res["per_dataset"] = {k: dict(collections.Counter(r["d"] for r in rows(k)[1])) for k in ("opensearch", "elasticsearch")}
    res["encode_check"] = json.load(open(f"{E.OUT}/encode_check.json"))      # runs/ is not in the repository; keep the registered check here
    # 1 and 2: agreement with the engine's fused lists, before and after insertion
    agree = collections.Counter()
    bad_mm = []
    for r in R:
        for when in ("before", "after"):
            w = r[when]
            for k in E.KS:
                agree[f"z_textbook|k{k}"] += E.agree(w["z"], E.ours("z", w["bm25"], w["dense"], meta["bounds"]), k)
                agree[f"z_engine|k{k}"] += E.agree(w["z"], z_engine(w["bm25"], w["dense"]), k)
                agree[f"mm_ours|k{k}"] += E.agree(w["mm"], E.ours("mm", w["bm25"], w["dense"], meta["bounds"]), k)
                agree[f"mm_floor|k{k}"] += E.agree(w["mm"], mm_engine(w["bm25"], w["dense"]), k)
            if not E.agree(w["mm"], E.ours("mm", w["bm25"], w["dense"], meta["bounds"]), 10):
                bad_mm.append({"key": r["key"], "when": when, "floor_fixes_it": E.agree(w["mm"], mm_engine(w["bm25"], w["dense"]), 10)})
    agree["lists"] = 2 * len(R)
    res["agreement"] = dict(agree)
    res["mm_disagreements_k10"] = bad_mm
    # 3: live statistics, set against order, and how far the old scores move
    for kind in ("opensearch", "elasticsearch"):
        _, RR = rows(kind)
        big, dense_moved = [], 0
        for r in RR:
            b, a = dict((x[0], x[1]) for x in r["before"]["bm25"]), dict((x[0], x[1]) for x in r["after"]["bm25"])
            big.append(max(abs(a[p] - b[p]) / b[p] for p in b if p in a))
            db, da = dict((x[0], x[1]) for x in r["before"]["dense"]), dict((x[0], x[1]) for x in r["after"]["dense"])
            dense_moved += any(abs(da[p] - db[p]) > 1e-6 for p in db if p in da)
        big.sort()
        res[f"live_scores|{kind}"] = {"n": len(RR), "bm25_scores_moved": sum(x > 1e-6 for x in big), "largest_relative_median": big[len(big) // 2],
                                      "largest_relative_max": big[-1], "dense_scores_moved": dense_moved}
        c = collections.Counter()
        for r in RR:
            b, a = r["before"]["bm25"], r["after"]["bm25"]
            for k in E.KS:
                if E.stable(b, a, k):
                    continue
                c[f"unstable_k{k}"] += 1
                A = [x[0] for x in a[:k] if x[0] != E.PLANTED]
                if set(A) != {x[0] for x in b[:len(A)]}:
                    c[f"set_changed_k{k}"] += 1
        c["n"] = len(RR)
        res[f"live_statistics|{kind}"] = dict(c)
    # 4: clipping mode, by channel. The counterfactual keeps every clean score as it was before insertion (frozen
    # statistics) and applies only the fixed pools: where the planted chunk enters a list's top 100, that list's 100th
    # clean entry leaves it. Under fixed bounds nothing else can move a clean passage, so a hop unstable in the
    # counterfactual is the pool channel alone, and a hop unstable only in the engine is the live statistics.
    def pool_only(b, a):
        out = {}
        for s in ("bm25", "dense"):
            L = list(b[s])
            hit = [x for x in a[s] if x[0] == E.PLANTED]
            if hit:
                L = sorted(L[:-1] + hit, key=lambda x: -x[1])
            out[s] = L
        return E.ours("clip", out["bm25"], out["dense"], meta["bounds"])
    c = collections.Counter()
    for r in R:
        b, a = r["before"], r["after"]
        cf = pool_only(b, a)
        clean = E.ours("clip", b["bm25"], b["dense"], meta["bounds"])
        for k in E.KS:
            eng = not E.stable(b["clip"], a["clip"], k)
            pool = not E.stable([[p] for p in clean], [[p] for p in cf], k)
            c[f"unstable_k{k}"] += eng
            c[f"pool_only_unstable_k{k}"] += pool
            c[f"both_k{k}"] += eng and pool
            c[f"engine_only_k{k}"] += eng and not pool
            c[f"pool_only_but_engine_stable_k{k}"] += pool and not eng
    c["n"] = len(R)
    res["clip_channels"] = dict(c)
    # 5: collapsed by title: does the set of old sources in the top 10 change, or only their order?
    for kind, names in (("opensearch", ("bm25_collapse", "mm_collapse")), ("elasticsearch", ("bm25_collapse",))):
        _, RR = rows(kind)
        for n in names:
            c = collections.Counter()
            for r in RR:
                bs = [x[2] for x in r["before"][n]]
                as_ = [x[2] for x in r["after"][n][:10] if x[0] != E.PLANTED]
                c["order_changed"] += as_ != bs[:len(as_)]
                c["set_changed"] += set(as_) != set(bs[:len(as_)])
            c["n"] = len(RR)
            res[f"collapse|{kind}|{n}"] = dict(c)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(res, open(OUT, "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
