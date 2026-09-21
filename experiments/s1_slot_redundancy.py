"""S1: does the DECOMPOSITION certificate inherit the redundancy bound?

EA0 established, for ANSWERS: certifying against f needs r >= 2f+1 independently
supporting passages, and MuSiQue gives r=1, so coverage was 1/100 hops.

The constructive contribution certifies the SUB-QUESTION instead, by voting over
slot values. That vote has its own redundancy quantity: r_slot, the number of
retrieved passages from which a group can independently recover the correct
bridge entity. If r_slot is also 1, the constructive half is bounded exactly as
tightly as the thing it was meant to fix, and the contribution is dead as
designed.

This reads the decomposition rows EA0 already wrote. No API calls, no new spend.
"""
import argparse
import collections
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from btp.io import read_jsonl                 # noqa: E402
from btp.metrics.qa import normalize_answer   # noqa: E402


def max_f(n1: int, n2: int) -> int:
    m = n1 - n2
    return (m - 1) // 2 if m > 0 else -1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="runs/ea0_n50")
    ap.add_argument("--out", default="results/s1")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    dec = [r for r in read_jsonl(os.path.join(args.dir, "decompositions.jsonl"))
           if "error" not in r and not r.get("AGGREGATE")]
    if not dec:
        print("FATAL: no decomposition rows")
        return 2

    # Group by (qid, hop). Vote key is the normalized slot; groups that skipped
    # or produced no recognizable slot cast no vote.
    by_hop = collections.defaultdict(list)
    for r in dec:
        by_hop[(r["qid"], r["hop"])].append(r)

    rows, fdist, r_slot_dist = [], collections.Counter(), collections.Counter()
    for h, rs in sorted(by_hop.items()):
        gold = next((x.get("gold_slot") for x in rs if x.get("gold_slot")), None)
        voters = [x for x in rs if not x["skipped"] and x.get("slot")]
        votes = collections.Counter(normalize_answer(x["slot"]) for x in voters)
        ranked = votes.most_common()
        n1 = ranked[0][1] if ranked else 0
        n2 = ranked[1][1] if len(ranked) > 1 else 0
        winner = ranked[0][0] if ranked else None
        gold_norm = normalize_answer(gold) if gold else None
        # r_slot: how many groups independently recovered the GOLD slot
        r_slot = votes.get(gold_norm, 0) if gold_norm else 0
        f = max_f(n1, n2)
        fdist[f] += 1
        r_slot_dist[r_slot] += 1
        rows.append({
            "qid": h[0], "hop": h[1], "gold_slot": gold,
            "n_groups": len(rs), "n_voters": len(voters),
            "n1": n1, "n2": n2, "margin": n1 - n2, "max_f_certifiable": f,
            "winner_slot": winner, "winner_is_gold": winner == gold_norm,
            "r_slot": r_slot,
            "slot_votes": dict(votes),
        })

    with open(os.path.join(args.out, "slot_margins.json"), "w") as fh:
        json.dump(rows, fh, indent=1)

    n = len(rows)
    print(f"S1: slot-vote structure over {n} hops "
          f"({len({r['qid'] for r in rows})} items), omega=1, 20 groups each\n")

    print("r_slot = groups independently recovering the GOLD bridge entity:")
    for k in sorted(r_slot_dist):
        print(f"   r_slot={k:2} : {r_slot_dist[k]:4} hops ({r_slot_dist[k]/n:.1%})")
    mean_r = sum(k*v for k, v in r_slot_dist.items())/n
    print(f"   mean r_slot = {mean_r:.2f}")

    print("\nhops by max certifiable f on the SLOT vote (needs n1-n2 > 2f):")
    for k in sorted(fdist):
        label = "CANNOT certify (no voter)" if k < 0 else f"f <= {k}"
        print(f"   {label:28}: {fdist[k]:4} hops ({fdist[k]/n:.1%})")
    n_f1 = sum(v for k, v in fdist.items() if k >= 1)
    print(f"\nhops certifiable against f=1 on the slot: {n_f1}/{n} ({n_f1/n:.1%})")

    won = sum(r["winner_is_gold"] for r in rows)
    print(f"plurality winner IS the gold slot: {won}/{n} ({won/n:.1%})")

    # The decisive comparison: slot vote vs answer vote on the same hops
    ans = [r for r in read_jsonl(os.path.join(args.dir, "answers.jsonl"))
           if "error" not in r]
    ans_by_hop = collections.defaultdict(list)
    for r in ans:
        ans_by_hop[(r["qid"], r["hop"])].append(r)
    cmp_rows = []
    for r in rows:
        h = (r["qid"], r["hop"])
        a = [x for x in ans_by_hop.get(h, []) if not x["abstained"]]
        av = collections.Counter(normalize_answer(x["answer"]) for x in a)
        ar = av.most_common()
        a_n1 = ar[0][1] if ar else 0
        a_n2 = ar[1][1] if len(ar) > 1 else 0
        cmp_rows.append({"hop": f"{r['qid']}|{r['hop']}",
                         "answer_margin": a_n1 - a_n2,
                         "slot_margin": r["margin"]})
    with open(os.path.join(args.out, "margin_comparison.json"), "w") as fh:
        json.dump(cmp_rows, fh, indent=1)

    both = [c for c in cmp_rows if c["answer_margin"] is not None]
    slot_better = sum(1 for c in both if c["slot_margin"] > c["answer_margin"])
    same = sum(1 for c in both if c["slot_margin"] == c["answer_margin"])
    print(f"\nslot margin vs answer margin on the same hops (n={len(both)}):")
    print(f"   slot LARGER  : {slot_better} ({slot_better/len(both):.1%})")
    print(f"   equal        : {same} ({same/len(both):.1%})")
    print(f"   slot SMALLER : {len(both)-slot_better-same} "
          f"({(len(both)-slot_better-same)/len(both):.1%})")
    print(f"   mean answer margin = {sum(c['answer_margin'] for c in both)/len(both):.2f}")
    print(f"   mean slot   margin = {sum(c['slot_margin'] for c in both)/len(both):.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
