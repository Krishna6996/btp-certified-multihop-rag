"""Tier 0.6: combining the two routes, on both datasets, with the injection condition (no API calls).

Same exhaustive single-passage enumeration as n11 (f = 1), now on MuSiQue and
2WikiMultihopQA through the shared loader, plus the injection analogue of the
fallback condition, checked against the enumeration:

  route 1 is checked (W - U > 2f), route 2 answers with its plurality if route 1
  does not pass. The output is gold under every injection of <= f passages if
    (i)  route 1 is SAFE: on each of its lists, margin over the top k - f > 3f; or
    (ii) route 1 can never pass wrongly: on each of its lists, for every wrong b
         and every f' in 0..f, lead of b over the top k - f' is <= 2f - f';
         and route 2 is certified: on each of its lists, margin over top k - f > f.
  Model M (from N11): (i) margin > 4f; (ii) no wrong strict leader and margin > 2f.

    PYTHONPATH=src .venv-api/bin/python experiments/t06_cascade_both.py
"""
import collections, itertools, json, sys
sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import common_labels as cl
from btp.theory.runtime import offline_certified, ABSTAIN

F_ = 1; FRESH = "\x00FRESH"


def vote(labels):
    c = collections.Counter(l for l in labels if l is not ABSTAIN)
    if not c: return None, False
    top = c.most_common(2) + [(None, 0)]
    return top[0][0], top[0][1] - top[1][1] > 2 * F_


def winner(labels):
    c = collections.Counter(l for l in labels if l is not ABSTAIN)
    if not c: return None
    t = c.most_common(2)
    return "TIE" if len(t) > 1 and t[0][1] == t[1][1] else t[0][0]


def route(name, L, checked):
    keys = ["W"] if name == "W" else ["h1", "h2"]
    for i, key in enumerate(keys):
        if checked:
            w, ok = vote(L[key])
            if not ok: return None
        else:
            w = winner(L[key])
            if w is None: return None
        if w != "GOLD": return "WRONG"            # a wrong bridge leads hop 2 to a different question
    return "GOLD"


def fallback(order, L):
    out = route(order[0], L, True)
    return out if out is not None else route(order[1], L, False)


def attacks_M(lists):
    yield {n: [l for _, l in pl] for n, pl in lists.items()}
    where = collections.defaultdict(list)
    for n, pl in lists.items():
        for i, (row, _) in enumerate(pl): where[row].append((n, i))
    for row, spots in where.items():
        opts = [[(n, i, l) for l in ({x for _, x in lists[n]} | {"GOLD", FRESH, ABSTAIN})] for n, i in spots]
        for combo in itertools.product(*opts):
            L = {n: [l for _, l in pl] for n, pl in lists.items()}
            for n, i, l in combo: L[n][i] = l
            yield L


def attacks_I(lists):
    yield {n: [l for _, l in pl] for n, pl in lists.items()}
    names = list(lists)
    for r in range(1, len(names) + 1):
        for S in itertools.combinations(names, r):
            opts = [[(n, l) for l in ({x for _, x in lists[n]} | {"GOLD", FRESH, ABSTAIN})] for n in S]
            for combo in itertools.product(*opts):
                L = {n: [l for _, l in pl] for n, pl in lists.items()}
                for n, l in combo: L[n] = [l] + L[n][:-1] if L[n] else [l]
                yield L


def counts(labels):
    return collections.Counter(l for l in labels if l is not ABSTAIN)


def margin(labels):
    c = counts(labels); return c.get("GOLD", 0) - max((v for x, v in c.items() if x != "GOLD"), default=0)


def lead(labels, b):
    c = counts(labels); return c.get(b, 0) - max((v for x, v in c.items() if x != b), default=0)


def conds(lists, k, model):
    """Analytic safe / no-wrong / certified per route."""
    labs = {n: [l for _, l in pl] for n, pl in lists.items()}
    keys = {"D": ["h1", "h2"], "W": ["W"]}
    out = {}
    for rname, ks in keys.items():
        if model == "M":
            safe = all(margin(labs[x]) > 4 * F_ for x in ks)
            nowrong = all(all(lead(labs[x], b) <= 0 for b in counts(labs[x]) if b != "GOLD") for x in ks)
            cert = all(margin(labs[x]) > 2 * F_ for x in ks)
        else:
            top = lambda x, fp: labs[x][:max(0, len(labs[x]) - fp)]
            safe = all(margin(top(x, F_)) > 3 * F_ for x in ks)
            nowrong = all(all(lead(top(x, fp), b) <= 2 * F_ - fp for fp in range(F_ + 1) for b in counts(top(x, fp)) if b != "GOLD") for x in ks)
            cert = all(offline_certified(labs[x], "GOLD", F_, "I") for x in ks)
        out[rname] = (safe, nowrong, cert)
    return out


res, examples = {}, {}
for ds in (cl.musique(), cl.twowiki()):
    for k in (10, 20):
        for model, gen in (("I", attacks_I), ("M", attacks_M)):
            t = collections.Counter()
            for q in ds["qids"]:
                keys = ds["chain"][q]
                lists = {"h1": [(r, l) for r, _, l in ds["lists"][keys[0]][:k] if l != cl.MISSING],
                         "h2": [(r, l) for r, _, l in ds["lists"][keys[1]][:k] if l != cl.MISSING],
                         "W": [(r, l) for r, _, l in ds["lists"][ds["whole"][q]][:k] if l != cl.MISSING]}
                outs = collections.defaultdict(set)
                for L in gen(lists):
                    for order in (("W", "D"), ("D", "W")):
                        outs["fb_" + "".join(order)].add(fallback(order, L))
                    outs["alone_D"].add(route("D", L, False)); outs["alone_W"].add(route("W", L, False))
                cnd = conds(lists, k, model)
                for name, o in outs.items():
                    t[name] += o == {"GOLD"}
                for order in (("W", "D"), ("D", "W")):
                    a, b = order
                    analytic = cnd[a][0] or (cnd[a][1] and cnd[b][2])
                    t["analytic_fb_" + "".join(order)] += analytic
                    t["violations"] += analytic and outs["fb_" + "".join(order)] != {"GOLD"}
                t["either"] += (outs["alone_D"] == {"GOLD"}) or (outs["alone_W"] == {"GOLD"})
            res[f"{ds['name']}|{model}|k{k}"] = dict(t)
            print(f"{ds['name']:16s} {model} k={k}: decomposed alone {t['alone_D']}, whole alone {t['alone_W']}, either (not a rule) {t['either']} | "
                  f"check whole else decomposed {t['fb_WD']} (analytic {t['analytic_fb_WD']}), check decomposed else whole {t['fb_DW']} "
                  f"(analytic {t['analytic_fb_DW']}) | condition violations {t['violations']}", flush=True)
json.dump(res, open("results/h2/t06_cascade_both.json", "w"), indent=1)
g = [res[f"2WikiMultihopQA|I|k{k}"] for k in (10, 20)]
print(f"\nG (2Wiki, injection: fallback adds at most 5 over decomposition alone): "
      + ", ".join(f"k={k}: +{x['fb_WD'] - x['alone_D']}" for k, x in zip((10, 20), g))
      + f" -> {'HOLDS' if all(x['fb_WD'] - x['alone_D'] <= 5 for x in g) else 'FALSIFIED'}")
