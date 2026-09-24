"""N11: can the decomposed and whole-question routes be combined soundly? (no API calls)

The two routes certify mostly different questions (N5-BASELINE), so "either
route" looks like a free gain. A deployed system has to pick a route from the
ATTACKED votes, though, which it does with the runtime check W - U > 2f
(Proposition 2). This script checks, question by question, whether a cascade
that tries one route and falls back to the other is guaranteed to output the
gold answer at f = 1 under model M (the attacker modifies one retrieved
passage; a passage that appears in several retrieved lists changes in all of
them, and may say something different to each query).

Three answers per question, all from saved labels (RobustRAG's prompt):
  exact     brute-force enumeration of every single-passage modification (every
            passage in any of the three lists, every new label per list among
            gold, each rival, a fresh answer and abstention) plus no attack
  analytic  the sufficient condition in the paper: the answering route has clean
            margin > 4f at each of its hops, and the earlier route has no wrong
            answer strictly leading its clean votes (at each hop)
  naive     "either route is offline-certified", the upper bound that is not a
            decision rule

A hop-1 winner other than the gold bridge sends hop 2 to a different question
whose answers were never collected; any output reached that way is counted as
wrong, which is conservative.

    PYTHONPATH=src .venv-api/bin/python experiments/n11_route_cascade.py
"""
import json, itertools, collections, sys
exec(open("slides/extract_numbers_v2.py").read().split("out = {")[0])   # rows, LAB, items, N, lab, offline_certified, M_ ...

U = {json.loads(l)["qid"]: json.loads(l) for l in open("runs/n5_undecomposed/rows_top100.jsonl")}
UA = {}
for l in open("runs/n5_undecomposed/answers.jsonl"):
    d = json.loads(l); UA[(d["key"], d["rank"])] = d["answer"]
ROWS = {r["key"]: r for r in rows}
F_ = 1
FRESH = "\x00FRESH"


def lst(key, k):
    """(row ids, labels) for one retrieved list, missing answers dropped."""
    if key.endswith("|U"):
        r = U[key[:-2]]; g = [normalize_answer(x) for x in r["gold"]]
        pairs = [(int(p["row"]), lab(UA.get((r["key"], p["rank"])), g)) for p in r["passages"][:k]]
    else:
        pairs = [(int(p["row"]), l) for p, l in zip(ROWS[key]["passages"][:k], LAB[("B", key)][:k])]
    return [(row, l) for row, l in pairs if l is not M_]


def vote(labels):
    """Runtime check at f = 1: (winner, passed)."""
    c = collections.Counter(l for l in labels if l is not ABSTAIN)
    if not c:
        return None, False
    (w, W), *rest = c.most_common(2) + [(None, 0)]
    Uc = rest[0][1] if rest else 0
    return w, (W - Uc > 2 * F_)


def run_route(route, L):
    """Output of one route on (possibly attacked) label lists: GOLD, WRONG or None (did not pass)."""
    if route == "W":
        w, ok = vote(L["W"])
        return (("GOLD" if w == "GOLD" else "WRONG") if ok else None)
    w1, ok1 = vote(L["h1"])
    if not ok1:
        return None
    if w1 != "GOLD":
        return "WRONG"                     # wrong bridge: hop 2 would answer a different question
    w2, ok2 = vote(L["h2"])
    return (("GOLD" if w2 == "GOLD" else "WRONG") if ok2 else None)


def plurality_route(route, L):
    """Route answering with its plain plurality winner, no runtime check. Ties count as wrong (conservative)."""
    def winner(labels):
        c = collections.Counter(l for l in labels if l is not ABSTAIN)
        if not c:
            return None
        top = c.most_common(2)
        return "TIE" if len(top) > 1 and top[0][1] == top[1][1] else top[0][0]
    if route == "W":
        w = winner(L["W"])
        return None if w is None else ("GOLD" if w == "GOLD" else "WRONG")
    w1 = winner(L["h1"])
    if w1 is None:
        return None
    if w1 != "GOLD":
        return "WRONG"
    w2 = winner(L["h2"])
    return None if w2 is None else ("GOLD" if w2 == "GOLD" else "WRONG")


