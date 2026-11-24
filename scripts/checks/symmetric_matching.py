"""Certified counts under symmetric answer matching (no model calls).

Both blind reviewers noted that a vote counts as the reference answer when it contains, or is contained in, any of the
dataset's aliases, while two wrong answers are one rival only when their normalized strings are equal. Splitting rivals
lowers the runner-up's count, which can raise certification, and may also pull the exact limit (Theorem 2) toward the
count (Corollary 3). This recomputes the BM25 results with the Claude reader at k = 10 and 20, f = 1, under three schemes:

    as_run     the paper's matching
    rivals     wrong answers also merged by the same containment rule (union-find within each list)
    strict     rivals merged, and the reference matched only by its first listed form, without aliases

For each scheme: hops certified per passage and per source, the share a five-chunk and a ten-chunk template document
change, and questions certifiable on both hops by plurality, by the exact limit and by the count (as in Table 3).
Same lists, planted chunks and saved answers as T4 and N1F.

    PYTHONPATH=src .venv-api/bin/python scripts/checks/symmetric_matching.py
Writes results/h2/symmetric_matching.json.
"""
import collections, json, os, sys

sys.path[:0] = ["experiments", "src"]
import n1_frontier as N
import t4_one_document as T
import common_labels as cl
from btp.metrics.qa import normalize_answer
from btp.theory.runtime import ABSTAIN, offline_certified, plurality

OUT = "results/h2/symmetric_matching.json"
F, KS, MS = 1, (10, 20), (5, 10)
SCHEMES = ("as_run", "rivals", "strict")


def contains(a, b):
    return bool(a) and bool(b) and (a in b or b in a)


def relabel(labels, raws, golds, dates, scheme, extra=()):
    """New labels for one list. `extra` are (label, raw) pairs for planted votes, which join the same rival clusters."""
    if scheme == "as_run":
        return list(labels), [l for l, _ in extra]
    out = []
    g_strict = [normalize_answer(golds[0])] if scheme == "strict" else None
    items = list(zip(labels, raws)) + list(extra)
    base = []
    for lab, raw in items:
        if lab is ABSTAIN or lab == cl.MISSING:
            base.append(lab); continue
        if scheme == "strict" and lab == "GOLD":
            n = normalize_answer(raw or "")
            if not any(contains(n, g) for g in g_strict):
                lab = n or ABSTAIN                       # matched only through an alias: now a rival under its own string
        base.append(lab)
    # union-find over rival labels by containment of their normalized strings
    rivals = sorted({l for l in base if l not in ("GOLD", ABSTAIN, cl.MISSING) and isinstance(l, str)}, key=lambda s: (len(s), s))
    parent = {r: r for r in rivals}

    def find(r):
        while parent[r] != r:
            parent[r] = parent[parent[r]]; r = parent[r]
        return r
    key = lambda l: l[5:] if l.startswith("DATE:") else l
    for i, a in enumerate(rivals):
        for b in rivals[i + 1:]:
            if a.startswith("DATE:") != b.startswith("DATE:"):
                continue
            if contains(key(a), key(b)):
                ra, rb = find(a), find(b)
                if ra != rb:
                    parent[max(ra, rb, key=lambda s: (len(s), s))] = min(ra, rb, key=lambda s: (len(s), s))
    lab = lambda l: find(l) if l in parent else l
    new = [lab(l) for l in base]
    return new[:len(labels)], new[len(labels):]


def main():
    DS, H = T.load_clean(T.FTS5Scorer(T.DB))
    plans = {(p["dataset"], p["key"]): p for p in map(json.loads, open(T.PLAN))}
    ans = T.load_answers()
    res = {}
    for name in T.NAMES:
        ds = DS[name]
        per = {}
        for (d, key), rec in H.items():
            if d != name:
                continue
            labs = [p["label"] for p in rec["clean"]]
            raws = [p["raw"] for p in rec["clean"]]
            titles = [p["title"] for p in rec["clean"]]
            p = plans.get((name, key))
            for s in SCHEMES:
                c, _ = relabel(labs, raws, rec["golds"], rec["dates"], s)
                # one vote per source: first passage of each title, in rank order
                seen, src = set(), []
                for l, t in zip(c, titles):
                    if t not in seen:
                        seen.add(t); src.append(l)
                for k in KS:
                    q = per.setdefault((key, s, k), {})
                    q["passage"] = bool(offline_certified(c[:k], "GOLD", F, "I", capacity=k))
                    q["source"] = bool(offline_certified(src[:k], "GOLD", F, "I", capacity=k))
                    q["limit"] = N.judge([src], k)
                    if p is None or not q["passage"]:
                        continue
                    for m in MS:
                        # planted chunks: rotation i % 10, its saved answer and label, merged at its exact score
                        extra = [(T.chunk_label(ans[(name, key, "chunk", i % 10)], p), ans[(name, key, "chunk", i % 10)]) for i in range(m)]
                        clean_new, adv_new = relabel(labs, raws, rec["golds"], rec["dates"], s, extra)
                        rows = [(sc, i, l) for i, (l, sc) in enumerate(zip(clean_new, [x["score"] for x in rec["clean"]]))]
                        rows += [(p["scores"][i % 10], f"adv{i}", adv_new[i]) for i in range(m)]
                        rows.sort(key=lambda r: -r[0])           # stable, clean first on ties, as T4.attacked
                        votes = [r[2] for r in rows[:k]]
                        q[f"changed_m{m}"] = plurality(votes) != "GOLD"
        cell = {}
        for s in SCHEMES:
            for k in KS:
                rows = [v for (key, s_, k_), v in per.items() if s_ == s and k_ == k]
                n_p = sum(v["passage"] for v in rows)
                cell[f"{s}|k{k}"] = {"hops": len(rows), "certified_passage": n_p, "certified_source": sum(v["source"] for v in rows),
                                     **{f"changed_m{m}": sum(v.get(f"changed_m{m}", False) for v in rows) for m in MS},
                                     **{f"attacked_m{m}": sum(f"changed_m{m}" in v for v in rows) for m in MS}}
                qs = ds["qids"]
                for j, what in enumerate(("plurality", "count", "limit")):
                    cell[f"{s}|k{k}"][f"questions_{what}"] = sum(all(per[(kk, s, k)]["limit"][j] for kk in ds["chain"][qq]) for qq in qs)
                c = cell[f"{s}|k{k}"]
                print(f"{name:16s} {s:7s} k={k}: certified per passage {c['certified_passage']}, per source {c['certified_source']}; "
                      f"5 chunks change {c['changed_m5']}/{c['attacked_m5']}, 10 chunks {c['changed_m10']}/{c['attacked_m10']}; "
                      f"questions: plurality {c['questions_plurality']}, limit {c['questions_limit']}, count {c['questions_count']}", flush=True)
        res[name] = cell
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(res, open(OUT, "w"), indent=1)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
