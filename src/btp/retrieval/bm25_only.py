"""BM25-only retriever. No embedder, no GPU.

Exists so redundancy can be measured at intermediate corpus scale today, while
the dense pipeline waits on cluster access. BM25 is a WEAKER retriever than
BGE + rerank, so any redundancy it finds is a LOWER BOUND on what the dense
pipeline would find. That direction is the useful one: a redundancy number
measured here that already clears the certification threshold would clear it
under better retrieval too.

The reverse does not hold, so a low number here is not evidence of absence.
Flagged wherever results from this module are reported.
"""
from typing import List, Sequence, Tuple

import numpy as np
from rank_bm25 import BM25Okapi

from ..metrics.qa import get_tokens


class BM25Retriever:
    def __init__(self, corpus: Sequence[str]):
        self.corpus = list(corpus)
        self.bm25 = BM25Okapi([get_tokens(c) for c in self.corpus])

    def retrieve(self, query: str, k: int = 20) -> Tuple[List[str], List[int], List[float]]:
        scores = self.bm25.get_scores(get_tokens(query))
        # Deterministic tie-break: score descending, then corpus index ascending.
        order = np.lexsort((np.arange(len(scores)), -scores))[:k]
        idx = [int(i) for i in order]
        return [self.corpus[i] for i in idx], idx, [float(scores[i]) for i in idx]
