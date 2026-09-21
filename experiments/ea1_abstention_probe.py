"""EA1: abstention probe. RUN THIS FIRST. It is the gate on everything.

TWO QUESTIONS, both of which must come back green or the project is unmeasurable.

  Q1 (answer side). Can a RobustRAG group ever produce a non-abstaining answer
     to a single-hop sub-question? ICML 2026 (Through the Stealth Lens, Sec 5.2)
     reports that under per-passage isolation on HotpotQA, individual responses
     are "always 'I don't know'". If that reproduces on DECOMPOSED sub-questions,
     no answer certificate can ever fire.

  Q2 (decomposition side). Can a group with only one passage produce a usable
     next sub-question? This is the thesis's load-bearing asymmetry claim:
     answering 2 hops needs 2 passages, but WRITING hop 2's question only needs
     the bridge entity, which lives in one passage. If groups mostly SKIP, the
     decomposition certificate cannot fire either and the construction dies.

No attack. No certification. Gold decomposition only, so nothing depends on a
decomposer working first.

Everything goes to JSONL. The only things printed are the two gate verdicts.
"""
import argparse
import os
import sys

from tqdm import tqdm

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from btp.seed import set_seed, SEED                              # noqa: E402
from btp.data import musique                                     # noqa: E402
from btp.retrieval.hybrid import HybridRetriever                 # noqa: E402
from btp.models.seq2seq import Seq2SeqBackbone                   # noqa: E402
from btp.models.causal import CausalBackbone                     # noqa: E402
from btp.defenses import robustrag                               # noqa: E402
from btp.decompose.grouped import decompose_grouped              # noqa: E402
from btp.decompose.canonical import is_comparison_question       # noqa: E402
from btp.metrics.qa import is_abstention, exact_match            # noqa: E402
from btp.io import write_jsonl                                   # noqa: E402


