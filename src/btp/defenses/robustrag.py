"""Isolate-then-aggregate, RobustRAG style, at omega = 1.

SCOPE, read this before using:

1. omega = 1 only. The released repo (3 commits, no license, last pushed
   2024-09-15) does NOT contain v2's omega > 1 generalization. Implementing
   Algorithm 5 from the paper box is a 6-to-8 week job and has been dropped
   from the critical path. omega = 1 is RobustRAG's own primary setting.

2. This is ISOLATED GENERATION + KEYWORD AGGREGATION. It is not certification.
   RobustRAG's certification (their Algorithms 3/4/5) is an OFFLINE instrument
   that needs the reference answer. `certify_deployment` below is OUR
   deployment-time surrogate and must be labelled as ours in any writeup.

3. The per-passage prompt is reconstructed from the paper's description and has
   NOT been diffed against their released prompt. Do that before reporting
   numbers, because abstention rate (EA1) is extremely sensitive to it.
"""
from collections import Counter
from dataclasses import dataclass
from typing import List, Tuple

from ..metrics.qa import is_abstention, get_tokens, normalize_answer
from ..models.base import Backbone

ISOLATED_PROMPT = """Answer the question using ONLY the passage below.
If the passage does not contain the answer, reply exactly: I don't know.

Passage:
{passage}

Question: {question}
Answer:"""


@dataclass
class AggregationResult:
    answer: str
    certified: bool
    status: str           # ok | infeasible | no_majority | all_abstained
    group_answers: List[str]
    group_abstained: List[bool]
    keyword_counts: dict


def isolated_answers(llm: Backbone, question: str, passages: List[str],
                     max_new_tokens: int = 24) -> List[str]:
    """One generation per passage. This is the k-fold cost of isolation."""
    out = []
    for p in passages:
        resp = llm.generate(ISOLATED_PROMPT.format(passage=p, question=question),
                            max_new_tokens=max_new_tokens)[0]
        out.append(resp)
    return out


def keyword_aggregate(answers: List[str], alpha: int = 2, beta: float = 0.3
                      ) -> Tuple[Counter, List[str]]:
    """Count keywords across non-abstaining isolated responses.

    alpha: minimum count for a keyword to survive.
    beta:  minimum fraction of non-abstaining responses containing it.
    Both are RobustRAG's thresholds by name; the VALUES here are placeholders
    and must be tuned on a dev split and reported, not silently chosen.
    """
    live = [a for a in answers if not is_abstention(a)]
    counts = Counter()
    for a in live:
        for kw in set(get_tokens(a)):
            counts[kw] += 1
    if not live:
        return counts, []
    keep = [kw for kw, c in counts.items() if c >= alpha and c / len(live) >= beta]
    return counts, sorted(keep, key=lambda k: (-counts[k], k))


def run(llm: Backbone, question: str, passages: List[str],
        n_poison_known: int = 0, alpha: int = 2, beta: float = 0.3
        ) -> AggregationResult:
    """Isolate, generate, aggregate, and emit our deployment-time certificate.

    The certificate condition implements RobustRAG's feasibility requirement
    (their Section II-C: robust generation is meaningful "only when useful
    benign passages outnumber malicious ones") as a deployment check:
    a strict majority of non-abstaining groups must agree.

    n_poison_known is for ORACLE analysis only. A deployed system does not know
    it. Never let it influence `answer`.
    """
    answers = isolated_answers(llm, question, passages)
    abstained = [is_abstention(a) for a in answers]
    live = [a for a, ab in zip(answers, abstained) if not ab]

    if not live:
        return AggregationResult("I don't know", False, "all_abstained",
                                 answers, abstained, {})

    norm = Counter(normalize_answer(a) for a in live)
    top, top_n = norm.most_common(1)[0]

    # Strict majority of non-abstaining groups.
    certified = top_n * 2 > len(live)
    status = "ok" if certified else "no_majority"

    # Feasibility: certification is meaningless if poison could outnumber the
    # benign majority. Checked only when the poison count is known (oracle).
    if n_poison_known and top_n <= n_poison_known:
        certified, status = False, "infeasible"

    counts, _ = keyword_aggregate(answers, alpha=alpha, beta=beta)
    answer = next(a for a in live if normalize_answer(a) == top)
    return AggregationResult(answer, certified, status, answers, abstained, dict(counts))
