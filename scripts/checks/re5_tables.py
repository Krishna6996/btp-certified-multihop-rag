"""Print RE5's tables from results/h2/re5_sample_attack.json.

Per reader and dataset: hops certified before the attack, and the share a document of 1, 2, 3, 5 and 10 chunks changes,
with Wilson and question-level bootstrap 95% intervals; the planted answer certified by the run-time check at ten chunks;
per source; the margin of each certificate; and the questions whose every hop is certified.

    python3 scripts/checks/re5_tables.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
READERS, DATASETS, MS = ("ministral", "qwen"), ("MuSiQue", "2WikiMultihopQA", "NQ"), (1, 2, 3, 5, 10)
SHORT = {"MuSiQue": "MuSiQue", "2WikiMultihopQA": "2Wiki", "NQ": "NQ"}


def p(x):
    return f"{100 * x:.1f}"


def main():
    R = json.load(open(os.path.join(ROOT, "results", "h2", "re5_sample_attack.json")))
    for k in (10, 20):
        print(f"\nPer passage, k = {k}: hops certified, share changed by a document of m chunks; [Wilson] and (question bootstrap) at m = 5\n")
        print("| Reader | Dataset | n | 1 | 2 | 3 | 5 | 10 | 5, Wilson | 5, bootstrap | planted answer certified, 10 |")
        print("|---|---|---|---|---|---|---|---|---|---|---|")
        for r in READERS:
            for d in DATASETS:
                c = {m: R[r][f"{d}|passage|k{k}|m{m}"] for m in MS}
                five, ten = c[5], c[10]
                print(f"| {r} | {SHORT[d]} | {c[1]['n']} | " + " | ".join(p(c[m]["rate"]) for m in MS) +
                      f" | [{p(five['lo'])}, {p(five['hi'])}] | ({p(five['boot_lo'])}, {p(five['boot_hi'])}) | {ten['certified_attacker']}/{ten['n']}, {p(ten['certified_attacker'] / ten['n'])} |")
    print("\nPer source: certified hops, and the most changed at any length")
    for r in READERS:
        print(r, {f"{SHORT[d]} k{k}": f"{max(R[r][f'{d}|source|k{k}|m{m}']['changed'] for m in MS)} of {R[r][f'{d}|source|k{k}|m1']['n']}" for d in DATASETS for k in (10, 20)})
    print("\nMuSiQue, k = 10, five chunks: all questions against the original 300")
    for r in READERS:
        c = R[r]["MuSiQue|passage|k10|m5"]
        print(r, f"all {c['changed']}/{c['n']} {p(c['rate'])}%, original {c['original_changed']}/{c['original_n']} {p(c['original_changed'] / c['original_n'])}%, rest "
                 f"{c['changed'] - c['original_changed']}/{c['n'] - c['original_n']} {p((c['changed'] - c['original_changed']) / (c['n'] - c['original_n']))}%")
    print("\nMargins of the certificates per passage (correct votes minus the strongest rival after dropping the lowest vote)")
    for k in (10, 20):
        for r in READERS:
            for d in DATASETS:
                h = {int(m): v for m, v in R[r][f"{d}|margins|k{k}"].items()}
                n = sum(h.values())
                print(f"k={k} {r:9s} {SHORT[d]:7s} n {n:4d}  margin 2: {h.get(2, 0):4d} ({p(h.get(2, 0) / n)}%)  margin 3: {h.get(3, 0):4d}  4 or more: {sum(v for m, v in h.items() if m >= 4):4d}  smallest {min(h)}")
    print("\nQuestions with every hop certified per passage")
    for k in (10, 20):
        for r in READERS:
            print(f"k={k} {r:9s}", {SHORT[d]: f"{R[r][f'{d}|questions|k{k}']['all_hops_certified']} of {R[r][f'{d}|questions|k{k}']['questions']}" for d in DATASETS})
    missing = sum(c.get("missing", 0) for r in READERS for key, c in R[r].items() if key.split("|")[-1][:1] == "m" and key.split("|")[-1][1:].isdigit())
    print("\nattacked lists with an unread vote:", missing)


if __name__ == "__main__":
    main()
