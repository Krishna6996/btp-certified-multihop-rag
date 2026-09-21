"""Dense passage index over a TSV corpus (psgs_w100 layout: id, text, title).

Three pieces, each usable alone:

  PassageStore   byte-offset index into the TSV so any passage is one seek away.
                 21M offsets as int64 is 168 MB; the TSV itself stays on disk.
  Encoder        BGEEncoder (sentence-transformers, fp16, query prefix) for the
                 cluster; HashEncoder (numpy, deterministic) so the whole
                 pipeline can be exercised end to end without torch.
  build_index    checkpointed encode -> fp16 shards -> FAISS IVF-PQ (or Flat for
                 small corpora). Resumable: existing shards are not re-encoded.
  DenseIndex     load + search.

Recall of IVF-PQ against exact search is measured on a subset (a flat index
over 21M x 1024 fp32 is 86 GB) and written to the manifest. A redundancy
measurement that silently lost near-duplicate passages to quantisation would be
wrong in exactly the direction that matters, so this number is reported, not
assumed.
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Iterator, List, Optional, Sequence, Tuple

import numpy as np

BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


# ---------------------------------------------------------------------------
# Passage store
# ---------------------------------------------------------------------------

class PassageStore:
    """psgs_w100.tsv: header line, then `id \\t text \\t title` per line."""

    def __init__(self, tsv_path: str, offsets_path: Optional[str] = None,
                 limit: Optional[int] = None):
        self.tsv_path = tsv_path
        self.offsets_path = offsets_path or tsv_path + ".offsets.npy"
        if os.path.exists(self.offsets_path):
            self.offsets = np.load(self.offsets_path)
        else:
            self.offsets = self._scan_offsets(tsv_path, self.offsets_path)
        if limit is not None:
            self.offsets = self.offsets[:limit]
        self._fh = None

    @staticmethod
    def _scan_offsets(tsv_path: str, out: str) -> np.ndarray:
        offs = []
        with open(tsv_path, "rb") as fh:
            header = fh.readline()
            if not header.lower().startswith(b"id\t"):
                fh.seek(0)                      # no header
            pos = fh.tell()
            for line in fh:
                offs.append(pos)
                pos += len(line)
        arr = np.asarray(offs, dtype=np.int64)
        np.save(out, arr)
        return arr

    def __len__(self) -> int:
        return int(len(self.offsets))

    def _file(self):
        if self._fh is None:
            self._fh = open(self.tsv_path, "rb")
        return self._fh

    def get(self, i: int) -> Tuple[str, str, str]:
        fh = self._file()
        fh.seek(int(self.offsets[i]))
        line = fh.readline().decode("utf-8", errors="replace").rstrip("\n")
        parts = line.split("\t")
        if len(parts) < 3:
            parts += [""] * (3 - len(parts))
        pid, text, title = parts[0], parts[1], parts[2]
        if text.startswith('"') and text.endswith('"') and len(text) >= 2:
            text = text[1:-1].replace('""', '"')
        return pid, text, title

    def chunk(self, i: int) -> str:
        _, text, title = self.get(i)
        return f"Title: {title}\nText: {text}"

    def iter_batches(self, start: int, stop: int, batch: int) -> Iterator[Tuple[int, List[str]]]:
        for s in range(start, stop, batch):
            e = min(stop, s + batch)
            yield s, [self.chunk(i) for i in range(s, e)]


# ---------------------------------------------------------------------------
# Encoders
# ---------------------------------------------------------------------------

class HashEncoder:
    """Deterministic numpy stand-in: character-trigram hashing + random projection.
    Retrieval quality is meaningless; it exists to test plumbing without torch."""

    def __init__(self, dim: int = 64, seed: int = 42, buckets: int = 4096):
        rng = np.random.default_rng(seed)
        self.dim = dim
        self.buckets = buckets
        self.proj = rng.normal(size=(buckets, dim)).astype("float32")

    def _bag(self, t: str) -> np.ndarray:
        t = t.lower()
        idx = [(hash(t[i:i + 3]) & 0x7FFFFFFF) % self.buckets for i in range(max(1, len(t) - 2))]
        return np.bincount(idx, minlength=self.buckets).astype("float32")

    def encode(self, texts: Sequence[str], is_query: bool = False) -> np.ndarray:
        h = np.stack([self._bag(t) for t in texts])
        v = h @ self.proj
        v /= (np.linalg.norm(v, axis=1, keepdims=True) + 1e-9)
        return v.astype("float32")


class BGEEncoder:
    def __init__(self, name: str = "BAAI/bge-large-en-v1.5", device: str = "cuda",
                 fp16: bool = True, batch_size: int = 512, query_prefix: str = BGE_QUERY_PREFIX):
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(name, device=device)
        if fp16 and device.startswith("cuda"):
            self.model.half()
        self.dim = self.model.get_sentence_embedding_dimension()
        self.batch_size = batch_size
        self.query_prefix = query_prefix

    def encode(self, texts: Sequence[str], is_query: bool = False) -> np.ndarray:
        if is_query and self.query_prefix:
            texts = [self.query_prefix + t for t in texts]
        v = self.model.encode(list(texts), batch_size=self.batch_size,
                              normalize_embeddings=True, convert_to_numpy=True,
                              show_progress_bar=False)
        return np.asarray(v, dtype="float32")


def make_encoder(kind: str, dim_hint: int = 1024, device: str = "cuda"):
    if kind == "hash":
        return HashEncoder(dim=min(dim_hint, 64))
    if kind == "bge":
        return BGEEncoder(device=device)
    raise ValueError(f"unknown encoder {kind!r}")


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------

def _shard_path(out: str, start: int) -> str:
    return os.path.join(out, f"vectors_{start:012d}.npy")


def encode_corpus(store: PassageStore, encoder, out: str, checkpoint_every: int,
                  batch: int = 512, log_every: int = 20) -> Tuple[int, int]:
    """Encode to fp16 shards of `checkpoint_every` rows. Resumes on existing shards."""
    os.makedirs(out, exist_ok=True)
    n = len(store)
    dim = None
    t0 = time.time()
    done_rows = 0
    for start in range(0, n, checkpoint_every):
        stop = min(n, start + checkpoint_every)
        p = _shard_path(out, start)
        if os.path.exists(p):
            v = np.load(p, mmap_mode="r")
            if v.shape[0] == stop - start:
                dim = v.shape[1]
                done_rows += v.shape[0]
                continue
        parts = []
        for bi, (_s, texts) in enumerate(store.iter_batches(start, stop, batch)):
            parts.append(encoder.encode(texts).astype("float16"))
            if bi % log_every == 0:
                rate = (done_rows + sum(len(x) for x in parts)) / max(1e-9, time.time() - t0)
                print(f"  encode {start + sum(len(x) for x in parts):>10,}/{n:,}  {rate:,.0f} passages/s", flush=True)
        shard = np.concatenate(parts)
        dim = shard.shape[1]
        np.save(p + ".tmp.npy", shard)
        os.replace(p + ".tmp.npy", p)
        done_rows += shard.shape[0]
    return n, int(dim)


def iter_shards(out: str) -> Iterator[Tuple[int, np.ndarray]]:
    for f in sorted(os.listdir(out)):
        if f.startswith("vectors_") and f.endswith(".npy") and ".tmp" not in f:
            yield int(f[len("vectors_"):-4]), np.load(os.path.join(out, f), mmap_mode="r")


def build_faiss(out: str, n: int, dim: int, nlist: int, m: int, nbits: int,
                train_sample: int, seed: int = 42, flat_threshold: int = 200_000) -> str:
    """IVF-PQ over all shards; exact Flat index when the corpus is small."""
    import faiss
    rng = np.random.default_rng(seed)
    if n <= flat_threshold:
        index = faiss.IndexFlatIP(dim)
        kind = "flat"
    else:
        quant = faiss.IndexFlatIP(dim)
        index = faiss.IndexIVFPQ(quant, dim, nlist, m, nbits, faiss.METRIC_INNER_PRODUCT)
        # training sample drawn across shards
        per_shard = max(1, train_sample // max(1, -(-n // next(iter_shards(out))[1].shape[0])))
        sample = []
        for _start, v in iter_shards(out):
            take = min(per_shard, v.shape[0])
            idx = np.sort(rng.choice(v.shape[0], size=take, replace=False))
            sample.append(np.asarray(v[idx], dtype="float32"))
        sample = np.concatenate(sample)[:train_sample]
        print(f"  training IVF-PQ on {sample.shape[0]:,} vectors", flush=True)
        index.train(sample)
        kind = "ivfpq"
    for start, v in iter_shards(out):
        index.add(np.asarray(v, dtype="float32"))
        print(f"  added {start + v.shape[0]:>10,}/{n:,}", flush=True)
    path = os.path.join(out, "index.faiss")
    faiss.write_index(index, path)
    return kind


def recall_check(out: str, index_path: str, k: int = 20, n_queries: int = 1000,
                 subset: int = 2_000_000, nprobe: int = 64, seed: int = 42) -> dict:
    """recall@k of the built index against exact search over a prefix subset."""
    import faiss
    rng = np.random.default_rng(seed)
    vecs = []
    total = 0
    for _start, v in iter_shards(out):
        take = min(v.shape[0], subset - total)
        if take <= 0:
            break
        vecs.append(np.asarray(v[:take], dtype="float32"))
        total += take
    X = np.concatenate(vecs)
    flat = faiss.IndexFlatIP(X.shape[1])
    flat.add(X)
    q_idx = rng.choice(X.shape[0], size=min(n_queries, X.shape[0]), replace=False)
    Q = X[q_idx]
    _d, exact = flat.search(Q, k)
    index = faiss.read_index(index_path)
    if hasattr(index, "nprobe"):
        index.nprobe = nprobe
    _d, approx = index.search(Q, k)
    # approx ids are global; restrict to the subset for comparability
    hits = 0
    for e, a in zip(exact, approx):
        hits += len(set(e.tolist()) & set(a.tolist()))
    return {"subset": int(X.shape[0]), "n_queries": int(len(q_idx)), "k": k,
            "recall_at_k": hits / (len(q_idx) * k)}


def build_index(tsv_path: str, out: str, encoder_kind: str, checkpoint_every: int,
                nlist: int = 32768, m: int = 64, nbits: int = 8, train_sample: int = 1_000_000,
                limit: Optional[int] = None, device: str = "cuda", batch: int = 512,
                recall_subset: int = 2_000_000) -> dict:
    t0 = time.time()
    store = PassageStore(tsv_path, limit=limit)
    print(f"corpus: {len(store):,} passages from {tsv_path}")
    encoder = make_encoder(encoder_kind, device=device)
    n, dim = encode_corpus(store, encoder, out, checkpoint_every, batch=batch)
    t_enc = time.time() - t0
    print(f"encoded {n:,} x {dim} in {t_enc/3600:.2f} h")
    kind = build_faiss(out, n, dim, nlist=min(nlist, max(1, n // 39)), m=m if dim % m == 0 else 8,
                       nbits=nbits, train_sample=min(train_sample, n))
    rc = recall_check(out, os.path.join(out, "index.faiss"), subset=min(recall_subset, n))
    manifest = {"tsv": os.path.abspath(tsv_path), "n_passages": n, "dim": dim,
                "encoder": encoder_kind, "index_kind": kind, "checkpoint_every": checkpoint_every,
                "encode_hours": round(t_enc / 3600, 3), "recall_check": rc,
                "limit": limit, "built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    with open(os.path.join(out, "manifest.json"), "w") as fh:
        json.dump(manifest, fh, indent=1)
    print(f"index: {kind}; recall@{rc['k']} vs exact on {rc['subset']:,} subset = {rc['recall_at_k']:.3f}")
    return manifest


# ---------------------------------------------------------------------------
# Load + search
# ---------------------------------------------------------------------------

@dataclass
class Hit:
    row: int
    score: float
    pid: str
    title: str
    text: str

    def chunk(self) -> str:
        return f"Title: {self.title}\nText: {self.text}"


class BM25TSVIndex:
    """BM25 over a PassageStore. Same .search interface as DenseIndex. For
    laptop validation of H2 on meaningful retrievals, and as the sparse arm of
    the retriever comparison. Weaker than dense; any r it finds is a lower
    bound (see retrieval/bm25_only.py)."""

    def __init__(self, tsv_path: str, limit: Optional[int] = None):
        from rank_bm25 import BM25Okapi
        from ..metrics.qa import get_tokens
        self.store = PassageStore(tsv_path, limit=limit)
        self._tok = get_tokens
        docs = [self.store.chunk(i) for i in range(len(self.store))]
        self.bm25 = BM25Okapi([get_tokens(d) for d in docs])
        self.manifest = {"tsv": os.path.abspath(tsv_path), "n_passages": len(self.store),
                         "encoder": "bm25", "index_kind": "bm25", "limit": limit,
                         "recall_check": {"recall_at_k": 1.0, "k": None, "note": "exact"}}

    def search(self, queries: Sequence[str], k: int) -> List[List[Hit]]:
        out = []
        for q in queries:
            scores = self.bm25.get_scores(self._tok(q))
            order = np.lexsort((np.arange(len(scores)), -scores))[:k]
            hits = []
            for i in order:
                pid, text, title = self.store.get(int(i))
                hits.append(Hit(int(i), float(scores[i]), pid, title, text))
            out.append(hits)
        return out


_FTS_STOP = {
    "a", "an", "the", "of", "in", "on", "at", "to", "for", "by", "with", "and", "or", "is", "was",
    "are", "were", "be", "been", "who", "whom", "whose", "what", "which", "where", "when", "how",
    "did", "does", "do", "that", "this", "it", "its", "from", "as", "has", "had", "have",
}


class FTS5Index:
    """BM25 over a SQLite FTS5 table built by scripts/build_fts5_wiki.py.

    Query = OR of the question's content tokens, ranked by FTS5's bm25(). This
    is a standard BM25 retriever, weaker than dense; r it finds is a lower
    bound. Same .search interface as DenseIndex."""

    def __init__(self, db_path: str):
        import sqlite3
        self.con = sqlite3.connect(db_path)
        self.con.execute("PRAGMA cache_size=-400000")
        mp = db_path + ".manifest.json"
        self.manifest = json.load(open(mp)) if os.path.exists(mp) else {
            "tsv": db_path, "n_passages": self.con.execute("SELECT count(*) FROM psgs").fetchone()[0],
            "encoder": "bm25-fts5", "index_kind": "fts5", "limit": None,
            "recall_check": {"recall_at_k": 1.0, "k": None}}

    @staticmethod
    def _terms(q: str) -> List[str]:
        import re
        toks = re.findall(r"[A-Za-z0-9]+", q.lower())
        return [t for t in toks if t not in _FTS_STOP and len(t) > 1]

    def search(self, queries: Sequence[str], k: int) -> List[List[Hit]]:
        out = []
        for q in queries:
            terms = self._terms(q)
            if not terms:
                out.append([])
                continue
            match = " OR ".join(f'"{t}"' for t in terms)
            cur = self.con.execute(
                "SELECT rowid, title, text, rank FROM psgs WHERE psgs MATCH ? ORDER BY rank LIMIT ?",
                (match, k))
            out.append([Hit(int(r[0]), -float(r[3]), str(r[0]), r[1], r[2]) for r in cur.fetchall()])
        return out


class DenseIndex:
    def __init__(self, out: str, device: str = "cuda", nprobe: int = 64):
        import faiss
        self.manifest = json.load(open(os.path.join(out, "manifest.json")))
        self.index = faiss.read_index(os.path.join(out, "index.faiss"))
        if hasattr(self.index, "nprobe"):
            self.index.nprobe = nprobe
        self.store = PassageStore(self.manifest["tsv"], limit=self.manifest.get("limit"))
        self.encoder = make_encoder(self.manifest["encoder"], device=device)

    def search(self, queries: Sequence[str], k: int) -> List[List[Hit]]:
        Q = self.encoder.encode(list(queries), is_query=True)
        D, I = self.index.search(Q, k)
        out = []
        for drow, irow in zip(D, I):
            hits = []
            for d, i in zip(drow, irow):
                if i < 0:
                    continue
                pid, text, title = self.store.get(int(i))
                hits.append(Hit(int(i), float(d), pid, title, text))
            out.append(hits)
        return out
