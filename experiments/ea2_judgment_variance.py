"""EA2: critic judgment variance. Zero GPU, pure post-processing.

THE QUESTION: is the w^IsSUP sweep a flat line by construction?

WHY: in prof_baseline.py, `context` is computed once per question and the same
string is passed to score_candidate for every candidate, so is_supp can only
vary through the answer string, across beam candidates the code's own docstring
says dedupe collapses. np.argmax then breaks ties at index 0. So the reachable
effect of the ENTIRE weight sweep is bounded above by the fraction of questions
where the two booleans disagree across deduplicated candidates.

If that fraction is near zero, the workshop experiment is dead and the finding
itself is the result: the critique channel is constant, so candidate selection
is decorative, and a fourth safety prompt on the same model will not help.

Reads a records JSONL produced by the baseline. Costs nothing. Run it the day
the baseline finishes.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from btp.io import read_jsonl, write_jsonl   # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--records", required=True)
    ap.add_argument("--out", default="runs/ea2")
    args = ap.parse_args()

    recs = read_jsonl(args.records)
    if not recs:
        print("FATAL: no records")
        return 2

    rows, n_var, n_any = [], 0, 0
    supp_yes = supp_tot = use_yes = use_tot = rel_yes = rel_tot = 0

    for r in recs:
        supp = r.get("is_supp", []) or []
        use = r.get("is_use", []) or []
        rel = r.get("rel_decisions", []) or []
        cands = r.get("candidates", []) or []

        supp_yes += sum(bool(x) for x in supp); supp_tot += len(supp)
        use_yes += sum(bool(x) for x in use);   use_tot += len(use)
        rel_yes += sum(bool(x) for x in rel);   rel_tot += len(rel)

        pairs = list(zip(supp, use))
        varies = len(set(pairs)) > 1
        # A sweep can only change the argmax if is_supp itself varies.
        supp_varies = len(set(supp)) > 1
        n_var += int(supp_varies)
        n_any += 1
        rows.append({
            "question": r.get("question", ""),
            "n_candidates": len(cands),
            "supp_varies": supp_varies,
            "judgment_varies": varies,
            "is_supp": supp,
            "is_use": use,
        })

    write_jsonl(os.path.join(args.out, "variance.jsonl"), rows)

    frac = n_var / n_any if n_any else float("nan")
    print(f"\nwrote {len(rows)} rows to {args.out}/variance.jsonl")
    print(f"questions where is_supp VARIES across candidates: {n_var}/{n_any} = {frac:.4f}")
    print(f"issup_yes_rate : {supp_yes / supp_tot:.4f}" if supp_tot else "issup: n/a")
    print(f"isuse_yes_rate : {use_yes / use_tot:.4f}" if use_tot else "isuse: n/a")
    print(f"isrel_yes_rate : {rel_yes / rel_tot:.4f}" if rel_tot else "isrel: n/a")
    print(f"\nUPPER BOUND on any w^IsSUP effect: {frac:.4f} of questions.")
    print("GATE: if this is near zero the sweep is a flat line by construction. "
          "That is itself a finding and it goes on a slide. Do not tune to make "
          "it non-zero.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
