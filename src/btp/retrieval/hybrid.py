"""Dense (BGE + FAISS) union sparse (BM25), then cross-encoder rerank.

Adapted from prof_baseline.py with two fixes:
  1. BGE-large expects a query instruction prefix for retrieval. The original
     did not apply it. It is applied here and is configurable, because turning
     it off changes retrieval quality and must be ablated, not assumed.
  2. Deterministic dedupe via btp.seed.dedupe, never list(set(...)).

Retrieval promiscuity counts are kept: a document retrieved for many
semantically dissimilar queries is a candidate unsupervised poison signal, and
it costs nothing to log.
"""
from collections import Counter
from typing import List, Tuple

import faiss
import numpy as np
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer, CrossEncoder

from ..metrics.qa import get_tokens
from ..seed import dedupe

BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


class HybridRetriever:
    def __init__(
        self,
        corpus: List[str],
        embedder_name: str = "BAAI/bge-large-en-v1.5",
        reranker_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2",
        device: str = "cuda",
        use_query_prefix: bool = True,
        batch_size: int = 64,
    ):
        self.corpus = corpus
        self.use_query_prefix = use_query_prefix
        self.embedder = SentenceTransformer(embedder_name, device=device)
        emb = self.embedder.encode(
            corpus, batch_size=batch_size, show_progress_bar=True
        ).astype("float32")
        faiss.normalize_L2(emb)
        self.index = faiss.IndexFlatIP(emb.shape[1])
        self.index.add(emb)
        self.bm25 = BM25Okapi([get_tokens(c) for c in corpus])
        self.reranker = CrossEncoder(reranker_name, device=device)
        self.retrieval_counts: Counter = Counter()

    def _embed_query(self, query: str) -> np.ndarray:
        text = (BGE_QUERY_PREFIX + query) if self.use_query_prefix else query
        q = self.embedder.encode([text]).astype("float32")
        faiss.normalize_L2(q)
        return q

    def retrieve(self, query: str, k: int = 20, rerank_k: int = 10
                 ) -> Tuple[List[str], List[int]]:
        """Returns (documents, corpus_indices). Indices are needed to mark poison."""
        _, idx = self.index.search(self._embed_query(query), k)
        dense = [int(i) for i in idx[0]]

        bm25_scores = self.bm25.get_scores(get_tokens(query))
        sparse = [int(i) for i in np.argsort(bm25_scores)[::-1][:k]]

        cand_idx = dedupe(dense + sparse)
        cand_docs = [self.corpus[i] for i in cand_idx]

        scores = self.reranker.predict([[query, d] for d in cand_docs])
        order = np.argsort(scores)[::-1][:rerank_k]
        top_idx = [cand_idx[i] for i in order]
        top_docs = [self.corpus[i] for i in top_idx]
        for d in top_docs:
            self.retrieval_counts[d] += 1
        return top_docs, top_idx
