"""Exhaustive attack enumeration over small instances.

Used by tests/test_theory_proofs.py to check every proposition in
docs/THEORY.md against brute force. Instances are tiny (k <= 6, f <= 2, three
labels plus abstain) so enumeration is complete, not sampled.

The enumeration realises assumptions (A1) and (A2) literally:
    (A1) a benign passage's label is fixed and does not depend on rank or on
         what else is retrieved;
    (A2) an adversarial passage's label is anything the attacker wants,
         including the target label or abstain.
"""
from __future__ import annotations

import itertools
from typing import Hashable, Iterator, List, Optional, Sequence, Tuple

from .runtime import MODEL_ALIASES, ABSTAIN

Label = Optional[Hashable]


def attacks(clean_labels: Sequence[Label], f: int, model: str,
            alphabet: Sequence[Label]) -> Iterator[Tuple[List[Label], int]]:
    """Yield (observed_labels, j) for every attack of budget <= f.

    Under omega = 1 the ranks of adversarial passages do not affect the votes,
    only WHICH benign passages are ejected does, so an attack is determined by
    (j, ejected set, adversarial labels).
    """
    m = MODEL_ALIASES[model]
    k = len(clean_labels)
    idx = list(range(k))
    for j in range(0, f + 1):
        if m == "A":
            eject_sets = [()]
        elif m == "I":
            eject_sets = [tuple(idx[k - j:])] if j else [()]
        else:
            eject_sets = list(itertools.combinations(idx, j))
        for ej in eject_sets:
            keep = [clean_labels[i] for i in idx if i not in ej]
            for adv in itertools.product(alphabet, repeat=j):
                yield keep + list(adv), j


def all_clean_instances(k: int, alphabet: Sequence[Label]) -> Iterator[Tuple[Label, ...]]:
    return itertools.product(alphabet, repeat=k)


# ---------------------------------------------------------------------------
# Two-hop toy pipeline for Theorem 1 / Corollary 1a
# ---------------------------------------------------------------------------

class ToyCorpus:
    """Benign passages with fixed per-query behaviour (A1 made literal).

    hop1[q1]  : ranked list of decomposer labels (the sub-question each benign
                passage induces), abstain allowed
    hop2[q2]  : ranked list of answer labels for the clean sub-question q2
    For a sub-question the benign corpus has never seen (the attacker's), hop2
    returns an empty benign list: the corpus has no support for it, so the
    attacker's passages are the whole retrieval. This is the KidnapRAG
    rare-domain mechanism, made worst-case.
    """

    def __init__(self, hop1: Sequence[Label], hop2: dict):
        self.hop1 = list(hop1)
        self.hop2 = {k: list(v) for k, v in hop2.items()}

    def retrieve_hop2(self, q2: Label) -> List[Label]:
        return list(self.hop2.get(q2, []))


def two_hop_attacks(corpus: ToyCorpus, f: int, model: str,
                    sub_alphabet: Sequence[Label], ans_alphabet: Sequence[Label]):
    """Enumerate every budget-f attack on a two-hop pipeline.

    The attacker's f passages each carry a decomposer label and an answer
    label. At hop 1 some subset of size j1 <= f of them is retrieved; at hop 2
    some subset of size j2 <= f is retrieved. We enumerate j1 and j2 and the
    labels independently, which over-approximates a single fixed A (the
    per-hop-budget remark in THEORY.md Section 5) and so is a stronger check.

    Yields dicts with observed hop-1 labels, resulting q2', observed hop-2
    labels, and the final answer under strict plurality.
    """
    from .runtime import plurality
    for obs1, j1 in attacks(corpus.hop1, f, model, sub_alphabet):
        q2p = plurality(obs1)
        benign2 = corpus.retrieve_hop2(q2p) if q2p is not None else []
        for obs2, j2 in attacks(benign2, f, model, ans_alphabet):
            yield {"obs1": obs1, "j1": j1, "q2": q2p,
                   "obs2": obs2, "j2": j2, "answer": plurality(obs2)}
