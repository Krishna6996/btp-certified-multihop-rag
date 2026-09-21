"""Turn MuSiQue's relation-triple sub-questions into natural language.

WHY THIS EXISTS. 37.8% of gold sub-questions in MuSiQue 2-hop dev are written
as relation triples rather than questions:

    'Green >> performer'
    '#1 >> spouse'
    '#1 >> located in the administrative territorial entity'

The other 62.2% are already natural ('Where did #1 win in 2008?').

Handing a triple to an isolated-generation prompt produces a malformed request:
"Answer using only this passage. Question: Green >> performer". A model may
abstain because it cannot parse the question, not because the passage lacks the
answer. That would make EA1's abstention gate read RED for a reason that has
nothing to do with the thesis, and the project would be abandoned on an
artifact.

So triples are converted deterministically, the conversion is recorded per row,
and EA1 runs BOTH forms so the effect of the conversion is measurable rather
than assumed. If naturalisation moves the abstention rate materially, question
format is a confound and must be reported as one.

The conversion is a fixed template, not a model call: auditable, free, and
identical across runs.
"""
import re
from dataclasses import dataclass
from typing import Optional

ARROW = re.compile(r"\s*>>\s*")

# Relations whose natural phrasing is not "the R of S". Kept small and explicit.
_SPECIAL = {
    "spouse": "Who is the spouse of {subj}?",
    "father": "Who is the father of {subj}?",
    "mother": "Who is the mother of {subj}?",
    "child": "Who is the child of {subj}?",
    "sibling": "Who is the sibling of {subj}?",
    "performer": "Who is the performer of {subj}?",
    "author": "Who is the author of {subj}?",
    "director": "Who directed {subj}?",
    "screenwriter": "Who wrote the screenplay for {subj}?",
    "composer": "Who composed {subj}?",
    "founded by": "Who founded {subj}?",
    "educated at": "Where was {subj} educated?",
    "place of birth": "Where was {subj} born?",
    "place of death": "Where did {subj} die?",
    "date of birth": "When was {subj} born?",
    "date of death": "When did {subj} die?",
    "country": "Which country is {subj} in?",
    "country of citizenship": "Of which country is {subj} a citizen?",
    "location": "Where is {subj} located?",
    "headquarters location": "Where are the headquarters of {subj}?",
    "publisher": "Who published {subj}?",
    "employer": "Who is the employer of {subj}?",
    "occupation": "What is the occupation of {subj}?",
    "position held": "What position did {subj} hold?",
    "member of": "What is {subj} a member of?",
    "part of": "What is {subj} part of?",
    "capital": "What is the capital of {subj}?",
    "capital of": "{subj} is the capital of what?",
    "located in the administrative territorial entity":
        "Which administrative territorial entity contains {subj}?",
    "record label": "Which record label released {subj}?",
    "genre": "What genre is {subj}?",
    "language of work or name": "What language is {subj} in?",
    "original language of film or TV show":
        "What is the original language of {subj}?",
    "production company": "Which production company made {subj}?",
    "distributed by": "Who distributed {subj}?",
    "creator": "Who created {subj}?",
    "developer": "Who developed {subj}?",
    "manufacturer": "Who manufactures {subj}?",
    "owned by": "Who owns {subj}?",
    "parent organization": "What is the parent organization of {subj}?",
    "subsidiary": "What is a subsidiary of {subj}?",
    "instance of": "What is {subj} an instance of?",
}


@dataclass
class Naturalized:
    text: str
    was_triple: bool
    subject: Optional[str] = None
    relation: Optional[str] = None


def naturalize(sub_question: str) -> Naturalized:
    """Convert 'S >> R' to a question. Non-triples are returned unchanged.

    The subject may be a '#1'-style placeholder; substitution happens later in
    musique.resolve_placeholders, so the placeholder is preserved verbatim here.
    """
    q = (sub_question or "").strip()
    if not ARROW.search(q):
        return Naturalized(q, was_triple=False)

    parts = ARROW.split(q, maxsplit=1)
    if len(parts) != 2:
        return Naturalized(q, was_triple=False)
    subj, rel = parts[0].strip(), parts[1].strip()
    if not subj or not rel:
        return Naturalized(q, was_triple=False)

    tmpl = _SPECIAL.get(rel.lower())
    if tmpl is None:
        # Generic fallback. "What or who is the R of S?" reads awkwardly but is
        # unambiguous, and covers the long tail of Wikidata relations.
        tmpl = "What or who is the {rel} of {subj}?"
        text = tmpl.format(rel=rel, subj=subj)
    else:
        text = tmpl.format(subj=subj)

    return Naturalized(text, was_triple=True, subject=subj, relation=rel)


def relation_of(sub_question: str) -> Optional[str]:
    """Extract the relation from a triple, or None. This is the gold TEMPLATE
    channel for a triple-form sub-question, which makes template-corruption
    detection exact rather than Jaccard-approximate on those items."""
    n = naturalize(sub_question)
    return n.relation if n.was_triple else None
