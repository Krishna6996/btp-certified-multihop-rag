"""Fetch real Wikipedia passages via the MediaWiki API.

WHY THIS EXISTS. Every redundancy number measured so far came from MuSiQue's
curated 20-paragraph pools. MuSiQue was built by composing single-hop Wikidata
relations, so each hop has exactly ONE supporting paragraph by construction.
Measuring r=1 there and concluding "multi-hop bridge facts are low-redundancy"
would be reading a dataset construction choice as a fact about the world.

Real Wikipedia has natural fact duplication: many articles mention that Luc
Besson directed Leon. This module fetches that corpus for a handful of target
facts, so redundancy can be measured on a real corpus WITHOUT building a
21M-passage dense index.

FIDELITY CAVEATS, to state wherever results from this are reported:
 - MediaWiki search is page-level relevance; the standard setup in this
   literature is passage-level dense retrieval over the Dec 2018 dump. Ranking
   differs.
 - This is live Wikipedia, not the 2018 snapshot, so it is not directly
   comparable to published numbers.
 - Chunking here is a fixed word-count window, not the dump's canonical
   100-word passages.
None of those affect the question under test, which is whether natural fact
duplication exists at all.

API etiquette: a descriptive User-Agent is required by Wikimedia policy, and
requests are serialized with a delay. Do not raise the concurrency.
"""
import hashlib
import json
import os
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Dict, List, Optional

API = "https://en.wikipedia.org/w/api.php"
UA = "IITD-BTP-RAG-Robustness-Research/0.1 (academic; contact via github)"
_DELAY = 1.0   # Wikimedia rate-limits anonymous callers; do not lower


@dataclass
class WikiPassage:
    title: str
    text: str
    chunk_index: int

    def as_chunk(self) -> str:
        return f"Title: {self.title}\nText: {self.text}"


class WikiFetchError(RuntimeError):
    """Raised when the API genuinely fails, so a rate limit can never be
    mistaken for absent content.

    An earlier version of this module caught every exception and returned None.
    That turned an HTTP 429 into "this page has no text", which in turn would
    have produced a measured redundancy of zero and the conclusion that
    Wikipedia contains no supporting passages. Errors must be loud here."""


_CACHE_DIR = os.environ.get("BTP_WIKI_CACHE", ".cache/wikipedia")
_stats = {"http": 0, "cache": 0, "retries": 0, "errors": 0}


def fetch_stats() -> dict:
    return dict(_stats)


def _cache_path(params: Dict[str, str]) -> str:
    key = hashlib.sha256(
        json.dumps(params, sort_keys=True).encode()).hexdigest()[:24]
    return os.path.join(_CACHE_DIR, f"{key}.json")


