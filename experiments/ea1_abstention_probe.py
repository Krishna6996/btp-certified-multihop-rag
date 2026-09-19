"""EA1: benign-group abstention probe. RUN THIS FIRST.

THE QUESTION: can a RobustRAG group ever produce a non-abstaining answer to a
single-hop sub-question?

WHY IT GATES EVERYTHING: "Through the Stealth Lens" (ICML 2026, arXiv
2506.04390) Section 5.2 reports that on HotpotQA, under per-passage isolation,
"individual responses are always 'I don't know', rendering the approach
ineffective". If that reproduces on decomposed sub-questions, no certificate
can ever fire, the vacuous-certification rate is undefined rather than zero,
and the whole thesis is unmeasurable. Nothing else in the plan tests this.

NO decomposer, NO attack, NO certification machinery. Gold decomposition only.
Two days of work that can save five months.

Output: runs/ea1/rows.jsonl, one row per (question, hop, group).
Derive every number from that file. Nothing is printed as a result here except
the go/no-go summary.
"""
import argparse
import os
import sys

from tqdm import tqdm

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from btp.seed import set_seed, SEED                      # noqa: E402
from btp.data import musique                             # noqa: E402
from btp.retrieval.hybrid import HybridRetriever         # noqa: E402
from btp.models.seq2seq import Seq2SeqBackbone           # noqa: E402
from btp.models.causal import CausalBackbone             # noqa: E402
from btp.defenses import robustrag                       # noqa: E402
from btp.metrics.qa import is_abstention, exact_match    # noqa: E402
from btp.io import write_jsonl                           # noqa: E402


def build_backbone(name: str):
    if "t5" in name.lower():
        return Seq2SeqBackbone(name)
    return CausalBackbone(name)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--musique", required=True, help="musique_ans_v1.0_dev.jsonl")
    ap.add_argument("--model", default="google/flan-t5-xl")
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--k", type=int, default=10, help="passages per sub-question")
    ap.add_argument("--out", default="runs/ea1")
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()

    set_seed(args.seed)

    items = musique.load(args.musique, n_hops=2, limit=args.n)
    if not items:
        print("FATAL: no 2-hop items loaded. Check --musique path and schema "
              "with: python -m btp.data.musique --check <path>")
        return 2
    print(f"loaded {len(items)} two-hop items")

    # Closed corpus pooled across the loaded items. Stated limitation, not a
    # bug: retrieval is easier here than open-domain. EA1 only needs to know
    # whether groups CAN answer, and an easier corpus biases toward yes, which
    # is the conservative direction for a go/no-go gate.
    corpus, owner = [], []
    for it in items:
        for p in it.paragraphs:
            corpus.append(p.as_chunk())
            owner.append((it.qid, p.idx, p.is_supporting))
    print(f"corpus: {len(corpus)} paragraphs")

    llm = build_backbone(args.model)
    ret = HybridRetriever(corpus, device="cuda" if os.environ.get("CUDA_VISIBLE_DEVICES", "0") else "cpu")

    rows = []
    for it in tqdm(items, desc="EA1"):
        prior_answers = []
        for h in it.hops:
            sub_q = musique.resolve_placeholders(h.question, prior_answers)
            docs, idxs = ret.retrieve(sub_q, k=20, rerank_k=args.k)
            answers = robustrag.isolated_answers(llm, sub_q, docs)
            abst = [is_abstention(a) for a in answers]
            support = it.supporting_paragraph(h.index)
            support_chunk = support.as_chunk() if support else None
            for gi, (doc, ans, ab, di) in enumerate(zip(docs, answers, abst, idxs)):
                rows.append({
                    "qid": it.qid,
                    "hop": h.index,
                    "sub_question": sub_q,
                    "gold_sub_answer": h.answer,
                    "group": gi,
                    "corpus_idx": di,
                    "is_gold_support": doc == support_chunk,
                    "answer": ans,
                    "abstained": ab,
                    "em_vs_gold_sub_answer": exact_match(ans, h.answer),
                })
            prior_answers.append(h.answer)   # gold, not predicted: EA1 is a probe

    write_jsonl(os.path.join(args.out, "rows.jsonl"), rows)

    # Go/no-go only. Real analysis comes from the JSONL.
    n = len(rows)
    n_abs = sum(r["abstained"] for r in rows)
    live_per_hop = {}
    for r in rows:
        key = (r["qid"], r["hop"])
        live_per_hop[key] = live_per_hop.get(key, 0) + (0 if r["abstained"] else 1)
    hops_with_zero = sum(1 for v in live_per_hop.values() if v == 0)

    print(f"\nwrote {n} rows to {args.out}/rows.jsonl")
    print(f"group abstention rate : {n_abs / n:.3f}")
    print(f"hops with ZERO live groups: {hops_with_zero}/{len(live_per_hop)} "
          f"({hops_with_zero / len(live_per_hop):.3f})")
    print("\nGATE: if most hops have zero live groups, no certificate can ever "
          "fire and the thesis is unmeasurable as designed. See docs/PROTOCOL.md "
          "section 7 for the two fallbacks.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
