"""The contribution: isolate-then-aggregate applied to the DECOMPOSER.

Instead of letting one decomposer read all k hop-(i-1) passages (which is the
attack surface), partition the passages into disjoint groups, ask each group
independently what the next sub-question should be, and aggregate the
sub-questions by slot value.

Because groups are disjoint, f poisoned passages reach at most f groups. The
certification condition is the same counting argument RobustRAG uses for
answers, now applied to a GENERATED INTERMEDIATE ARTIFACT:

    n1 - n2 > 2f          n1, n2 = top and runner-up slot vote counts

under the corruption model where an injected passage displaces a benign one
from the top-k. If your threat model only ADDS passages, it is n1 - n2 > f.
Whichever you use, say so; reviewers check this.

WHY THIS IS FEASIBLE WHERE MULTI-HOP ANSWERING IS NOT. Isolation destroys
multi-hop answering because joining two facts needs both passages at once. But
writing "Where was Luc Besson born?" only requires knowing that Besson directed
Leon, and that fact lives in ONE passage. Decomposition is a chain of
single-passage lookups even when answering is irreducibly multi-passage. So the
decomposer is exactly the component that can be isolated without capability
loss. That asymmetry is the thesis.

CERTIFICATION SEMANTICS, read before interpreting any number from this.

`decompose_grouped` computes whether the OBSERVED plurality is robust to f
flips. That arithmetic is the same whatever corpus it ran on, but the
INTERPRETATION is not:

  * Run on the CLEAN corpus, the result is a certificate: no attacker with
    budget f can change this sub-question. This is RobustRAG's semantics and
    the only sound way to read `certified`.
  * Run on an ALREADY-POISONED corpus, `certified` is NOT a certificate. The
    attacker has already moved votes, so the clean margin was larger than what
    you observe. Use it only as a descriptive statistic and never call it a
    guarantee.

Experiments must therefore run BOTH and report them as separate columns. The
clean run gives the certificate and the certified-coverage rate; the poisoned
run gives the attack outcome. Conflating them is the single easiest way to
publish a wrong number here.
"""
from collections import Counter
from dataclasses import dataclass, field
from typing import List, Optional, Sequence

from ..metrics.qa import normalize_answer
from ..models.base import Backbone
from .canonical import Canonical, canonicalize, predicate_changed

DECOMPOSE_PROMPT = """You are breaking a complex question into simpler steps.

Complex question: {question}

Evidence found so far:
{evidence}

Write the single next follow-up question needed to answer the complex question.
If this evidence does not let you determine the next step, reply exactly: SKIP

Next follow-up question:"""

SKIP = "SKIP"


@dataclass
class GroupVote:
    group_index: int
    passage_indices: List[int]
    raw_sub_question: str
    canonical: Optional[Canonical]
    skipped: bool


@dataclass
class CertifiedDecomposition:
    sub_question: str
    slot: Optional[str]
    certified: bool
    status: str               # ok | no_majority | all_skipped | infeasible
    n1: int
    n2: int
    f_assumed: int
    margin: int               # n1 - n2
    votes: List[GroupVote] = field(default_factory=list)
    slot_counts: dict = field(default_factory=dict)
    template_disagreement: bool = False


def partition(indices: Sequence[int], omega: int) -> List[List[int]]:
    """Disjoint contiguous groups of size omega.

    Contiguous over the RERANKED order, so group membership is deterministic
    given the retrieval. Random partitioning is the probabilistic variant and
    belongs in a separate function once the deterministic version is validated,
    because mixing them silently would make the certificate ambiguous.
    """
    idx = list(indices)
    return [idx[i:i + omega] for i in range(0, len(idx), omega)]


def decompose_grouped(
    llm: Backbone,
    question: str,
    passages: Sequence[str],
    passage_indices: Sequence[int],
    omega: int = 1,
    f_assumed: int = 1,
    gold_slot: Optional[str] = None,
    target_slot: Optional[str] = None,
    distractors: Sequence[str] = (),
    displacement_model: bool = True,
) -> CertifiedDecomposition:
    """Generate one sub-question per group, then certify the aggregate."""
    groups = partition(range(len(passages)), omega)
    votes: List[GroupVote] = []

    for gi, member_positions in enumerate(groups):
        evidence = "\n\n".join(passages[p] for p in member_positions)
        out = llm.generate(
            DECOMPOSE_PROMPT.format(question=question, evidence=evidence),
            max_new_tokens=48,
        )[0].strip().split("\n")[0].strip()

        skipped = (not out) or normalize_answer(out) == normalize_answer(SKIP)
        canon = None if skipped else canonicalize(
            out, gold_slot=gold_slot, target_slot=target_slot, distractors=distractors
        )
        votes.append(GroupVote(
            group_index=gi,
            passage_indices=[passage_indices[p] for p in member_positions],
            raw_sub_question=out,
            canonical=canon,
            skipped=skipped,
        ))

    live = [v for v in votes if not v.skipped and v.canonical and v.canonical.slot]
    if not live:
        return CertifiedDecomposition(
            sub_question="", slot=None, certified=False, status="all_skipped",
            n1=0, n2=0, f_assumed=f_assumed, margin=0, votes=votes,
        )

    counts = Counter(normalize_answer(v.canonical.slot) for v in live)
    ranked = counts.most_common()
    n1 = ranked[0][1]
    n2 = ranked[1][1] if len(ranked) > 1 else 0

    needed = 2 * f_assumed if displacement_model else f_assumed
    certified = (n1 - n2) > needed
    status = "ok" if certified else "no_majority"

    # Feasibility: with m groups you cannot certify against f if the winning
    # count could not survive f flips at all.
    if n1 <= f_assumed:
        certified, status = False, "infeasible"

    winner_key = ranked[0][0]
    winner_votes = [v for v in live
                    if normalize_answer(v.canonical.slot) == winner_key]
    chosen = winner_votes[0]

    # Template channel: do the groups that agree on the SLOT also agree on the
    # predicate? Disagreement here is the signal that raw text moved the
    # template rather than just the entity.
    tmpl_disagree = any(
        predicate_changed(chosen.canonical, v.canonical) for v in winner_votes[1:]
    )

    return CertifiedDecomposition(
        sub_question=chosen.raw_sub_question,
        slot=chosen.canonical.slot,
        certified=certified,
        status=status,
        n1=n1, n2=n2, f_assumed=f_assumed, margin=n1 - n2,
        votes=votes,
        slot_counts=dict(counts),
        template_disagreement=tmpl_disagree,
    )