def _get(params: Dict[str, str], max_retries: int = 5) -> dict:
    """One API call, disk-cached, with backoff on 429/5xx.

    The cache makes reruns free and keeps load off Wikimedia; delete
    .cache/wikipedia to force refetching.
    """
    params = {**params, "format": "json"}
    cp = _cache_path(params)
    if os.path.exists(cp):
        _stats["cache"] += 1
        with open(cp) as fh:
            return json.load(fh)

    url = f"{API}?{urllib.parse.urlencode(params)}"
    delay = 1.0
    last = None
    for attempt in range(max_retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            time.sleep(_DELAY)
            with urllib.request.urlopen(req, timeout=30) as fh:
                d = json.loads(fh.read().decode())
            _stats["http"] += 1
            os.makedirs(_CACHE_DIR, exist_ok=True)
            with open(cp, "w") as fh:
                json.dump(d, fh)
            return d
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (429, 500, 502, 503, 504):
                _stats["retries"] += 1
                time.sleep(delay)
                delay *= 2
                continue
            break
        except Exception as e:                           # noqa: BLE001
            last = e
            _stats["retries"] += 1
            time.sleep(delay)
            delay *= 2
    _stats["errors"] += 1
    raise WikiFetchError(f"{params.get('action')} failed after "
                         f"{max_retries} attempts: {last}")


def search_titles(query: str, limit: int = 10) -> List[str]:
    """Page titles matching a free-text query."""
    d = _get({"action": "query", "list": "search", "srsearch": query,
              "srlimit": str(limit)})
    return [h["title"] for h in d.get("query", {}).get("search", [])]


def fetch_extract(title: str) -> Optional[str]:
    """Plain-text extract of one page."""
    d = _get({"action": "query", "prop": "extracts", "titles": title,
              "explaintext": "1", "redirects": "1"})
    pages = d.get("query", {}).get("pages", {})
    for _, p in pages.items():
        if "extract" in p:
            return p["extract"]
    return None


def chunk_words(title: str, text: str, words_per_chunk: int = 110,
                max_chunks: int = 12) -> List[WikiPassage]:
    """Fixed-width word windows. Sections headers are dropped."""
    clean = [ln for ln in text.split("\n")
             if ln.strip() and not ln.strip().startswith("==")]
    toks = " ".join(clean).split()
    out = []
    for i in range(0, len(toks), words_per_chunk):
        if len(out) >= max_chunks:
            break
        piece = " ".join(toks[i:i + words_per_chunk])
        if len(piece.split()) < 20:
            continue
        out.append(WikiPassage(title=title, text=piece, chunk_index=len(out)))
    return out


def corpus_for(query: str, n_pages: int = 8, words_per_chunk: int = 110,
               max_chunks_per_page: int = 12) -> List[WikiPassage]:
    """Search, fetch, chunk. Returns a flat passage list for one target fact."""
    passages: List[WikiPassage] = []
    for title in search_titles(query, limit=n_pages):
        ex = fetch_extract(title)
        if not ex:
            continue
        passages.extend(chunk_words(title, ex, words_per_chunk,
                                    max_chunks_per_page))
    return passages


# ---------------------------------------------------------------------------
# Oracle-anchored corpus construction
# ---------------------------------------------------------------------------
#
# MediaWiki full-text search proved too weak to measure corpus redundancy:
# on a sample of 8 MuSiQue sub-questions it returned ZERO titles for 3 and
# largely irrelevant pages for others. Using it would conflate "Wikipedia lacks
# redundancy for this fact" with "MediaWiki search is bad".
#
# So anchor on the subject page directly, using the dataset's own supporting
# paragraph title, and expand via BACKLINKS: the pages that link to the subject
# are exactly the candidates for redundant mentions of facts about it.
#
# This uses oracle knowledge of where to look, which no deployed retriever has.
# That makes the resulting r an UPPER BOUND on retrievable redundancy, and an
# upper bound is the stronger thing to report here: if r < 3 even with oracle
# anchoring, then no retriever can reach the certification threshold, and the
# redundancy wall is a property of the corpus rather than of ranking.

def backlinks(title: str, limit: int = 40) -> List[str]:
    """Titles of pages linking to `title`. Article namespace only."""
    d = _get({"action": "query", "list": "backlinks", "bltitle": title,
              "bllimit": str(limit), "blnamespace": "0",
              "blfilterredir": "nonredirects"})
    return [b["title"] for b in d.get("query", {}).get("backlinks", [])]


def page_exists(title: str) -> bool:
    d = _get({"action": "query", "titles": title, "redirects": "1"})
    pages = d.get("query", {}).get("pages", {})
    return not any(k == "-1" for k in pages)


def oracle_corpus(subject_title: str, n_backlinks: int = 20,
                  words_per_chunk: int = 110,
                  max_chunks_per_page: int = 8) -> Dict[str, object]:
    """Subject page plus pages linking to it, chunked into passages.

    Returns {"passages": [...], "n_pages": int, "resolved": bool}. `resolved` is
    False when the subject title does not exist in current Wikipedia, which
    happens because MuSiQue was built from the Dec 2018 dump and some titles
    have since moved.
    """
    if not page_exists(subject_title):
        return {"passages": [], "n_pages": 0, "resolved": False}

    titles = [subject_title] + backlinks(subject_title, limit=n_backlinks)
    passages: List[WikiPassage] = []
    seen_pages = 0
    for t in titles:
        ex = fetch_extract(t)
        if not ex:
            continue
        seen_pages += 1
        passages.extend(chunk_words(t, ex, words_per_chunk, max_chunks_per_page))
    return {"passages": passages, "n_pages": seen_pages, "resolved": True}
