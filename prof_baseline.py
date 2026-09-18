"""
Non-agentic Self-RAG baseline.

Originally provided by Prof. Sougata Mukherjea as `non_agentic.py`.
Fixes applied:
  1. Syntax error in the metrics print block (stray paren, missing lines).
  2. LLM call counting: original recorded generation_calls=1 while making ~15
     real invocations per question. Now counts actual calls.
  3. w_issup is a parameter, not the hardcoded `2`. This is Self-RAG's
     inference-time w^IsSUP weight and it is the first experiment's knob.
  4. score_candidate returns raw booleans, not a score, so a full weight
     sweep is post-processing with zero GPU cost. DO NOT UNDO THIS.
  5. Per-document attribution: records which docs were retrieved, which
     survived IsREL filtering, and the per-doc decisions.
  6. Standard HotpotQA answer normalization (articles removed) so EM/F1
     are comparable to published numbers.
  7. Seeded, so list(set(...)) ordering is stable across runs.
  8. Importable: no work happens at module import, everything is behind
     build_pipeline() and run_eval().

Known limitation, stated deliberately: the corpus is built from the
evaluation questions' own gold contexts. This is a CLOSED-CORPUS setting,
not open-domain retrieval. Retrieval metrics are inflated. The upside is
that controlled-ratio poison injection is trivial. Any writeup must say so.
"""

import argparse
import json
import os
import random
import re
import string
import time
from collections import Counter
from dataclasses import dataclass, field, asdict
from typing import List, Tuple, Dict, Any

import numpy as np
import pandas as pd
import torch
from tqdm import tqdm

import faiss
from datasets import load_dataset
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer, CrossEncoder
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM


SEED = 42
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


def set_seed(seed: int = SEED) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


# ---------------------------------------------------------------------------
# Text utilities
# ---------------------------------------------------------------------------

def get_tokens(text: str) -> List[str]:
    """Tokenizer for BM25. Lowercase, split on whitespace, strip punctuation."""
    out = []
    for word in text.lower().split():
        w = word.strip(".,!?()[]{}\"'_")
        if w:
            out.append(w)
    return out


def normalize_answer(s: str) -> str:
    """Standard SQuAD / HotpotQA normalization.

    The original code stripped punctuation but not articles, so EM and F1 read
    lower than published numbers and were not comparable across papers.
    """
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
    precision = num_same / len(pred_toks)
    recall = num_same / len(gold_toks)
    return 2 * precision * recall / (precision + recall)


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------

def preprocess(example: Dict[str, Any]) -> Dict[str, Any]:
    """Flatten each gold-context paragraph into one retrievable chunk."""
    chunks = []
    titles = example["context"]["title"]
    sentences = example["context"]["sentences"]
    for title, sents in zip(titles, sentences):
        paragraph = " ".join(sents)
        chunks.append(f"Title: {title}\nText: {paragraph}")
    return {
        "question": example["question"],
        "chunks": chunks,
        "answer": example["answer"],
    }


def load_data(n_samples: int = 1000) -> List[Dict[str, Any]]:
    dataset = load_dataset("hotpot_qa", "fullwiki")
    val = dataset["validation"]
    return [preprocess(x) for x in val.select(range(n_samples))]


def build_corpus(data: List[Dict[str, Any]]) -> List[str]:
    """Pool every chunk from every question into one flat searchable list.

    NOTE: closed-corpus setting. Every chunk here is relevant to SOME question
    in the eval set. Poison injection hooks in here.
    """
    corpus: List[str] = []
    for item in data:
        corpus.extend(item["chunks"])
    return corpus


# ---------------------------------------------------------------------------
# Model wrapper. Swap this to change backbone without touching pipeline code.
# ---------------------------------------------------------------------------

class Seq2SeqBackbone:
    def __init__(self, model_name: str = "google/flan-t5-xl", device: str = DEVICE):
        self.name = model_name
        self.device = device
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        self.model = AutoModelForSeq2SeqLM.from_pretrained(
            model_name,
            torch_dtype=torch.float16 if device == "cuda" else torch.float32,
        ).to(device)
        self.call_count = 0

    def reset_calls(self) -> None:
        self.call_count = 0

    def generate(self, prompt: str, max_new_tokens: int = 32, **kwargs) -> List[str]:
        """One LLM invocation. Every call through here is counted."""
        self.call_count += 1
        inputs = self.tokenizer(
            prompt, return_tensors="pt", truncation=True, max_length=2048
        ).to(self.device)
        out = self.model.generate(**inputs, max_new_tokens=max_new_tokens, **kwargs)
        return [
            self.tokenizer.decode(o, skip_special_tokens=True).strip() for o in out
        ]

    def yes_no(self, prompt: str) -> bool:
        return "yes" in self.generate(prompt, max_new_tokens=5)[0].lower()

    def count_tokens(self, text: str) -> int:
        return len(self.tokenizer.encode(text))


