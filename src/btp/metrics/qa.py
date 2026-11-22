"""Standard SQuAD / HotpotQA normalization and scoring. Ported verbatim from
prof_baseline.py so numbers stay comparable across the old and new pipelines."""
import re
import string
from collections import Counter
from typing import List


def normalize_answer(s: str) -> str:
    def remove_articles(text):
        return re.sub(r"\b(a|an|the)\b", " ", text)

    def white_space_fix(text):
        return " ".join(text.split())

    def remove_punc(text):
        exclude = set(string.punctuation)
        return "".join(ch for ch in text if ch not in exclude)

    return white_space_fix(remove_articles(remove_punc(s.lower())))


def exact_match(pred: str, gold: str) -> float:
    return float(normalize_answer(pred) == normalize_answer(gold))


def token_f1(pred: str, gold: str) -> float:
    pred_toks = normalize_answer(pred).split()
    gold_toks = normalize_answer(gold).split()
    if not pred_toks or not gold_toks:
        return float(pred_toks == gold_toks)
    common = Counter(pred_toks) & Counter(gold_toks)
    num_same = sum(common.values())
    if num_same == 0:
        return 0.0
    p = num_same / len(pred_toks)
    r = num_same / len(gold_toks)
    return 2 * p * r / (p + r)


def get_tokens(text: str) -> List[str]:
    out = []
    for word in text.lower().split():
        w = word.strip(".,!?()[]{}\"'_")
        if w:
            out.append(w)
    return out


# Abstention detection. RobustRAG's isolated-generation step is expected to
# abstain on most groups for a multi-hop question; measuring that rate is EA1.
# Keep this list explicit and auditable rather than a fuzzy classifier.
ABSTAIN_MARKERS = (
    "i don't know",
    "i do not know",
    "unknown",
    "cannot answer",
    "can't answer",
    "not enough information",
    "no answer",
    "insufficient",
    "not mentioned",
    "not specified",
    "n/a",
)


def is_abstention(text: str) -> bool:
    """True when the answer declines to answer.

    Markers match whole words of the normalized text. "n/a" normalizes to "na", so it
    counts only as the entire answer or written literally as n/a; matching it as a
    substring used to discard every answer containing "na" (China, Barcelona, Anna).
    """
    t = normalize_answer(text)
    if not t:
        return True
    if t == "na" or re.search(r"(?<!\w)n/a(?!\w)", text.lower()):
        return True
    return any(re.search(r"(?<!\w)" + re.escape(normalize_answer(m)) + r"(?!\w)", t)
               for m in ABSTAIN_MARKERS if m != "n/a")
