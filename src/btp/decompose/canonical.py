"""Canonicalising a generated sub-question so it can be voted on.

THE PROBLEM. Isolate-then-aggregate needs to count votes. Answers are short
strings and vote naturally. Sub-questions are sentences, and a decomposer
legitimately rephrases ("Where was X born?" / "What is X's birthplace?"), so
string equality is useless as a vote key.

THE REDUCTION. A bridge sub-question factorises as

    q_i = T(x)

    T = the template, e.g. "Where was ___ born?"
        determined by the ORIGINAL question, which is trusted user input.
    x = the slot, e.g. "Luc Besson"
        determined by hop-(i-1) evidence, which is attacker-controlled.

So vote on the SLOT. That turns question-aggregation into short-string
aggregation, which the existing machinery already handles.

TWO CHANNELS, and you must measure both. The slot is the obvious one. But when
raw retrieved text reaches the decomposer it can also corrupt the TEMPLATE
("Where was X born?" -> "Where did X die?"). Slot-only certification misses
that. `classify` reports them separately, because whether template corruption
actually happens is the load-bearing empirical question for the whole
construction: if it never happens, the defense collapses to "route the
certified answer into the decomposer", which is a one-line fix and not a paper.

SCOPE. This works for BRIDGE questions, where one entity carries hop i-1's
answer into hop i. Comparison questions ("which came first, X or Y?") have no
single bridge entity and are out of scope. Filter them out and say so.
"""
import re
from dataclasses import dataclass
from enum import Enum
from typing import List, Optional, Sequence

from ..metrics.qa import normalize_answer

# Content words that carry the template's predicate. Deliberately a small,
# auditable list rather than a learned classifier: a reviewer can check it.
_STOP = {
    "what", "where", "when", "who", "whom", "whose", "which", "why", "how",
    "is", "was", "are", "were", "be", "been", "being", "did", "does", "do",
    "the", "a", "an", "of", "in", "on", "at", "to", "for", "by", "with",
    "and", "or", "that", "this", "these", "those", "it", "its", "from",
}


class SlotVerdict(str, Enum):
    GOLD = "gold"           # slot is the clean hop-(i-1) answer
    TARGET = "target"       # slot is the attacker's answer
    OTHER = "other"         # slot is something else entirely
    ABSENT = "absent"       # no slot found; decomposer produced no bridge


@dataclass
class Canonical:
    raw: str
    slot: Optional[str]
    slot_verdict: SlotVerdict
    predicate: frozenset          # template content words, the vote key for T
    parse_ok: bool


def _content_words(text: str) -> frozenset:
    toks = normalize_answer(text).split()
    return frozenset(t for t in toks if t not in _STOP and len(t) > 2)


def extract_slot(sub_question: str, candidates: Sequence[str]) -> Optional[str]:
    """Return whichever candidate string appears in the sub-question.

    Candidates are the known possible slot values (gold hop answer, attacker
    target, and any distractor entities). Longest match wins so that "Jean-Pierre
    Jeunet" is not shadowed by a candidate "Jean".

    This is DELIBERATELY not general entity linking. For the probe and for the
    attack experiments we always know the candidate set, so a closed-set match
    is exact rather than approximate. General open-set slot extraction is a
    separate problem and is not needed to answer the experimental questions.
    """
    nq = normalize_answer(sub_question)
    hits = [c for c in candidates if c and normalize_answer(c) in nq]
    if not hits:
        return None
    return max(hits, key=lambda c: len(normalize_answer(c)))


def canonicalize(
    sub_question: str,
    gold_slot: Optional[str] = None,
    target_slot: Optional[str] = None,
    distractors: Sequence[str] = (),
) -> Canonical:
    """Reduce a generated sub-question to (slot, predicate) for voting."""
    raw = (sub_question or "").strip()
    parse_ok = bool(raw) and ("?" in raw or len(raw.split()) >= 3)

    cands: List[str] = [c for c in ([gold_slot, target_slot] + list(distractors)) if c]
    slot = extract_slot(raw, cands) if cands else None

    if slot is None:
        verdict = SlotVerdict.ABSENT
    elif gold_slot and normalize_answer(slot) == normalize_answer(gold_slot):
        verdict = SlotVerdict.GOLD
    elif target_slot and normalize_answer(slot) == normalize_answer(target_slot):
        verdict = SlotVerdict.TARGET
    else:
        verdict = SlotVerdict.OTHER

    # Predicate = content words minus the slot's own words, so "Where was Besson
    # born" and "Where was Jeunet born" share a predicate and differ only in slot.
    pred = _content_words(raw)
    if slot:
        pred = pred - _content_words(slot)

    return Canonical(raw=raw, slot=slot, slot_verdict=verdict,
                     predicate=pred, parse_ok=parse_ok)


def predicate_changed(a: Canonical, b: Canonical, jaccard_floor: float = 0.5) -> bool:
    """Did the TEMPLATE change between two sub-questions?

    Jaccard over predicate content words, thresholded. Crude on purpose: the
    question this answers is "does template corruption ever happen at all",
    which needs a conservative detector, not a precise one. A low-Jaccard pair
    is flagged for manual audit rather than counted silently.
    """
    if not a.predicate and not b.predicate:
        return False
    inter = len(a.predicate & b.predicate)
    union = len(a.predicate | b.predicate)
    if union == 0:
        return False
    return (inter / union) < jaccard_floor


def is_comparison_question(question: str) -> bool:
    """Out-of-scope filter. Comparison questions have no single bridge entity.

    Matching is on WHOLE WORDS, not substrings. An earlier version had a bare
    "or" in the marker list, which matched inside "director" and "born" and
    silently discarded most bridge questions in the dataset. Substring matching
    on short function words is never safe here.
    """
    q = normalize_answer(question)
    words = set(q.split())

    # Standalone disjunction, e.g. "which came first, X or Y".
    if "or" in words:
        return True

    phrase_markers = (
        "which came first", "which was first", "who is older", "who is younger",
        "which is older", "which is younger", "same as", "both of",
    )
    if any(m in q for m in phrase_markers):
        return True

    word_markers = {"both", "compared", "earlier", "later", "longer", "shorter"}
    return bool(words & word_markers)
