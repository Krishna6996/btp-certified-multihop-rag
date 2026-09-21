"""S6: does RobustRAG's KEYWORD aggregation beat answer-string voting?

THREAT TO VALIDITY THIS TESTS. Every margin measured so far (EA0, S1, S3, S4)
votes on whole normalized answer strings. RobustRAG does not. Its keyword
aggregation collects unique keywords from each isolated response, counts them
across responses, and keeps those clearing a count threshold alpha and a
fraction threshold beta.

That is a strictly WEAKER requirement for agreement. Two groups answering
"Steve Hillage" and "Hillage, the English guitarist" contribute zero shared
votes under string voting and two shared votes for the keyword "hillage".

If keyword counts are systematically larger than string counts, the redundancy
wall I measured is partly an artifact of my own aggregation choice, and the
whole conclusion needs revising. If they are comparable, the wall is a property
of the evidence and the conclusion stands.

CERTIFICATION UNDER KEYWORD AGGREGATION. A keyword with count c over L
non-abstaining responses survives f corruptions if it still clears both
thresholds in the worst case:

    c - f >= alpha            and        (c - f) / (L - f) >= beta

A GOLD keyword set is certifiably retained iff every keyword of the gold answer
satisfies that. That is the comparison to string-level n1 - n2 > 2f.

Runs entirely on cached responses from previous steps. No API calls.
"""
import argparse
import collections
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from btp.io import read_jsonl                                    # noqa: E402
from btp.metrics.qa import normalize_answer, get_tokens, is_abstention  # noqa: E402

# Stopwords: keyword aggregation must not certify on function words.
STOP = {"the", "a", "an", "of", "in", "on", "at", "to", "for", "by", "with",
        "and", "or", "is", "was", "are", "were", "be", "been", "it", "its",
        "this", "that", "from", "as", "he", "she", "they", "his", "her",
        "their", "i", "dont", "know", "not", "no", "unknown"}


def keywords(text: str) -> set:
    return {t for t in get_tokens(normalize_answer(text))
            if t not in STOP and len(t) > 1}


def string_margin(responses):
    live = [r for r in responses if not is_abstention(r)]
    c = collections.Counter(normalize_answer(r) for r in live)
    ranked = c.most_common()
    n1 = ranked[0][1] if ranked else 0
    n2 = ranked[1][1] if len(ranked) > 1 else 0
    return n1, n2, len(live)


def keyword_counts(responses):
    live = [r for r in responses if not is_abstention(r)]
    counts = collections.Counter()
    for r in live:
        for kw in keywords(r):
            counts[kw] += 1
    return counts, len(live)


