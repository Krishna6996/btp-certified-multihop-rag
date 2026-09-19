"""MuSiQue loader.

MuSiQue is the primary dataset because it is the only one of the candidates
that ships PER-HOP annotations, which the attack requires: you cannot poison
hop 1 without knowing which paragraph IS hop 1.

Official record format (musique_ans_v1.0_dev.jsonl):
    id: str
    question: str
    answer: str
    answer_aliases: List[str]
    question_decomposition: [
        {id, question, answer, paragraph_support_idx}   <-- the hop annotation
    ]
    paragraphs: [
        {idx, title, paragraph_text, is_supporting}
    ]

`paragraph_support_idx` indexes into `paragraphs` and tells you exactly which
paragraph supports hop i. That field is the reason this dataset was chosen.

Sub-questions in `question_decomposition` contain placeholders of the form
"#1", "#2" referring to earlier hop answers, e.g.
    hop 0: "Who directed Film A?"            -> "P"
    hop 1: "Where was #1 born?"              -> substitute P
`resolve_placeholders` performs that substitution. The attack works by making
the substituted value wrong, so this function is load-bearing.

VERIFY BEFORE TRUSTING: field names are from the published MuSiQue format and
have NOT been checked against an actual download in this repo. Run
`python -m btp.data.musique --check <path>` first.
"""
import argparse
import json
import re
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any

PLACEHOLDER = re.compile(r"#(\d+)")


@dataclass
class Hop:
    index: int
    question: str
    answer: str
    paragraph_support_idx: Optional[int]


@dataclass
class Paragraph:
    idx: int
    title: str
    text: str
    is_supporting: bool

    def as_chunk(self) -> str:
        return f"Title: {self.title}\nText: {self.text}"


@dataclass
class MusiqueItem:
    qid: str
    question: str
    answer: str
    aliases: List[str] = field(default_factory=list)
    hops: List[Hop] = field(default_factory=list)
    paragraphs: List[Paragraph] = field(default_factory=list)

    @property
    def n_hops(self) -> int:
        return len(self.hops)

    def supporting_paragraph(self, hop_index: int) -> Optional[Paragraph]:
        if hop_index >= len(self.hops):
            return None
        i = self.hops[hop_index].paragraph_support_idx
        if i is None:
            return None
        for p in self.paragraphs:
            if p.idx == i:
                return p
        return None


def resolve_placeholders(sub_q: str, prior_answers: List[str]) -> str:
    """Substitute '#1'-style references with earlier hop answers.

    MuSiQue numbers hops from 1 in the placeholder syntax. Out-of-range or
    missing references are left as-is rather than silently blanked, so a broken
    substitution is visible in the logs instead of producing a plausible-looking
    wrong sub-question.
    """
    def sub(m):
        i = int(m.group(1)) - 1
        if 0 <= i < len(prior_answers):
            return prior_answers[i]
        return m.group(0)

    return PLACEHOLDER.sub(sub, sub_q)


def parse_item(raw: Dict[str, Any]) -> MusiqueItem:
    hops = [
        Hop(
            index=i,
            question=d["question"],
            answer=d["answer"],
            paragraph_support_idx=d.get("paragraph_support_idx"),
        )
        for i, d in enumerate(raw.get("question_decomposition", []))
    ]
    paras = [
        Paragraph(
            idx=p["idx"],
            title=p["title"],
            text=p["paragraph_text"],
            is_supporting=bool(p.get("is_supporting", False)),
        )
        for p in raw.get("paragraphs", [])
    ]
    return MusiqueItem(
        qid=raw["id"],
        question=raw["question"],
        answer=raw["answer"],
        aliases=raw.get("answer_aliases", []),
        hops=hops,
        paragraphs=paras,
    )


def load(path: str, n_hops: Optional[int] = 2, limit: Optional[int] = None) -> List[MusiqueItem]:
    """Load MuSiQue-Answerable dev. Filters to `n_hops` when given."""
    items = []
    with open(path) as f:
        for line in f:
            if not line.strip():
                continue
            it = parse_item(json.loads(line))
            if n_hops is not None and it.n_hops != n_hops:
                continue
            items.append(it)
            if limit and len(items) >= limit:
                break
    return items


def _check(path: str) -> None:
    """Sanity-check the download against the assumed schema. Run this first."""
    with open(path) as f:
        raw = json.loads(f.readline())
    required = ["id", "question", "answer", "question_decomposition", "paragraphs"]
    missing = [k for k in required if k not in raw]
    print("missing top-level fields:", missing or "none")
    d0 = raw["question_decomposition"][0]
    print("decomposition keys:", sorted(d0.keys()))
    print("has paragraph_support_idx:", "paragraph_support_idx" in d0)
    p0 = raw["paragraphs"][0]
    print("paragraph keys:", sorted(p0.keys()))
    it = parse_item(raw)
    print(f"n_hops={it.n_hops}  question={it.question!r}")
    for h in it.hops:
        sp = it.supporting_paragraph(h.index)
        print(f"  hop {h.index}: {h.question!r} -> {h.answer!r} "
              f"support={'FOUND: ' + sp.title if sp else 'MISSING'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", required=True, help="path to musique_ans_v1.0_dev.jsonl")
    _check(ap.parse_args().check)
