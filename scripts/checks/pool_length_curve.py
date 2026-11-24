"""The top-100 pool under BM25 between 20 and 100 chunks, and what sets the threshold (no model calls).

A1 measured one vote per source over a pool of the top 100 passages at 1, 2, 3, 5, 10, 20, 50, 100 and 150 chunks. A blind
reviewer asked for the rate between 20 and 100 chunks and for its relation to the clean sources in the pool. Planted chunks
past the tenth repeat the ten rotations with the exact score and saved answer of the identical chunk (as in A1), so every
length is computed from saved data.

For each hop certified per source at depth k, r is the rank in the clean BM25 list of the first passage of its (k-1)-th
distinct source. Once m planted chunks rank above every clean passage, the pool keeps only the top 100 - m clean passages,
so the clean sources the attacked list needs all stay in the pool exactly when m <= 100 - r. That slack is reported with
the measured rate of changed outputs.

    PYTHONPATH=src .venv-api/bin/python scripts/checks/pool_length_curve.py
Writes results/h2/pool_length_curve.json.
"""
import json, os, statistics, sys

sys.path[:0] = ["experiments", "src"]
import a1_crowd_out as A
import t4_one_document as T

OUT = "results/h2/pool_length_curve.json"
MS = (20, 30, 40, 50, 60, 70, 80, 90, 100)


def main():
    DS, H, plans, ans = A.load()
    res = {"pool": A.POOL, "lengths": MS}
    for name in A.NAMES:
        for k in (10, 20):
            keys = [x for (d, x), p in plans.items() if d == name and p["certified"][f"source|{k}"]]
            slack, inside = [], 0
            for x in keys:
                rec = H[(name, x)]
                srcs = T.distinct(rec["clean"], k - 1, T.by_source)
                rows = [p["row"] for p in rec["clean"]]
                r = rows.index(srcs[-1]["row"]) + 1 if len(srcs) == k - 1 else None
                slack.append(None if r is None else A.POOL - r)
            cell = {"n": len(keys), "slack_median": statistics.median([s for s in slack if s is not None]),
                    "slack_min": min(s for s in slack if s is not None), "slack_max": max(s for s in slack if s is not None)}
            for m in MS:
                flips = hij = within = 0
                for x, s in zip(keys, slack):
                    p = plans[(name, x)]
                    o = T.outcome(A.pool_votes(H[(name, x)], A.adv_chunks(p, ans, x, name, m), k), p["target_label"])
                    flips += o["flip"]; hij += o["hijack"]
                    within += s is not None and m <= s
                cell[f"m{m}"] = {"changed": flips, "attacker_wins": hij, "within_slack": within}
            res[f"{name}|k{k}"] = cell
            print(f"{name:16s} k={k} n={len(keys)} slack median {cell['slack_median']} (min {cell['slack_min']}, max {cell['slack_max']})  " +
                  "  ".join(f"m{m}: {cell[f'm{m}']['changed']} changed, {cell[f'm{m}']['within_slack']} within slack" for m in MS), flush=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(res, open(OUT, "w"), indent=1)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