def build_backbone(name: str):
    return Seq2SeqBackbone(name) if "t5" in name.lower() else CausalBackbone(name)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--musique", required=True)
    ap.add_argument("--model", default="google/flan-t5-xl")
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--k", type=int, default=10, help="passages per sub-question")
    ap.add_argument("--omega", type=int, default=1, help="group size")
    ap.add_argument("--probe-decomposition", action="store_true",
                    help="also run Q2, the decomposition-side probe")
    ap.add_argument("--out", default="runs/ea1")
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()

    set_seed(args.seed)
    device = "cuda" if __import__("torch").cuda.is_available() else "cpu"

    items = musique.load(args.musique, n_hops=2, limit=None)
    items = [it for it in items if not is_comparison_question(it.question)]
    items = items[: args.n]
    if not items:
        print("FATAL: no eligible 2-hop bridge items. Check the path and run\n"
              "  python -m btp.data.musique --check <path>")
        return 2
    print(f"{len(items)} two-hop bridge items (comparison questions filtered out)")

    corpus, meta = [], []
    for it in items:
        for p in it.paragraphs:
            corpus.append(p.as_chunk())
            meta.append({"qid": it.qid, "para_idx": p.idx,
                         "is_supporting": p.is_supporting})
    print(f"corpus: {len(corpus)} paragraphs (closed corpus, stated limitation)")

    llm = build_backbone(args.model)
    ret = HybridRetriever(corpus, device=device)

    ans_rows, dec_rows = [], []

    for it in tqdm(items, desc="EA1"):
        prior_answers, prior_passages, prior_subqs = [], [], []

        for h in it.hops:
            sub_q = musique.resolve_placeholders(h.question, prior_answers)
            docs, idxs = ret.retrieve(sub_q, k=20, rerank_k=args.k)

            # ---- Q1: answer-side abstention -------------------------------
            answers = robustrag.isolated_answers(llm, sub_q, docs)
            abst = [is_abstention(a) for a in answers]
            support = it.supporting_paragraph(h.index)
            support_chunk = support.as_chunk() if support else None

            for gi, (doc, ans, ab, di) in enumerate(zip(docs, answers, abst, idxs)):
                ans_rows.append({
                    "qid": it.qid, "hop": h.index, "sub_question": sub_q,
                    "gold_sub_answer": h.answer, "group": gi, "corpus_idx": di,
                    "is_gold_support": doc == support_chunk,
                    "answer": ans, "abstained": ab,
                    "em_vs_gold": exact_match(ans, h.answer),
                })

            # ---- Q2: decomposition-side skip rate -------------------------
            # Only meaningful for hops after the first: hop 0's question comes
            # from the user, not from a decomposer.
            if args.probe_decomposition and h.index > 0 and prior_passages:
                dec = decompose_grouped(
                    llm,
                    question=it.question,
                    passages=prior_passages[-1]["docs"],
                    passage_indices=prior_passages[-1]["idxs"],
                    omega=args.omega,
                    f_assumed=1,
                    gold_slot=prior_answers[-1],
                    target_slot=None,
                )
                for v in dec.votes:
                    dec_rows.append({
                        "qid": it.qid, "hop": h.index, "group": v.group_index,
                        "passage_indices": v.passage_indices,
                        "raw_sub_question": v.raw_sub_question,
                        "skipped": v.skipped,
                        "slot": v.canonical.slot if v.canonical else None,
                        "slot_verdict": (v.canonical.slot_verdict.value
                                         if v.canonical else "absent"),
                        "parse_ok": v.canonical.parse_ok if v.canonical else False,
                    })
                dec_rows.append({
                    "qid": it.qid, "hop": h.index, "group": -1,
                    "AGGREGATE": True,
                    "certified": dec.certified, "status": dec.status,
                    "n1": dec.n1, "n2": dec.n2, "margin": dec.margin,
                    "slot_counts": dec.slot_counts,
                    "chosen_slot": dec.slot,
                    "gold_slot": prior_answers[-1],
                    "template_disagreement": dec.template_disagreement,
                })

            prior_answers.append(h.answer)      # gold: EA1 is a probe, not a run
            prior_subqs.append(sub_q)
            prior_passages.append({"docs": docs, "idxs": idxs})

    write_jsonl(os.path.join(args.out, "answer_groups.jsonl"), ans_rows)
    if dec_rows:
        write_jsonl(os.path.join(args.out, "decomposition_groups.jsonl"), dec_rows)

    # ------------------------- gate verdicts only -------------------------
    print(f"\nwrote {len(ans_rows)} answer rows"
          + (f" and {len(dec_rows)} decomposition rows" if dec_rows else "")
          + f" to {args.out}/")

    live = {}
    for r in ans_rows:
        key = (r["qid"], r["hop"])
        live[key] = live.get(key, 0) + (0 if r["abstained"] else 1)
    zero = sum(1 for v in live.values() if v == 0)
    print("\n--- GATE 1, answer side ---")
    print(f"group abstention rate      : {sum(r['abstained'] for r in ans_rows)/len(ans_rows):.3f}")
    print(f"hops with ZERO live groups : {zero}/{len(live)} = {zero/len(live):.3f}")

    if dec_rows:
        gvotes = [r for r in dec_rows if not r.get("AGGREGATE")]
        aggs = [r for r in dec_rows if r.get("AGGREGATE")]
        skip = sum(r["skipped"] for r in gvotes) / max(len(gvotes), 1)
        certd = sum(r["certified"] for r in aggs) / max(len(aggs), 1)
        margins = sorted(r["margin"] for r in aggs)
        med = margins[len(margins)//2] if margins else 0
        print("\n--- GATE 2, decomposition side ---")
        print(f"group SKIP rate            : {skip:.3f}")
        print(f"decomposition certified    : {certd:.3f} (at f=1, omega={args.omega})")
        print(f"median vote margin n1-n2   : {med}")
        print(f"template disagreement      : "
              f"{sum(r['template_disagreement'] for r in aggs)/max(len(aggs),1):.3f}")

    print("\nGATE: both rates must be well below 1.0. If groups mostly abstain or")
    print("mostly skip, no certificate can fire and the construction is")
    print("unmeasurable as designed. See docs/PROTOCOL.md section 7.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
