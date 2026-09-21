"""S11: is the sub-question TEMPLATE determined by the original question alone?

THE GATE ON C3. C3 claims a certificate over a generated intermediate artifact.
But if q_i = T(x) with T fixed by the original question and only the slot x
coming from evidence, then certifying the sub-question reduces to certifying the
bridge entity, which is RobustRAG applied to hop i-1 with the bridge entity as
the answer. The intermediate artifact is then a slot filler and C3 is a
relabeling, not a new object.

So measure it. Two conditions per item:

  A  question-only        : the model sees ONLY the original multi-hop question
                            and must write the next sub-question with a
                            placeholder for the unknown bridge entity
  B  evidence-conditioned : the model sees the question AND hop-0 evidence, as
                            Self-Ask does, and writes the next sub-question

Then compare the PREDICATE (template content words, slot removed) between A and
B. High agreement means the template is question-determined and C3 must be
reframed as an asymmetry result. Substantial disagreement means the evidence
genuinely shapes the template and C3 is a new object.

Swept over hop count (2, 3, 4) because the review's prediction is that
determinacy is high on 2-hop and may break on deeper chains.
"""
import argparse
import collections
import concurrent.futures as cf
import json
import os
import re
import sys
import threading

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from btp.seed import set_seed, SEED                              # noqa: E402
from btp.data import musique                                     # noqa: E402
from btp.data.naturalize import naturalize                       # noqa: E402
from btp.decompose.canonical import (canonicalize,               # noqa: E402
                                     predicate_changed, _content_words)
from btp.metrics.qa import normalize_answer                      # noqa: E402
from btp.cost import estimate, preflight, Ledger                 # noqa: E402
from btp.io import write_jsonl                                   # noqa: E402

_lock = threading.Lock()

PROMPT_A = """Break this complex question into steps.

Complex question: {question}

Write ONLY the next follow-up question needed after the first step. You do not
know the first step's answer, so write BLANK where that answer belongs.

Next follow-up question:"""

PROMPT_B = """Break this complex question into steps.

Complex question: {question}

Evidence for the first step:
{evidence}

Write ONLY the next follow-up question needed after the first step.

Next follow-up question:"""


def run_concurrent(fn, jobs, workers, desc):
    out = [None] * len(jobs)
    done = 0
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(fn, j): i for i, j in enumerate(jobs)}
        for fut in cf.as_completed(futs):
            i = futs[fut]
            try:
                out[i] = fut.result()
            except Exception as e:                       # noqa: BLE001
                out[i] = {"error": f"{type(e).__name__}: {e}"}
            with _lock:
                done += 1
                if done % 50 == 0 or done == len(jobs):
                    print(f"  {desc}: {done}/{len(jobs)}", flush=True)
    return out