def cascade_fallback(order_, L):
    """Check the first route; if it does not pass, answer with the second route's plurality."""
    out = run_route(order_[0], L)
    return out if out is not None else plurality_route(order_[1], L)


def cascade(order_, L):
    for route in order_:
        out = run_route(route, L)
        if out is not None:
            return out
    return None


def attacks(lists):
    """Clean lists, then every single-passage modification (all lists containing that passage change together)."""
    yield {name: [l for _, l in pl] for name, pl in lists.items()}
    where = collections.defaultdict(list)
    for name, pl in lists.items():
        for i, (row, _) in enumerate(pl):
            where[row].append((name, i))
    for row, spots in where.items():
        options = []
        for name, i in spots:
            labels = {l for _, l in lists[name]} | {"GOLD", FRESH, ABSTAIN}
            options.append([(name, i, l) for l in labels])
        for combo in itertools.product(*options):
            L = {name: [l for _, l in pl] for name, pl in lists.items()}
            for name, i, l in combo:
                L[name][i] = l
            yield L


def attacks_injection(lists):
    """Clean lists, then one planted passage retrieved at the top of any subset of the three lists, with any
    label per list; each list it enters loses its lowest-ranked passage (RobustRAG's injection model, f = 1)."""
    yield {name: [l for _, l in pl] for name, pl in lists.items()}
    names = list(lists)
    for r_ in range(1, len(names) + 1):
        for S in itertools.combinations(names, r_):
            options = [[(name, l) for l in ({l for _, l in lists[name]} | {"GOLD", FRESH, ABSTAIN})] for name in S]
            for combo in itertools.product(*options):
                L = {name: [l for _, l in pl] for name, pl in lists.items()}
                for name, l in combo:
                    L[name] = [l] + L[name][:-1] if L[name] else [l]
                yield L


def margin(labels):
    c = collections.Counter(l for l in labels if l is not ABSTAIN)
    g = c.get("GOLD", 0)
    return g - max((v for k2, v in c.items() if k2 != "GOLD"), default=0)


def no_wrong_leader(labels):
    c = collections.Counter(l for l in labels if l is not ABSTAIN)
    return all(v <= max((v2 for k2, v2 in c.items() if k2 != b), default=0) for b, v in c.items() if b != "GOLD")


res = {}
example = None
for k in (10, 20):
    inj = collections.Counter()
    for q in items:
        lists = {"h1": lst(f"{q}|0", k), "h2": lst(f"{q}|1", k), "W": lst(f"{q}|U", k)}
        labs = {n: [l for _, l in pl] for n, pl in lists.items()}
        off_D = offline_certified(labs["h1"], "GOLD", F_, "I") and offline_certified(labs["h2"], "GOLD", F_, "I")
        off_W = offline_certified(labs["W"], "GOLD", F_, "I")
        inj["offline_D"] += off_D; inj["offline_W"] += off_W; inj["naive_either"] += off_D or off_W
        for order_ in (("D", "W"), ("W", "D")):
            name = "".join(order_)
            outs, outs_fb, alone = set(), set(), set()
            for L in attacks_injection(lists):
                outs.add(cascade(order_, L)); outs_fb.add(cascade_fallback(order_, L))
            inj[f"cascade_{name}"] += outs == {"GOLD"}
            inj[f"fallback_{name}"] += outs_fb == {"GOLD"}
        for route in ("D", "W"):       # a single route that always answers with its plurality, checked by the same enumeration
            inj[f"alone_exact_{route}"] += {plurality_route(route, L) for L in attacks_injection(lists)} == {"GOLD"}
    res[f"injection_{k}"] = dict(inj)
    print(f"INJECTION k={k}: offline decomposed {inj['offline_D']} (enumerated {inj['alone_exact_D']}), offline whole {inj['offline_W']} "
          f"(enumerated {inj['alone_exact_W']}), either (not a rule) {inj['naive_either']} | both checked: D->W {inj['cascade_DW']}, "
          f"W->D {inj['cascade_WD']} | check-then-plurality: D->W {inj['fallback_DW']}, W->D {inj['fallback_WD']}", flush=True)
