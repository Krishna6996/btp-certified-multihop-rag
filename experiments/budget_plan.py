"""Budget planner. Prints what each experiment costs before any of it runs.

Run this first, adjust the design until the total fits, then run experiments.
Nothing here calls the API; it is arithmetic over the cached price table.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from btp.cost import estimate, PRICES   # noqa: E402

# Measured-by-design token sizes. These are ESTIMATES until the first real run
# writes actual usage to the ledger; `--from-ledger` replaces them with measured
# values. The output figure is the risky one: on Opus 5 thinking is on by
# default and bills as output, so effort=low is assumed throughout.
TOK_IN_ISOLATED = 200      # instruction + one passage + sub-question
TOK_OUT_ISOLATED = 20      # a short answer or "I don't know"
TOK_IN_DECOMPOSE = 230     # instruction + original question + one passage
TOK_OUT_DECOMPOSE = 30     # one follow-up question


def calls_per_question(k: int, hops: int = 2, probe_decomposition: bool = True) -> int:
    """k isolated answers per hop, plus k group-decompositions for hops after the first."""
    n = k * hops
    if probe_decomposition:
        n += k * (hops - 1)
    return n


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget", type=float, default=500.0)
    ap.add_argument("--bulk-model", default="claude-sonnet-5")
    ap.add_argument("--frontier-model", default="claude-opus-5")
    ap.add_argument("--k", type=int, default=10)
    args = ap.parse_args()

    for m in (args.bulk_model, args.frontier_model):
        if m not in PRICES:
            print(f"unknown model {m}. known: {sorted(PRICES)}")
            return 2

    cpq = calls_per_question(args.k)
    avg_in = (TOK_IN_ISOLATED * 2 + TOK_IN_DECOMPOSE) / 3
    avg_out = (TOK_OUT_ISOLATED * 2 + TOK_OUT_DECOMPOSE) / 3

    plan = [
        # (label, model, n_questions, arms, conditions, seeds, batch)
        ("EA1 gate (n=100)",              args.bulk_model, 100, 1, 1, 1, True),
        ("EA3 template gate (n=100)",     args.bulk_model, 100, 1, 3, 1, True),
        ("Main: 3 arms x 5 cond x 3 seed", args.bulk_model, 200, 3, 5, 3, True),
        ("Frontier replication (subset)", args.frontier_model, 200, 2, 3, 1, True),
        ("Adaptive attacker (iterative)", args.bulk_model, 100, 1, 6, 1, False),
    ]

    print(f"assumed: k={args.k} -> {cpq} calls/question, "
          f"~{avg_in:.0f} in / ~{avg_out:.0f} out per call\n")
    total = 0.0
    rows = []
    for label, model, n, arms, conds, seeds, batch in plan:
        n_calls = n * cpq * arms * conds * seeds
        est = estimate(model, n_calls, int(avg_in), int(avg_out), batch=batch)
        rows.append((label, model, n_calls, batch, est.total_usd))
        total += est.total_usd

    w = max(len(r[0]) for r in rows)
    print(f"{'experiment':<{w}}  {'model':<18} {'calls':>10}  {'mode':<8} {'usd':>8}")
    print("-" * (w + 52))
    for label, model, n_calls, batch, usd in rows:
        print(f"{label:<{w}}  {model:<18} {n_calls:>10,}  "
              f"{'batch' if batch else 'standard':<8} {usd:>8.2f}")
    print("-" * (w + 52))
    print(f"{'TOTAL':<{w}}  {'':<18} {'':>10}  {'':<8} {total:>8.2f}")

    reserve = args.budget - total
    print(f"\nbudget ${args.budget:.2f}, planned ${total:.2f}, "
          f"reserve ${reserve:.2f} ({100*reserve/args.budget:.0f}%)")
    if reserve < 0:
        print("OVER BUDGET. Cut seeds, conditions, or n before running anything.")
        return 1
    if reserve < 0.25 * args.budget:
        print("WARNING: under 25% reserve. Every experiment gets re-run at least")
        print("once after a bug. Plan for that or you will run out mid-project.")
    print("\nThe output-token figure is the least certain input here. Run EA1 at")
    print("n=20 first, read the actual output_tokens from the ledger, then re-run")
    print("this planner with the measured value before committing to the design.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