def predicate(text: str, slot: str | None) -> frozenset:
    """Template content words with the slot and placeholder tokens removed."""
    p = _content_words(text)
    if slot:
        p = p - _content_words(slot)
    return p - {"blank", "step", "first", "follow", "next", "question"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--musique", default="data/musique_ans_v1.0_dev.jsonl")
    ap.add_argument("--model", default="claude-sonnet-5")
    ap.add_argument("--per-hopcount", type=int, default=30)
    ap.add_argument("--hopcounts", default="2,3,4")
    ap.add_argument("--effort", default="low")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--cap-usd", type=float, default=3.0)
    ap.add_argument("--i-accept-the-cost", action="store_true")
    ap.add_argument("--out", default="runs/s11")
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()

    set_seed(args.seed)
    hopcounts = [int(x) for x in args.hopcounts.split(",")]

    jobs = []
    for hc in hopcounts:
        items = [it for it in musique.load(args.musique, n_hops=hc, limit=None)
                 if it.supporting_paragraph(0)][: args.per_hopcount]
        print(f"{hc}-hop: {len(items)} items")
        for it in items:
            sup = it.supporting_paragraph(0)
            jobs.append({"qid": it.qid, "n_hops": hc, "cond": "A",
                         "question": it.question, "gold_slot": it.hops[0].answer,
                         "gold_next": it.hops[1].question if len(it.hops) > 1 else "",
                         "prompt": PROMPT_A.format(question=it.question)})
            jobs.append({"qid": it.qid, "n_hops": hc, "cond": "B",
                         "question": it.question, "gold_slot": it.hops[0].answer,
                         "gold_next": it.hops[1].question if len(it.hops) > 1 else "",
                         "prompt": PROMPT_B.format(question=it.question,
                                                   evidence=sup.as_chunk())})

    print(f"\n{len(jobs)} calls ({len(jobs)//2} items x 2 conditions)")
    est = estimate(args.model, len(jobs), 200, 30, batch=False)
    preflight(est, args.cap_usd, override=args.i_accept_the_cost)

    from btp.models.anthropic_backbone import AnthropicBackbone
    ledger = Ledger(os.path.join(args.out, "spend.jsonl"))
    llm = AnthropicBackbone(model=args.model, effort=args.effort,
                            max_new_tokens=64, ledger=ledger, tag="s11")

    def do(j):
        out = llm.generate(j["prompt"], max_new_tokens=64)[0]
        return {**{k: v for k, v in j.items() if k != "prompt"},
                "sub_question": out.split("\n")[0].strip()}

    rows = run_concurrent(do, jobs, args.workers, "S11")
    write_jsonl(os.path.join(args.out, "rows.jsonl"), [r for r in rows if r])
    ok = [r for r in rows if r and "error" not in r]

    by = collections.defaultdict(dict)
    for r in ok:
        by[(r["qid"], r["n_hops"])][r["cond"]] = r

    print(f"\n=== template determinacy: does hop-0 EVIDENCE change the template? ===")
    print(f"  {'hops':>5} {'n':>4} {'template differs':>17} {'slot present in B':>19}")
    summary, detail = [], []
    for hc in hopcounts:
        pairs = [(k, v) for k, v in by.items() if k[1] == hc
                 and "A" in v and "B" in v]
        if not pairs:
            continue
        diff = 0
        slot_in_b = 0
        for (qid, _), v in pairs:
            gold_slot = v["A"]["gold_slot"]
            ca = canonicalize(v["A"]["sub_question"], gold_slot=gold_slot)
            cb = canonicalize(v["B"]["sub_question"], gold_slot=gold_slot)
            pa = predicate(v["A"]["sub_question"], ca.slot)
            pb = predicate(v["B"]["sub_question"], cb.slot)
            inter, union = len(pa & pb), len(pa | pb)
            jac = inter / union if union else 1.0
            changed = jac < 0.5
            diff += changed
            has_slot = normalize_answer(gold_slot) in normalize_answer(
                v["B"]["sub_question"])
            slot_in_b += has_slot
            detail.append({"qid": qid, "n_hops": hc,
                           "A": v["A"]["sub_question"], "B": v["B"]["sub_question"],
                           "gold_slot": gold_slot, "jaccard": round(jac, 3),
                           "template_changed": changed, "slot_in_B": has_slot})
        n = len(pairs)
        summary.append({"n_hops": hc, "n": n,
                        "frac_template_changed": diff / n,
                        "frac_slot_in_B": slot_in_b / n})
        print(f"  {hc:>5} {n:>4} {diff/n:>17.2f} {slot_in_b/n:>19.2f}")

    os.makedirs("results/s11", exist_ok=True)
    json.dump({"config": vars(args), "summary": summary, "detail": detail},
              open("results/s11/template_determinacy.json", "w"), indent=1)

    print("\n=== examples where the template DID change ===")
    shown = 0
    for d in detail:
        if d["template_changed"]:
            print(f"  [{d['n_hops']}-hop jac={d['jaccard']}]")
            print(f"    A (question only) : {d['A'][:88]!r}")
            print(f"    B (with evidence) : {d['B'][:88]!r}")
            shown += 1
            if shown >= 5:
                break
    if not shown:
        print("  (none)")

    print("\n=== examples where it did NOT change ===")
    shown = 0
    for d in detail:
        if not d["template_changed"]:
            print(f"  [{d['n_hops']}-hop jac={d['jaccard']}]")
            print(f"    A: {d['A'][:88]!r}")
            print(f"    B: {d['B'][:88]!r}")
            shown += 1
            if shown >= 3:
                break

    overall = sum(s["frac_template_changed"] * s["n"] for s in summary) / \
        sum(s["n"] for s in summary)
    print(f"\n=== GATE ===")
    print(f"  overall template-change rate: {overall:.3f}")
    if overall < 0.05:
        print("  UNDER 5%: the template is question-determined. C3 reduces to")
        print("  certifying the bridge entity, i.e. RobustRAG on hop i-1.")
        print("  Reframe C3 as the ASYMMETRY result, do not claim a new object.")
    elif overall < 0.20:
        print("  5-20%: mostly question-determined. C3's new-object claim is weak;")
        print("  the asymmetry framing is safer and the evidence channel is a")
        print("  secondary finding worth a subsection.")
    else:
        print("  OVER 20%: evidence genuinely shapes the template. C3's new-object")
        print("  claim survives and should be evaluated where the rate is highest.")
    print("\n=== measured spend ===")
    print(ledger.report())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
