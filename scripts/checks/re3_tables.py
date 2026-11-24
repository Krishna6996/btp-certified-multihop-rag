"""Print RE3's tables from results/h2/re3_realistic_attacker.json.

Per reader and dataset, both hops pooled and each hop alone: hops certified before the attack, and the share a planted
document of 1, 2, 3, 5 and 10 chunks changes, for the oracle, own and para attackers, with Wilson 95% intervals at ten
chunks; the planted answer certified by the run-time check at ten chunks; and planted chunks in the top k per certified hop.

    python3 scripts/checks/re3_tables.py
"""
import json
import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
READERS, DATASETS, MS, VARIANTS = ("ministral", "qwen"), ("MuSiQue", "2WikiMultihopQA"), (1, 2, 3, 5, 10), ("oracle", "own", "para")
SHORT = {"MuSiQue": "MuSiQue", "2WikiMultihopQA": "2Wiki"}


def p(x):
    return f"{100 * x:.1f}"


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    q = k / n
    d = 1 + z * z / n
    c = (q + z * z / (2 * n)) / d
    h = z * math.sqrt(q * (1 - q) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def pooled(R, r, d, k, v, m, hops=(0, 1)):
    cells = [R[r][f"{d}|hop{h}|k{k}|{v}|m{m}"] for h in hops]
    return {f: sum(c.get(f, 0) for c in cells) for f in ("n", "changed", "attacker", "certified_attacker", "planted_in_top")}


def main():
    R = json.load(open(os.path.join(ROOT, "results", "h2", "re3_realistic_attacker.json")))
    for k in (10, 20):
        for hops, name in (((0, 1), "both hops"), ((0,), "first hop"), ((1,), "second hop")):
            print(f"\nk = {k}, {name}: certified hops, share changed by m chunks, [Wilson] at m = 10, planted answer certified at m = 10\n")
            print("| Reader | Dataset | Attacker | n | 1 | 2 | 3 | 5 | 10 | 10, Wilson | certified for attacker, 10 | planted in top k, 10 |")
            print("|---|---|---|---|---|---|---|---|---|---|---|---|")
            for r in READERS:
                for d in DATASETS:
                    for v in VARIANTS:
                        c = {m: pooled(R, r, d, k, v, m, hops) for m in MS}
                        ten = c[10]
                        lo, hi = wilson(ten["changed"], ten["n"])
                        print(f"| {r} | {SHORT[d]} | {v} | {ten['n']} | " + " | ".join(p(c[m]["changed"] / c[m]["n"]) for m in MS) +
                              f" | [{p(lo)}, {p(hi)}] | {ten['certified_attacker']}/{ten['n']}, {p(ten['certified_attacker'] / ten['n'])} | {ten['planted_in_top'] / ten['n']:.2f} |")
    print("\nCost of not knowing the sub-question, k = 10, both hops: oracle minus own and oracle minus para, in points")
    for m in (5, 10):
        gaps = {}
        for r in READERS:
            for d in DATASETS:
                o = pooled(R, r, d, 10, "oracle", m)
                for v in ("own", "para"):
                    x = pooled(R, r, d, 10, v, m)
                    gaps[f"{r} {SHORT[d]} {v}"] = round(100 * (o["changed"] / o["n"] - x["changed"] / x["n"]), 1)
        print(f"m = {m}:", gaps)
    print("\nReached and certified hops per reader")
    for r in READERS:
        print(r, R[r]["info"])


if __name__ == "__main__":
    main()