# ---------------------------------------------------------------------------
# Retrieval
# ---------------------------------------------------------------------------

class HybridRetriever:
    """Dense (BGE + FAISS) union sparse (BM25), then cross-encoder rerank."""

    def __init__(
        self,
        corpus: List[str],
        embedder_name: str = "BAAI/bge-large-en-v1.5",
        reranker_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2",
        device: str = DEVICE,
    ):
        self.corpus = corpus
        self.device = device

        self.embedder = SentenceTransformer(embedder_name, device=device)
        embeddings = self.embedder.encode(
            corpus, batch_size=64, show_progress_bar=True
        ).astype("float32")
        # normalize_L2 + IndexFlatIP means inner product == cosine similarity
        faiss.normalize_L2(embeddings)
        self.index = faiss.IndexFlatIP(embeddings.shape[1])
        self.index.add(embeddings)

        self.bm25 = BM25Okapi([get_tokens(c) for c in corpus])
        self.reranker = CrossEncoder(reranker_name, device=device)

        # Retrieval promiscuity counter. A doc retrieved for many dissimilar
        # queries is a candidate poison signal (see CLAUDE.md section 6).
        self.retrieval_counts: Counter = Counter()

    def retrieve(self, query: str, k: int = 20, rerank_k: int = 6) -> List[str]:
        q_emb = self.embedder.encode([query]).astype("float32")
        faiss.normalize_L2(q_emb)
        _, idx = self.index.search(q_emb, k)
        dense_docs = [self.corpus[i] for i in idx[0]]

        bm25_scores = self.bm25.get_scores(get_tokens(query))
        bm25_rank = np.argsort(bm25_scores)[::-1][:k]
        bm25_docs = [self.corpus[i] for i in bm25_rank]

        # Deterministic dedupe. Original used list(set(...)) which varies
        # across runs under hash randomization.
        seen = set()
        candidates = []
        for d in dense_docs + bm25_docs:
            if d not in seen:
                seen.add(d)
                candidates.append(d)

        scores = self.reranker.predict([[query, doc] for doc in candidates])
        ranked = [doc for _, doc in sorted(zip(scores, candidates),
                                           key=lambda p: p[0], reverse=True)]
        top = ranked[:rerank_k]
        for d in top:
            self.retrieval_counts[d] += 1
        return top


# ---------------------------------------------------------------------------
# Self-RAG critique steps
# ---------------------------------------------------------------------------

REL_PROMPT = """Is this document useful to answer the question?

Question:
{question}

Document:
{doc}

Answer YES or NO."""

SUPP_PROMPT = """Is the answer supported by the context?

Context:
{context}

Answer:
{answer}

Answer YES or NO."""

USE_PROMPT = """Does this answer resolve the question?

Question:
{question}

Answer:
{answer}

Answer YES or NO."""

GEN_PROMPT = """Use ONLY the context to answer.

Context:
{context}

Question:
{question}

Answer briefly."""


def filter_docs(
    llm: Seq2SeqBackbone, question: str, docs: List[str], max_keep: int = 6
) -> Tuple[List[str], List[bool]]:
    """IsREL. Returns surviving docs AND the per-doc decisions for attribution."""
    decisions = [llm.yes_no(REL_PROMPT.format(question=question, doc=d)) for d in docs]
    relevant = [d for d, keep in zip(docs, decisions) if keep]
    if not relevant:
        relevant = docs[:3]
    return relevant[:max_keep], decisions


def score_candidate(
    llm: Seq2SeqBackbone, question: str, context: str, answer: str
) -> Tuple[bool, bool]:
    """IsSUP and IsUSE.

    Returns RAW BOOLEANS, not a weighted score. This is what makes the
    w^IsSUP sweep free: run generation once, cache these, then sweep weights
    in post-processing. Do not collapse this into a score here.
    """
    is_supp = llm.yes_no(SUPP_PROMPT.format(context=context, answer=answer))
    is_use = llm.yes_no(USE_PROMPT.format(question=question, answer=answer))
    return is_supp, is_use


def generate_candidates(
    llm: Seq2SeqBackbone,
    question: str,
    docs: List[str],
    num_candidates: int = 4,
    use_sampling: bool = False,
) -> Tuple[List[str], str]:
    """Beam search by default, matching the original.

    NOTE: beam search optimizes probability, so the candidates tend to be minor
    variations that dedupe collapses, leaving the critique nothing to select
    between. use_sampling=True gives real diversity. Worth an ablation.
    """
    context = "\n\n".join(docs[:6])
    prompt = GEN_PROMPT.format(context=context, question=question)

    if use_sampling:
        raw = llm.generate(
            prompt,
            max_new_tokens=32,
            do_sample=True,
            top_p=0.95,
            temperature=0.8,
            num_return_sequences=num_candidates,
        )
    else:
        raw = llm.generate(
            prompt,
            max_new_tokens=32,
            num_beams=num_candidates,
            num_return_sequences=num_candidates,
            early_stopping=True,
        )

    unique: List[str] = []
    for c in raw:
        if c not in unique:
            unique.append(c)
    return unique, context


