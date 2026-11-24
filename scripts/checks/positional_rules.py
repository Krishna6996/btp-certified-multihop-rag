"""How much of the room between plurality and the exact limit one fixed rank-weighted rule captures (no model calls).

Theorem 2's limit is per list: the certifying rule may depend on the clean list. A blind reviewer asked what a single rule,
fixed in advance and used on every list, certifies. Positional rules are neutral and use rank: answer a scores the sum of
w_i over the ranks i (1 to k) that vote for a, abstentions score nothing, and the output is the strict leader. A rule
certifies t at a clean list c (one vote per source) when t strictly leads on c and on every list one inserted source can
make: any rank j from 1 to k, voting for any answer in c, a new answer, or abstaining, with the source at rank k pushed out.

Weights: plurality (all 1), harmonic (1/i), linear (k - i + 1), and geometric decay exp(-lambda (i - 1)) for several
lambda. The geometric rate is chosen on one dataset and reported on the other, so the choice is not fitted to the data it
is scored on. Lists, labels and pipelines are N1F's (experiments/n1_frontier.py), at f = 1, k = 10 and 20.

    PYTHONPATH=src .venv-api/bin/python scripts/checks/positional_rules.py
Writes results/h2/positional_rules.json.
"""
import collections, json, math, os, sys

sys.path[:0] = ["experiments", "src"]
import n1_frontier as N

A, X, cl, T, C = N.A, N.X, N.cl, N.T, N.C
OUT = "results/h2/positional_rules.json"
KS = (10, 20)
LAMBDAS = (0.0001, 0.001, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 1.0)
FRESH = "\x00fresh"


def weights(rule, k):
    if rule == "plurality":
        return [1.0] * k
    if rule == "harmonic":
        return [1.0 / i for i in range(1, k + 1)]
    if rule == "linear":
        return [float(k - i + 1) for i in range(1, k + 1)]
    lam = float(rule.split(":")[1])
    return [math.exp(-lam * (i - 1)) for i in range(1, k + 1)]


def leads(v, w, t):
    s = collections.defaultdict(float)
    for x, wi in zip(v, w):
        if x is not cl.ABSTAIN:
            s[x] += wi
    best = s.get(t, 0.0)
    return best > 0 and all(best > sc + 1e-12 for a, sc in s.items() if a != t)


def certifies(c, w, t, k):
    if len(c) < k or cl.MISSING in c[:k]:
        return False
    c = c[:k]
    if not leads(c, w, t):
        return False
    labels = {x for x in c if x is not cl.ABSTAIN and x != t} | {FRESH, cl.ABSTAIN}
    for j in range(k):
        for x in labels:
            if not leads(c[:j] + [x] + c[j:k - 1], w, t):
                return False
    return True


def main():
    import b1e_score_fusion as E
    _, _, _, _, _, DS, H, fused = E.load()
    hops = {x: f.o for x, f in fused.items()}
    deep = A.deep()
    answers, chunks = C.all_answers(X, H)
    row, _ = C.labellers(cl, T, answers, chunks)
    answers_e, chunks_e = E.all_answers(C, X, H)
    row_e, _ = C.labellers(cl, T, answers_e, chunks_e)
    rules = ["plurality", "harmonic", "linear"] + [f"geo:{l}" for l in LAMBDAS]
    per = {}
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
                lim = N.judge(ls, k)
                per[(x[0], x[1], r, k, "limit")] = lim[2]
                for rule in rules:
                    w = weights(rule, k)
                    per[(x[0], x[1], r, k, rule)] = all(certifies(list(v), w, "GOLD", k) for v in ls)
                assert per[(x[0], x[1], r, k, "plurality")] == lim[0], ("plurality by brute force differs from the certificate", x, r, k)
                assert not any(per[(x[0], x[1], r, k, rule)] and not lim[2] for rule in rules), ("a fixed rule certified outside the limit", x, r, k)
    res = {}
    for name in A.NAMES:
        qs = DS[name]["qids"]
        q = lambda r, k, rule: sum(all(per[(name, y, r, k, rule)] for y in DS[name]["chain"][qq]) for qq in qs)
        for r, lab_, stable in N.RETS:
            for k in KS:
                res[f"{name}|{r}|k{k}"] = {rule: q(r, k, rule) for rule in rules + ["limit"]}
    # choose the geometric rate on one dataset (summed over pipelines and depths), report it on the other
    pick = {}
    for name in A.NAMES:
        tot = {l: sum(res[f"{name}|{r}|k{k}"][f"geo:{l}"] for r, _, _ in N.RETS for k in KS) for l in LAMBDAS}
        pick[name] = max(LAMBDAS, key=lambda l: (tot[l], -l))
    other = {A.NAMES[0]: A.NAMES[1], A.NAMES[1]: A.NAMES[0]}
    for name in A.NAMES:
        lam = pick[other[name]]
        for r, lab_, stable in N.RETS:
            for k in KS:
                c = res[f"{name}|{r}|k{k}"]
                c["geo_chosen_on_other"] = c[f"geo:{lam}"]; c["lambda_chosen_on_other"] = lam
                best = max(rules, key=lambda u: c[u])
                print(f"{name:16s} {lab_:21s} k={k:2d} questions: plurality {c['plurality']:3d}  geo({lam}) {c['geo_chosen_on_other']:3d}  "
                      f"harmonic {c['harmonic']:3d}  linear {c['linear']:3d}  best {best} {c[best]:3d}  limit {c['limit']:3d}", flush=True)
    res["_lambda_chosen_on"] = pick
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(res, open(OUT, "w"), indent=1)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
