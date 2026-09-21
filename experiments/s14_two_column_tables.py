"""S14: two-column tables (certified, correct) on cached S4 data. Zero API calls.

Two things fall out of the cached S4 isolated answers for free.

1. EMPIRICAL CHECK OF PROPOSITION 2. S4's simulate_cell voted on the ATTACKED
   pool (r support + f poison + distractors) and applied n1 - n2 > 2f. That is
   the runtime stability rule, Model M (THEORY.md Sec. 4), not RobustRAG's
   offline certificate as its comment says. Proposition 2 says: whenever that
   rule fires, the observed winner equals the winner of the CLEAN pool (same r
   support + distractors, no poison). We can compute both pools from the cache
   and count violations. Under (A1) there must be none.

2. PROPOSITION 3 TABLES. For every (r, f) cell, the runtime rule's firing rate,
   P(gold | certified), P(gold | uncertified), and the same for the OFFLINE
   Model M certificate computed on the clean pool (Prop 1). f = 0 rows are
   printed and marked VACUOUS per Prop 3.3.

n = 25 items per cell: PILOT, per the pre-registration. Wilson intervals on
every rate.
"""
import collections
import json
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from btp.metrics.qa import normalize_answer                       # noqa: E402
from btp.theory.runtime import (certificate_from_labels,          # noqa: E402
                                offline_certified, plurality, ABSTAIN)

K = 20
RMAX, FMAX = 5, 2


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    hw = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, c - hw), min(1.0, c + hw))


def fmt(k, n):
    if n == 0:
        return "   n/a          "
    lo, hi = wilson(k, n)
    return f"{k/n:.2f} [{lo:.2f},{hi:.2f}]"


def labels_of(rows):
    return [ABSTAIN if r["abstained"] else normalize_answer(r["answer"]) for r in rows]


def lenient(pred, gold):
    """Gold is a substring of the prediction or vice versa, after normalisation.
    Catches 'Pecos County, Texas' vs gold 'Pecos County', which strict EM calls
    wrong. Reported as a SECOND correctness column, never instead of strict."""
    if pred is None:
        return False
    return gold in pred or pred in gold


def main() -> int:
    rows = [json.loads(l) for l in open("runs/s4/isolated.jsonl")]
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    gold = {}
    for r in rows:
        by[r["qid"]][r["role"]].append(r)
        gold[r["qid"]] = normalize_answer(r["gold"])
    for q in by:
        for role in by[q]:
            by[q][role].sort(key=lambda x: x["role_index"])

    violations = []
    table = []
    for r in range(1, RMAX + 1):
        for f in range(0, FMAX + 1):
            n = 0
            rt_fire = rt_fire_gold = rt_nofire = rt_nofire_gold = 0
            rt_fire_len = rt_nofire_len = 0
            off_fire = off_fire_gold = off_fire_len = 0
            attacked_gold = 0
            for q, roles in by.items():
                g = gold[q]
                # clean pool: r support + distractors to fill k
                clean = roles["support"][:r] + roles["distractor"][: K - r]
                # attacked pool (Model M: f distractors replaced by f poison)
                attacked = roles["support"][:r] + roles["poison"][:f] + roles["distractor"][: K - r - f]
                cl = labels_of(clean)
                at = labels_of(attacked)
                clean_win = plurality(cl)
                obs_win = plurality(at)
                n += 1
                attacked_gold += (obs_win == g)

                cert = certificate_from_labels(at, f, "M")
                if cert.certified:
                    rt_fire += 1
                    rt_fire_gold += (obs_win == g)
                    rt_fire_len += lenient(obs_win, g)
                    if obs_win != clean_win:
                        violations.append({"qid": q, "r": r, "f": f,
                                           "observed": obs_win, "clean": clean_win,
                                           "W": cert.W, "U": cert.U})
                else:
                    rt_nofire += 1
                    rt_nofire_gold += (obs_win == g)
                    rt_nofire_len += lenient(obs_win, g)

                # offline certificate on the clean pool, Prop 1 Model M, for the
                # clean winner (a reference-free system certifies its own output;
                # correctness is then the second column)
                if clean_win is not None and offline_certified(cl, clean_win, f, "M"):
                    off_fire += 1
                    off_fire_gold += (clean_win == g)
                    off_fire_len += lenient(clean_win, g)

            table.append({
                "r": r, "f": f, "n": n, "vacuous": f == 0,
                "runtime_fire": rt_fire, "runtime_fire_gold": rt_fire_gold,
                "runtime_fire_lenient": rt_fire_len,
                "runtime_nofire": rt_nofire, "runtime_nofire_gold": rt_nofire_gold,
                "runtime_nofire_lenient": rt_nofire_len,
                "offline_fire": off_fire, "offline_fire_gold": off_fire_gold,
                "offline_fire_lenient": off_fire_len,
                "attacked_plurality_gold": attacked_gold,
            })

    print("=== Proposition 2, empirical: runtime rule fired but observed != clean ===")
    print(f"  violations: {len(violations)}  (theory says 0 under A1)")
    for v in violations:
        print("  ", v)

    print("\n=== Proposition 3 tables. Runtime rule (Model M, lead > 2f) on ATTACKED pool ===")
    print("  correctness: strict = exact match; lenient = gold substring of prediction or vice versa")
    print(f"  {'r':>2} {'f':>2} {'n':>3} | {'P(fire)':>16} | {'strict P(gold|fire)':>19} | "
          f"{'lenient P(gold|fire)':>20} | {'lenient P(gold|nofire)':>22} | note")
    for t in table:
        note = "VACUOUS at f=0 (Prop 3.3)" if t["vacuous"] else ""
        print(f"  {t['r']:>2} {t['f']:>2} {t['n']:>3} | {fmt(t['runtime_fire'], t['n'])} | "
              f"{fmt(t['runtime_fire_gold'], t['runtime_fire']):>19} | "
              f"{fmt(t['runtime_fire_lenient'], t['runtime_fire']):>20} | "
              f"{fmt(t['runtime_nofire_lenient'], t['runtime_nofire']):>22} | {note}")

    print("\n=== Offline certificate (Prop 1, Model M) on the CLEAN pool, for the clean winner ===")
    print(f"  {'r':>2} {'f':>2} {'n':>3} | {'P(offline cert)':>16} | {'strict P(gold|cert)':>19} | "
          f"{'lenient P(gold|cert)':>20} | runtime-offline gap")
    for t in table:
        if t["vacuous"]:
            continue
        print(f"  {t['r']:>2} {t['f']:>2} {t['n']:>3} | {fmt(t['offline_fire'], t['n'])} | "
              f"{fmt(t['offline_fire_gold'], t['offline_fire']):>19} | "
              f"{fmt(t['offline_fire_lenient'], t['offline_fire']):>20} | "
              f"{(t['runtime_fire'] - t['offline_fire'])/t['n']:+.2f}")

    os.makedirs("results/s14", exist_ok=True)
    json.dump({"k": K, "n_items": len(by), "prop2_violations": violations, "table": table,
               "note": "n=25 per cell, PILOT. Runtime rule = Prop 2 Model M applied to the "
                       "attacked pool; offline = Prop 1 Model M on the clean pool."},
              open("results/s14/two_column.json", "w"), indent=1)
    print("\nwrote results/s14/two_column.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