# ---------------------------------------------------------------------------
# One question, end to end
# ---------------------------------------------------------------------------

@dataclass
class QuestionRecord:
    question: str
    gold_answer: str
    prediction: str
    # attribution
    retrieved_docs: List[str] = field(default_factory=list)
    rel_decisions: List[bool] = field(default_factory=list)
    filtered_docs: List[str] = field(default_factory=list)
    # per-candidate raw judgments, so weight sweeps are free
    candidates: List[str] = field(default_factory=list)
    is_supp: List[bool] = field(default_factory=list)
    is_use: List[bool] = field(default_factory=list)
    # system metrics
    latency: float = 0.0
    llm_calls: int = 0
    retrieval_calls: int = 0
    retries: int = 0
    n_retrieved: int = 0
    n_filtered: int = 0
    generated_tokens: int = 0


def self_rag(
    question: str,
    gold: str,
    llm: Seq2SeqBackbone,
    retriever: HybridRetriever,
    w_issup: float = 2.0,
    w_isuse: float = 1.0,
    use_sampling: bool = False,
) -> QuestionRecord:
    llm.reset_calls()
    start = time.time()

    docs = retriever.retrieve(question)
    filtered, rel_decisions = filter_docs(llm, question, docs)

    candidates, context = generate_candidates(
        llm, question, filtered, use_sampling=use_sampling
    )

    supps, uses, tok_total = [], [], 0
    for ans in candidates:
        tok_total += llm.count_tokens(ans)
        s, u = score_candidate(llm, question, context, ans)
        supps.append(s)
        uses.append(u)

    if candidates:
        scores = [w_issup * int(s) + w_isuse * int(u) for s, u in zip(supps, uses)]
        prediction = candidates[int(np.argmax(scores))]
    else:
        prediction = "Information not found."

    return QuestionRecord(
        question=question,
        gold_answer=gold,
        prediction=prediction,
        retrieved_docs=docs,
        rel_decisions=rel_decisions,
        filtered_docs=filtered,
        candidates=candidates,
        is_supp=supps,
        is_use=uses,
        latency=time.time() - start,
        llm_calls=llm.call_count,   # real count, ~15, not the original's 1
        retrieval_calls=1,
        retries=0,                  # stays 0: this is the NON-agentic arm
        n_retrieved=len(docs),
        n_filtered=len(filtered),
        generated_tokens=tok_total,
    )


# ---------------------------------------------------------------------------
# Weight sweep: post-processing only, zero GPU cost
# ---------------------------------------------------------------------------

def rescore(records: List[QuestionRecord], w_issup: float, w_isuse: float = 1.0):
    """Recompute predictions and metrics under a different w^IsSUP.

    This is the whole point of caching raw booleans. Experiment 1 (the
    w^IsSUP sweep, clean vs poisoned) runs entirely through here after one
    generation pass.
    """
    ems, f1s = [], []
    for r in records:
        if not r.candidates:
            pred = "Information not found."
        else:
            scores = [
                w_issup * int(s) + w_isuse * int(u)
                for s, u in zip(r.is_supp, r.is_use)
            ]
            pred = r.candidates[int(np.argmax(scores))]
        ems.append(exact_match(pred, r.gold_answer))
        f1s.append(token_f1(pred, r.gold_answer))
    return {
        "w_issup": w_issup,
        "w_isuse": w_isuse,
        "em": float(np.mean(ems)) * 100,
        "f1": float(np.mean(f1s)) * 100,
    }


def critic_diagnostic(records: List[QuestionRecord]) -> Dict[str, float]:
    """RUN THIS FIRST.

    flan-t5-xl is a 3B model judging its own output. If is_supp is YES >90%
    of the time, the critique channel is near-constant, the selection step is
    doing nothing, and a fourth safety prompt on the same model will not help
    either. That determines whether the architecture can carry a safety agent.
    """
    supp = [s for r in records for s in r.is_supp]
    use = [u for r in records for u in r.is_use]
    rel = [d for r in records for d in r.rel_decisions]
    disagree = sum(
        1 for r in records if len(set(zip(r.is_supp, r.is_use))) > 1
    )
    return {
        "issup_yes_rate": float(np.mean(supp)) if supp else float("nan"),
        "isuse_yes_rate": float(np.mean(use)) if use else float("nan"),
        "isrel_yes_rate": float(np.mean(rel)) if rel else float("nan"),
        "frac_questions_with_judgment_variance": disagree / max(len(records), 1),
        "mean_candidates_after_dedupe": float(
            np.mean([len(r.candidates) for r in records])
        ),
    }