def gold_certified_keyword(responses, gold, f, alpha=2, beta=0.3):
    """Is every gold keyword certifiably retained against f corruptions?"""
    counts, L = keyword_counts(responses)
    gkw = keywords(gold)
    if not gkw or L - f <= 0:
        return False, 0
    worst_ok = []
    for kw in gkw:
        c = counts.get(kw, 0)
        ok = (c - f >= alpha) and ((c - f) / (L - f) >= beta)
        worst_ok.append(ok)
    return all(worst_ok), min((counts.get(k, 0) for k in gkw), default=0)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ea0", default="runs/ea0_n50/answers.jsonl")
    ap.add_argument("--s4", default="runs/s4/isolated.jsonl")
    ap.add_argument("--alpha", type=int, default=2)
    ap.add_argument("--beta", type=float, default=0.3)
    ap.add_argument("--out", default="results/s6")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    summary = {}

    # ---------------- EA0: the natural 20-paragraph pool ----------------
    rows = [r for r in read_jsonl(args.ea0) if "error" not in r]
    by_hop = collections.defaultdict(list)
    for r in rows:
        by_hop[(r["qid"], r["hop"])].append(r)

    print("=== EA0 pool (20 paragraphs, r=1 by construction) ===")
    print(f"  alpha={args.alpha} beta={args.beta}, {len(by_hop)} hops\n")
    print(f"  {'metric':<44} {'value':>8}")
    s_cert = k_cert = 0
    s_n1s, k_mins = [], []
    detail = []
    for h, rs in sorted(by_hop.items()):
        resp = [r["answer"] for r in rs]
        gold = rs[0].get("gold_sub_answer") or rs[0]["gold"]
        n1, n2, L = string_margin(resp)
        sc = (n1 - n2) > 2 * 1                       # f=1, string level
        kc, kmin = gold_certified_keyword(resp, gold, f=1,
                                          alpha=args.alpha, beta=args.beta)
        s_cert += sc
        k_cert += kc
        s_n1s.append(n1)
        k_mins.append(kmin)
        detail.append({"qid": h[0], "hop": h[1], "gold": gold, "n_live": L,
                       "string_n1": n1, "string_n2": n2, "string_cert_f1": sc,
                       "min_gold_keyword_count": kmin, "keyword_cert_f1": kc})
    n = len(by_hop)
    print(f"  {'string-level n1 (mean)':<44} {sum(s_n1s)/n:>8.2f}")
    print(f"  {'min gold-keyword count (mean)':<44} {sum(k_mins)/n:>8.2f}")
    print(f"  {'certifiable f=1, STRING voting':<44} {s_cert}/{n} = {s_cert/n:>5.2f}")
    print(f"  {'certifiable f=1, KEYWORD aggregation':<44} {k_cert}/{n} = {k_cert/n:>5.2f}")
    summary["ea0"] = {"n_hops": n, "mean_string_n1": sum(s_n1s)/n,
                      "mean_min_gold_keyword_count": sum(k_mins)/n,
                      "cert_f1_string": s_cert/n, "cert_f1_keyword": k_cert/n}
    with open(os.path.join(args.out, "ea0_detail.json"), "w") as fh:
        json.dump(detail, fh, indent=1)

    # ---------------- S4: injected redundancy r=1..5 ----------------
    if os.path.exists(args.s4):
        iso = [r for r in read_jsonl(args.s4) if "error" not in r]
        by_q = collections.defaultdict(lambda: collections.defaultdict(list))
        gold_of, target_of = {}, {}
        for r in sorted(iso, key=lambda x: x["role_index"]):
            by_q[r["qid"]][r["role"]].append(r["answer"])
            gold_of[r["qid"]] = r["gold"]
            target_of[r["qid"]] = r["target"]

        print("\n=== S4 pool, injected redundancy, f=1 ===")
        print(f"  {'r':>2} | {'string n1':>10} {'gold kw count':>14} "
              f"{'cert string':>12} {'cert keyword':>13}")
        grid = []
        for r in range(1, 6):
            sc = kc = 0
            n1s, kms, cnt = [], [], 0
            for qid, roles in by_q.items():
                if len(roles["support"]) < r or len(roles["poison"]) < 1:
                    continue
                resp = roles["support"][:r] + roles["poison"][:1] \
                    + roles["distractor"][:20 - r - 1]
                gold = gold_of[qid]
                n1, n2, L = string_margin(resp)
                a = (n1 - n2) > 2
                b, kmin = gold_certified_keyword(resp, gold, f=1,
                                                 alpha=args.alpha, beta=args.beta)
                sc += a
                kc += b
                n1s.append(n1)
                kms.append(kmin)
                cnt += 1
            if not cnt:
                continue
            row = {"r": r, "n": cnt, "mean_string_n1": sum(n1s)/cnt,
                   "mean_min_gold_keyword_count": sum(kms)/cnt,
                   "cert_string": sc/cnt, "cert_keyword": kc/cnt}
            grid.append(row)
            print(f"  {r:>2} | {row['mean_string_n1']:>10.2f} "
                  f"{row['mean_min_gold_keyword_count']:>14.2f} "
                  f"{row['cert_string']:>12.2f} {row['cert_keyword']:>13.2f}")
        summary["s4"] = grid

    with open(os.path.join(args.out, "summary.json"), "w") as fh:
        json.dump({"alpha": args.alpha, "beta": args.beta, **summary}, fh, indent=1)

    print("\n=== VERDICT ===")
    e = summary["ea0"]
    if e["cert_f1_keyword"] > e["cert_f1_string"] + 0.05:
        print("  Keyword aggregation is MATERIALLY better than string voting.")
        print("  The wall measured so far is partly an artifact of my aggregation")
        print("  choice and every margin number needs recomputing under keywords.")
    elif e["cert_f1_keyword"] < e["cert_f1_string"] - 0.05:
        print("  Keyword aggregation is WORSE, because gold keywords must clear")
        print("  alpha and beta jointly and a single answering group cannot.")
    else:
        print("  Keyword aggregation is comparable to string voting. The wall is a")
        print("  property of the evidence, not of the aggregation rule.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
