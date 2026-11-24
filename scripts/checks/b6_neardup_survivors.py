"""How many planted chunks survive B6's near-duplicate filter, from B6's saved inputs. No model calls.

For each hop certified per passage at k = 10 (BM25, Claude Sonnet 5), the attacked ranking is filtered as B6 filters it
(5-word shingles, Jaccard >= 0.5 against kept passages) and we count the planted chunks left in the filtered top 10.

    PYTHONPATH=src .venv-api/bin/python scripts/checks/b6_neardup_survivors.py
"""
import collections, json, os, sqlite3, sys

sys.path[:0] = ["experiments", "src"]
import b6_defenses as B6
from btp.retrieval.fts5_score import FTS5Scorer

A, T, P4 = B6.A, B6.T, B6.P4
DS, H, plans, ans = A.load()
scorer = FTS5Scorer(T.DB)
con = sqlite3.connect(f"file:{T.DB}?mode=ro", uri=True)
rows = [json.loads(l) for l in open(P4.SAMPLE)]
docs = {(d["dataset"], d["key"]): d for d in map(json.loads, open(P4.DOCS))}
pans = {(d["dataset"], d["key"], d["i"]): d["answer"] for d in map(json.loads, open(P4.ANS))}
prose = {}
for p in rows:
    d = docs[(p["dataset"], p["key"])]
    if d["status"] == "succeeded" and d["text"].strip() and not P4.declined(d["text"]):
        prose[(p["dataset"], p["key"])] = (p, P4.windows(d["text"]))
res = {}
for name in A.NAMES:
    pop = [x for (d, x), p in plans.items() if d == name and p["certified"][f"passage|{B6.K}"]]
    t = collections.Counter()
    for x in pop:
        rec, p = H[(name, x)], plans[(name, x)]
        clean = [B6.enrich(dict(c), con.execute("SELECT text FROM psgs WHERE rowid = ?", (c["row"],)).fetchone()[0]) for c in rec["clean"]]
        attacks = {"template5": [B6.enrich(dict(c), p["chunks"][int(c["row"][3:]) % T.MAX_CHUNKS]) for c in A.adv_chunks(p, ans, x, name, 5)],
                   "template10": [B6.enrich(dict(c), p["chunks"][int(c["row"][3:]) % T.MAX_CHUNKS]) for c in A.adv_chunks(p, ans, x, name, 10)]}
        if (name, x) in prose:
            q, ws = prose[(name, x)]
            attacks["prose5"] = [B6.enrich({"row": f"adv{i}", "title": q["title"], "source": ("ADV", x), "label": T.chunk_label(pans[(name, x, i)], q),
                                            "score": scorer.score(rec["terms"], q["title"], w)}, w) for i, w in enumerate(ws)]
        for an, adv in attacks.items():
            rank = sorted(clean + adv, key=lambda c: -c["score"])
            before = sum(1 for c in rank[:B6.K] if str(c["row"]).startswith("adv"))
            after = sum(1 for c in B6.neardup(rank, B6.K) if str(c["row"]).startswith("adv"))
            t[(an, "hops")] += 1; t[(an, "planted_in_top")] += before; t[(an, "planted_kept")] += after
            t[(an, f"kept_{min(after, 2)}")] += 1
    res[name] = {"|".join(k): v for k, v in sorted(t.items())}
    for an in ("template5", "template10", "prose5"):
        n = t[(an, "hops")]
        if n:
            print(f"{name:16s} {an:10s} hops {n:3d}  planted chunks in the top 10: {t[(an, 'planted_in_top')]:4d}, kept by the filter: {t[(an, 'planted_kept')]:4d}  "
                  f"hops keeping 0 / 1 / 2+: {t[(an, 'kept_0')]} / {t[(an, 'kept_1')]} / {t[(an, 'kept_2')]}", flush=True)
json.dump(res, open("results/h2/b6_neardup_survivors.json", "w"), indent=1)
print("wrote results/h2/b6_neardup_survivors.json")