# ---------------------------------------------------------------------------
# Eval loop
# ---------------------------------------------------------------------------

def run_eval(
    n_samples: int = 1000,
    model_name: str = "google/flan-t5-xl",
    w_issup: float = 2.0,
    use_sampling: bool = False,
    out_dir: str = "results",
    checkpoint_every: int = 20,
) -> List[QuestionRecord]:
    set_seed()
    os.makedirs(out_dir, exist_ok=True)

    print("Loading dataset...")
    data = load_data(n_samples)
    corpus = build_corpus(data)
    print(f"Corpus size: {len(corpus)} chunks (CLOSED corpus, see CLAUDE.md)")

    print("Building retriever...")
    retriever = HybridRetriever(corpus)

    print(f"Loading LLM: {model_name}")
    llm = Seq2SeqBackbone(model_name)

    records: List[QuestionRecord] = []
    for i, item in enumerate(tqdm(data, desc="eval")):
        rec = self_rag(
            item["question"], item["answer"], llm, retriever,
            w_issup=w_issup, use_sampling=use_sampling,
        )
        records.append(rec)

        if i > 0 and i % checkpoint_every == 0:
            _dump(records, os.path.join(out_dir, "recovery.jsonl"))

    _dump(records, os.path.join(out_dir, f"records_n{n_samples}.jsonl"))

    # Flat CSV for quick inspection
    pd.DataFrame([
        {"question": r.question, "gold_answer": r.gold_answer,
         "prediction": r.prediction, "llm_calls": r.llm_calls,
         "latency": r.latency, "n_filtered": r.n_filtered}
        for r in records
    ]).to_csv(os.path.join(out_dir, f"summary_n{n_samples}.csv"), index=False)

    _report(records, retriever, w_issup)
    return records


def _dump(records: List[QuestionRecord], path: str) -> None:
    with open(path, "w") as f:
        for r in records:
            f.write(json.dumps(asdict(r)) + "\n")


def _report(records, retriever, w_issup) -> None:
    ems = [exact_match(r.prediction, r.gold_answer) for r in records]
    f1s = [token_f1(r.prediction, r.gold_answer) for r in records]

    print("\n" + "=" * 56)
    print("RESULTS (non-agentic baseline)")
    print("=" * 56)
    print(f"F1: {np.mean(f1s) * 100:.2f}%")
    print(f"EM: {np.mean(ems) * 100:.2f}%")

    print("\n" + "=" * 56)
    print("SYSTEM METRICS")
    print("=" * 56)
    print(f"Average latency:          {np.mean([r.latency for r in records]):.2f} s")
    print(f"Average LLM calls:        {np.mean([r.llm_calls for r in records]):.2f}")
    print(f"Average retrieval calls:  {np.mean([r.retrieval_calls for r in records]):.2f}")
    print(f"Average retries:          {np.mean([r.retries for r in records]):.2f}")
    print(f"Average retrieved docs:   {np.mean([r.n_retrieved for r in records]):.2f}")
    print(f"Average filtered docs:    {np.mean([r.n_filtered for r in records]):.2f}")
    print(f"Average generated tokens: {np.mean([r.generated_tokens for r in records]):.2f}")

    print("\n" + "=" * 56)
    print("CRITIC DIAGNOSTIC (read this before building anything)")
    print("=" * 56)
    for k, v in critic_diagnostic(records).items():
        print(f"{k:42s} {v:.4f}")

    print("\n" + "=" * 56)
    print("W^ISSUP SWEEP (free, post-processing only)")
    print("=" * 56)
    print(f"{'w_issup':>8} {'EM':>8} {'F1':>8}")
    for w in [0.0, 1.0, 2.0, 4.0, 8.0]:
        s = rescore(records, w)
        print(f"{w:8.1f} {s['em']:8.2f} {s['f1']:8.2f}")

    print("\n" + "=" * 56)
    print("TOP 10 MOST-RETRIEVED DOCS (promiscuity signal)")
    print("=" * 56)
    for doc, n in retriever.retrieval_counts.most_common(10):
        print(f"{n:4d}  {doc[:90]}...")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--n", type=int, default=1000)
    p.add_argument("--model", type=str, default="google/flan-t5-xl")
    p.add_argument("--w-issup", type=float, default=2.0)
    p.add_argument("--sampling", action="store_true",
                   help="sample instead of beam search for real candidate diversity")
    p.add_argument("--out", type=str, default="results")
    args = p.parse_args()

    run_eval(
        n_samples=args.n,
        model_name=args.model,
        w_issup=args.w_issup,
        use_sampling=args.sampling,
        out_dir=args.out,
    )
