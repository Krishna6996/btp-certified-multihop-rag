"""Analysis for EA0. Reads JSONL, derives every metric. No API calls.

THE METRIC THAT MATTERS is not the abstention rate, it is the VOTE MARGIN.
Certification needs n1 - n2 > 2f, so a hop where only one group answers has
margin 1 and cannot certify against even a single poisoned passage, no matter
how confidently that one group answers.

This distinction is why the abstention rate alone is a misleading gate.
"""
import argparse
import collections
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from btp.io import read_jsonl                 # noqa: E402
from btp.metrics.qa import normalize_answer   # noqa: E402


def max_f_certifiable(n1: int, n2: int) -> int:
    """Largest f with n1 - n2 > 2f. Returns -1 when nothing can be certified."""
    margin = n1 - n2
    if margin <= 0:
        return -1
    return (margin - 1) // 2


def pct(x, n):
    return f"{x/n:.3f}" if n else "n/a"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="runs/ea0")
    ap.add_argument("--show-examples", type=int, default=6)
    args = ap.parse_args()

    ans = read_jsonl(os.path.join(args.dir, "answers.jsonl"))
    dec_p = os.path.join(args.dir, "decompositions.jsonl")
    raw_p = os.path.join(args.dir, "answers_raw_form.jsonl")
    dec = read_jsonl(dec_p) if os.path.exists(dec_p) else []
    raw = read_jsonl(raw_p) if os.path.exists(raw_p) else []

    ans = [r for r in ans if "error" not in r]
    dec = [r for r in dec if "error" not in r]
    raw = [r for r in raw if "error" not in r]

    hops = sorted({(r["qid"], r["hop"]) for r in ans})
    print(f"{len(ans)} answer rows over {len(hops)} hops "
          f"({len({h[0] for h in hops})} items)")

    # ---------------- G1a: abstention, split by group type ----------------
    sup = [r for r in ans if r["is_support"]]
    dis = [r for r in ans if not r["is_support"]]
    print("\n=== G1a  abstention by group type ===")
    print(f"  gold-support groups (n={len(sup):4}): abstain {pct(sum(r['abstained'] for r in sup), len(sup))}"
          f"   EM {pct(sum(r['em_vs_gold'] for r in sup), len(sup))}")
    print(f"  distractor groups   (n={len(dis):4}): abstain {pct(sum(r['abstained'] for r in dis), len(dis))}"
          f"   EM {pct(sum(r['em_vs_gold'] for r in dis), len(dis))}")
    print("  distractors abstaining is isolation WORKING, not failing.")

    # ---------------- G1b: the margin ----------------
    print("\n=== G1b  vote margin, the actual certification constraint ===")
    fdist = collections.Counter()
    live_dist = collections.Counter()
    rows = []
    for h in hops:
        live = [r for r in ans if (r["qid"], r["hop"]) == h and not r["abstained"]]
        c = collections.Counter(normalize_answer(r["answer"]) for r in live)
        ranked = c.most_common()
        n1 = ranked[0][1] if ranked else 0
        n2 = ranked[1][1] if len(ranked) > 1 else 0
        fmax = max_f_certifiable(n1, n2)
        fdist[fmax] += 1
        live_dist[len(live)] += 1
        rows.append((h, n1, n2, n1 - n2, fmax))

    print("  live (non-abstaining) groups per hop:")
    for k in sorted(live_dist):
        print(f"     {k:3} live : {live_dist[k]:4} hops")

    print("\n  hops by maximum certifiable f  (needs n1 - n2 > 2f):")
    for k in sorted(fdist):
        label = "CANNOT certify (no live group)" if k < 0 else f"f <= {k}"
        print(f"     {label:32}: {fdist[k]:4} hops  ({fdist[k]/len(hops):.1%})")

    n_f1 = sum(v for k, v in fdist.items() if k >= 1)
    print(f"\n  hops certifiable against even ONE poisoned passage: "
          f"{n_f1}/{len(hops)} ({n_f1/len(hops):.1%})")
    print("  This is the number that decides whether the experiment is runnable.")

    # ---------------- G2: decomposition ----------------
    if dec:
        print("\n=== G2  decomposition side ===")
        s = [r for r in dec if r["is_support"]]
        d = [r for r in dec if not r["is_support"]]
        print(f"  hop-0 gold-support (n={len(s):4}): skip {pct(sum(r['skipped'] for r in s), len(s))}"
              f"   gold-slot {pct(sum(r['slot_verdict']=='gold' for r in s), len(s))}")
        print(f"  distractor         (n={len(d):4}): skip {pct(sum(r['skipped'] for r in d), len(d))}"
              f"   gold-slot {pct(sum(r['slot_verdict']=='gold' for r in d), len(d))}")
        nonskip_d = [r for r in d if not r["skipped"]]
        print(f"\n  distractors that produced a sub-question anyway: "
              f"{len(nonskip_d)}/{len(d)} ({len(nonskip_d)/max(len(d),1):.1%})")
        print("  Those are wrong sub-questions generated from irrelevant evidence.")
        print("  They are the attack surface appearing without any attacker.")
        if args.show_examples:
            print("\n  gold-support examples:")
            for r in s[:args.show_examples]:
                print(f"     slot={r['slot']!r:28} q={r['sub_question'][:64]!r}")
            print("\n  distractor examples (non-skipping):")
            for r in nonskip_d[:args.show_examples]:
                print(f"     slot={r['slot']!r:28} q={r['sub_question'][:64]!r}")

    # ---------------- G3: format, paired, gold-support only ----------------
    if raw:
        print("\n=== G3  question-format effect, PAIRED and gold-support only ===")
        triple_hops = {(r["qid"], r["hop"]) for r in raw}
        nat = [r for r in ans if (r["qid"], r["hop"]) in triple_hops and r["is_support"]]
        rw = [r for r in raw if r["is_support"]]
        for label, rs in (("naturalized", nat), ("raw triple", rw)):
            if rs:
                print(f"  {label:12} (n={len(rs):4}): abstain {pct(sum(r['abstained'] for r in rs), len(rs))}"
                      f"   EM {pct(sum(r['em_vs_gold'] for r in rs), len(rs))}")
        if nat and rw:
            d_em = (sum(r['em_vs_gold'] for r in rw)/len(rw)
                    - sum(r['em_vs_gold'] for r in nat)/len(nat))
            print(f"  EM delta (raw minus naturalized): {d_em:+.3f}")
            print("  If positive, naturalisation HURTS and should be dropped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
