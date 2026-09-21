"""S13: forward-citation novelty sweep (pre-registration standing rule 5).

Pulls every paper that cites an anchor paper from Semantic Scholar, then greps
title+abstract for the themes this thesis claims. Anything positioning itself
against certified RAG almost has to cite one of the anchors, so this is a
tighter net than arXiv abstract-field keyword intersections, which S9 showed
miss papers one citation away (Weller et al., EACL 2024).

Anchors (arXiv ids):
    2405.15556  RobustRAG          2402.07867  PoisonedRAG
    2509.23519  ReliabilityRAG     2212.10002  Weller et al.
    2607.00422  KidnapRAG          2506.04390  Through the Stealth Lens

Usage:
    python experiments/s13_forward_citation_sweep.py --fetch   # network
    python experiments/s13_forward_citation_sweep.py            # grep cached

Without an API key Semantic Scholar rate-limits hard (HTTP 429). The script
sleeps between anchors and retries; set S2_API_KEY to avoid it. The cached
result of the 2026-09-21 run lives in results/novelty/. KidnapRAG and Stealth
Lens citers were NOT fetched on that run (429 on every retry) and are the known
gap; re-run with --fetch and a key to close it.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.request
import urllib.error

ANCHORS = {
    "2405.15556": "RobustRAG",
    "2402.07867": "PoisonedRAG",
    "2509.23519": "ReliabilityRAG",
    "2212.10002": "Weller et al. (CAR)",
    "2607.00422": "KidnapRAG",
    "2506.04390": "Through the Stealth Lens",
}

THEMES = {
    "MULTIHOP_OR_DECOMP": r"multi-?hop|multi-?step|decompos|sub-?quer|sub-?question|iterative retriev|agentic|reasoning chain|deep research|search agent",
    "CERTIFIED": r"certif|provabl|guarantee|formal",
    "REDUNDANCY": r"redundan|supporting passages|number of (relevant|supporting)|evidence count|majority",
    "QUERY_SIDE": r"query (augment|rewrit|reformul|paraphras)|augmented quer",
    "ISOLATION": r"isolat|partition|aggregat",
}

CACHE = "results/novelty/forward_citations_2026-09-21.json"


def fetch(anchor: str, key: str | None, retries: int = 4) -> list:
    url = (f"https://api.semanticscholar.org/graph/v1/paper/arXiv:{anchor}"
           f"/citations?fields=title,abstract,year,externalIds&limit=1000")
    hdr = {"x-api-key": key} if key else {}
    for i in range(retries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=hdr), timeout=60) as r:
                return json.load(r).get("data", [])
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = 20 * (i + 1)
                print(f"  429 on {anchor}, sleeping {wait}s", file=sys.stderr)
                time.sleep(wait)
                continue
            raise
    print(f"  giving up on {anchor}", file=sys.stderr)
    return []


def build(fetched: dict) -> dict:
    papers = {}
    for anchor, rows in fetched.items():
        for c in rows:
            p = c.get("citingPaper", {})
            if not p or not p.get("title"):
                continue
            pid = p["paperId"]
            if pid not in papers:
                papers[pid] = {"title": p["title"], "abstract": p.get("abstract") or "",
                               "year": p.get("year"),
                               "arxiv": (p.get("externalIds") or {}).get("ArXiv"),
                               "cites": []}
            if anchor not in papers[pid]["cites"]:
                papers[pid]["cites"].append(anchor)
    return papers


def hits(p: dict, pat: str) -> bool:
    return re.search(pat, p["title"] + " " + p["abstract"], re.I) is not None


def report(papers: dict) -> None:
    print(f"unique citing papers: {len(papers)}")
    by_anchor = {}
    for p in papers.values():
        for a in p["cites"]:
            by_anchor[a] = by_anchor.get(a, 0) + 1
    for a, n in sorted(by_anchor.items()):
        print(f"  {a} {ANCHORS.get(a, a):<28} {n}")

    def show(title, pred):
        rows = [p for p in papers.values() if pred(p)]
        rows.sort(key=lambda p: -(p["year"] or 0))
        print(f"\n=== {title} ({len(rows)}) ===")
        for p in rows:
            print(f"- [{p['year']}] {p['title']}  (arXiv:{p['arxiv']})")

    show("A: MULTIHOP/DECOMP and CERTIFIED  <- direct scoop candidates, inspect each",
         lambda p: hits(p, THEMES["MULTIHOP_OR_DECOMP"]) and hits(p, THEMES["CERTIFIED"]))
    show("B: MULTIHOP/DECOMP only",
         lambda p: hits(p, THEMES["MULTIHOP_OR_DECOMP"]) and not hits(p, THEMES["CERTIFIED"]))
    show("C: REDUNDANCY-themed", lambda p: hits(p, THEMES["REDUNDANCY"]))
    show("D: QUERY-SIDE", lambda p: hits(p, THEMES["QUERY_SIDE"]))
    show("E: CERTIFIED, not multi-hop",
         lambda p: hits(p, THEMES["CERTIFIED"]) and not hits(p, THEMES["MULTIHOP_OR_DECOMP"]))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--out", default=CACHE)
    args = ap.parse_args()

    if args.fetch:
        key = os.environ.get("S2_API_KEY")
        fetched = {}
        for a in ANCHORS:
            print(f"fetching citers of {a} ({ANCHORS[a]})")
            fetched[a] = fetch(a, key)
            print(f"  {len(fetched[a])}")
            time.sleep(3)
        papers = build(fetched)
        os.makedirs(os.path.dirname(args.out), exist_ok=True)
        json.dump(papers, open(args.out, "w"), indent=1)
    else:
        papers = json.load(open(args.out))
    report(papers)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