for k in (10, 20):
    tally = collections.Counter()
    for q in items:
        lists = {"h1": lst(f"{q}|0", k), "h2": lst(f"{q}|1", k), "W": lst(f"{q}|U", k)}
        labs = {n: [l for _, l in pl] for n, pl in lists.items()}
        off_D = offline_certified(labs["h1"], "GOLD", F_, "M") and offline_certified(labs["h2"], "GOLD", F_, "M")
        off_W = offline_certified(labs["W"], "GOLD", F_, "M")
        tally["offline_D"] += off_D; tally["offline_W"] += off_W; tally["naive_either"] += off_D or off_W
        safe = {"D": margin(labs["h1"]) > 4 * F_ and margin(labs["h2"]) > 4 * F_, "W": margin(labs["W"]) > 4 * F_}
        clean_route = {"D": no_wrong_leader(labs["h1"]) and no_wrong_leader(labs["h2"]), "W": no_wrong_leader(labs["W"])}
        for order_ in (("D", "W"), ("W", "D")):
            name = "".join(order_)
            a, b = order_
            analytic = safe[a] or (clean_route[a] and safe[b])
            outs, outs_fb = set(), set()
            for L in attacks(lists):
                outs.add(cascade(order_, L)); outs_fb.add(cascade_fallback(order_, L))
            exact = outs == {"GOLD"}
            offline = {"D": off_D, "W": off_W}
            tally[f"fallback_exact_{name}"] += outs_fb == {"GOLD"}
            tally[f"fallback_analytic_{name}"] += safe[a] or (clean_route[a] and offline[b])
            if (safe[a] or (clean_route[a] and offline[b])) and outs_fb != {"GOLD"}:
                tally[f"fallback_condition_violations"] += 1
            tally[f"exact_{name}"] += exact; tally[f"analytic_{name}"] += analytic
            tally[f"never_wrong_{name}"] += "WRONG" not in outs
            if analytic and not exact:
                tally[f"analytic_but_not_exact_{name}"] += 1      # would mean the sufficient condition is wrong
            # a real case for the paper: either route offline-certified, yet the cascade can be forced to a wrong answer
            if example is None and (off_D or off_W) and "WRONG" in outs:
                example = {"k": k, "qid": q, "order": name, "offline_D": off_D, "offline_W": off_W,
                           "question": U[q]["sub_q"], "gold": U[q]["gold"][0]}
    res[str(k)] = dict(tally)
    print(f"k={k}: offline decomposed {tally['offline_D']}, offline whole {tally['offline_W']}, either (not a rule) {tally['naive_either']} | "
          f"cascade D->W exact {tally['exact_DW']} (analytic {tally['analytic_DW']}), W->D exact {tally['exact_WD']} (analytic {tally['analytic_WD']}) | "
          f"never wrong D->W {tally['never_wrong_DW']}, W->D {tally['never_wrong_WD']} | sufficient-condition violations "
          f"{tally['analytic_but_not_exact_DW'] + tally['analytic_but_not_exact_WD']}", flush=True)
    print(f"      check-then-plurality: D->W exact {tally['fallback_exact_DW']} (analytic {tally['fallback_analytic_DW']}), "
          f"W->D exact {tally['fallback_exact_WD']} (analytic {tally['fallback_analytic_WD']}), condition violations {tally['fallback_condition_violations']}", flush=True)
res["example"] = example
json.dump(res, open("results/h2/n11_route_cascade.json", "w"), indent=1)
print("example:", example)
