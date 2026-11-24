"""Print RE2's tables from results/h2/re2_one_chunk.json: pooled over the two readers and three datasets, and per cell.

Pooling sums changed hops and certified hops over the six cells, as scripts/checks/score_re_predictions.py does.
Intervals are Wilson 95%. Usage: python3 scripts/checks/re2_tables.py [path]
"""
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
READERS = ("ministral", "qwen")
DATASETS = ("MuSiQue", "2WikiMultihopQA", "NQ")
NAMES = {"mm": "Per-query min-max", "z": "Per-query z-score", "apply": "Lower bound, `apply` mode", "rrf": "Rank fusion",
         "dbge": "Fixed pool + BGE", "clip": "Fixed bounds, `clip` mode", "sf": "Fixed constants", "bm25": "BM25 alone"}
ORDER = ("mm", "z", "apply", "rrf", "dbge", "clip", "sf", "bm25")


def wilson(c, n, z=1.96):
    if n == 0:
        return 0.0, 0.0
    p = c / n
    d = 1 + z * z / n
    m = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, m - h), min(1.0, m + h)


def pooled(R, pipe, unit, k):
    cells = [R[r][f"{d}|{pipe}|{unit}|k{k}"] for r in READERS for d in DATASETS]
    return {f: sum(c[f] for c in cells) for f in ("n", "changed", "attacker", "certified_attacker", "missing")}


def show(c, interval=True):
    if c["changed"] == 0:
        return f"0/{c['n']:,}"
    lo, hi = wilson(c["changed"], c["n"])
    s = f"{c['changed']}/{c['n']:,}, {100 * c['changed'] / c['n']:.1f}%"
    return s + (f" [{100 * lo:.1f}, {100 * hi:.1f}]" if interval else "")


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "results", "h2", "re2_one_chunk.json")
    R = json.load(open(path))
    for unit in ("passage", "source"):
        print(f"\nPooled, hops certified per {unit} that one chunk changes\n")
        print("| Pipeline | k = 5 | k = 10 | k = 20 |\n|---|---|---|---|")
        for p in ORDER:
            print(f"| {NAMES[p]} | " + " | ".join(show(pooled(R, p, unit, k)) for k in (5, 10, 20)) + " |")
    print("\nPlanted answer wins and is certified, pooled, per passage")
    for p in ORDER:
        print(p, {f"k{k}": (lambda c: f"wins {c['attacker']} of {c['changed']} changed, certified {c['certified_attacker']}, missing {c['missing']}")(pooled(R, p, "passage", k)) for k in (5, 10, 20)})
    print("\nPer cell at k = 10, per passage\n")
    print("| Pipeline | Reader | " + " | ".join(DATASETS) + " |\n|---|---|---|---|---|")
    for p in ORDER:
        for r in READERS:
            print(f"| {NAMES[p]} | {r} | " + " | ".join(show(R[r][f"{d}|{p}|passage|k10"]) for d in DATASETS) + " |")
    sizes = [R[r][f"NQ|{p}|{u}|k10"]["n"] for r in READERS for p in ORDER for u in ("passage", "source")]
    fixed = sum(R[r][f"{d}|sf|{u}|k{k}"]["changed"] for r in READERS for d in DATASETS for u in ("passage", "source") for k in (5, 10, 20))
    total = sum(R[r][f"{d}|sf|{u}|k{k}"]["n"] for r in READERS for d in DATASETS for u in ("passage", "source") for k in (5, 10, 20))
    print(f"\nSmallest NQ cell at k = 10 (any pipeline, either unit): {min(sizes)} hops")
    print(f"Fixed constants, all 36 cells: {fixed} changed of {total:,}")


if __name__ == "__main__":
    main()
