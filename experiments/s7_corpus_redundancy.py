"""S7: is r ~ 1 a property of bridge facts, or an artifact of MuSiQue?

Splits a quantity I had been eliding into two:

  R  CORPUS redundancy: how many passages in the corpus assert the fact at all.
     A property of the corpus. Oracle-measurable: search for the co-occurrence
     of the subject and the answer and count articles.

  r  RETRIEVABLE redundancy: how many of the top-k retrieved FROM THE
     SUB-QUESTION ALONE assert the fact. This is the quantity that bounds the
     vote, and it is what every previous step measured.

r <= R always. MuSiQue has R = 1 per hop BY CONSTRUCTION, so r <= 1 there and
the wall is guaranteed. The open question is whether R is larger on a real
corpus, because if R is also ~1 then the wall is a property of bridge facts and
no corpus or retriever can fix it.

This script measures R on live Wikipedia with one search call per fact.
It does NOT measure r, which needs a dense retriever over a passage index.
MediaWiki search was tried and ruled out for that purpose: with question-shaped
queries it returned zero titles for 3 of 8 sampled sub-questions, and its
snippets contained the gold answer in 0-1 of 10 results despite totalhits in the
hundreds or thousands. It does bag-of-words matching, not QA retrieval.
"""
import argparse
import collections
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from btp.seed import set_seed, SEED                              # noqa: E402
from btp.data import musique                                     # noqa: E402
from btp.data.naturalize import naturalize                       # noqa: E402
from btp.decompose.canonical import is_comparison_question       # noqa: E402
from btp.data.wikipedia import API, UA                           # noqa: E402


def total_hits(query: str, retries: int = 5, delay: float = 1.5):
    """Article count matching a full-text query. One small call."""
    params = {"action": "query", "list": "search", "srsearch": query,
              "srlimit": "1", "srprop": "", "srinfo": "totalhits",
              "format": "json"}
    url = f"{API}?{urllib.parse.urlencode(params)}"
    d = delay
    for _ in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as fh:
                r = json.loads(fh.read().decode())
            return r["query"]["searchinfo"]["totalhits"]
        except Exception:                                # noqa: BLE001
            time.sleep(d)
            d *= 2
    return None


def subject_of(hop_question: str) -> str:
    """The relation's subject, i.e. the entity the sub-question is about."""
    n = naturalize(hop_question)
    if n.was_triple and n.subject:
        return n.subject
    # natural-language form: strip the interrogative frame crudely
    q = re.sub(r"^(who|what|where|when|which|whose)\b", "", hop_question,
               flags=re.I)
    q = re.sub(r"[?]", "", q)
    return q.strip()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--musique", default="data/musique_ans_v1.0_dev.jsonl")
    ap.add_argument("--n", type=int, default=25)
    ap.add_argument("--delay", type=float, default=1.5)
    ap.add_argument("--out", default="results/s7")
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()
    set_seed(args.seed)
    os.makedirs(args.out, exist_ok=True)

    items = [it for it in musique.load(args.musique, n_hops=2, limit=None)
             if not is_comparison_question(it.question)]
    targets = [it for it in items
               if it.supporting_paragraph(0) and it.supporting_paragraph(1)][: args.n]
    print(f"{len(targets)} items, measuring R for both hops of each\n")

    rows = []
    for i, it in enumerate(targets, 1):
        gold0 = it.hops[0].answer
        for h in it.hops:
            gold = h.answer
            subj = subject_of(musique.resolve_placeholders(h.question, [gold0]))
            if not subj or not gold:
                continue
            q = f'"{subj}" "{gold}"'
            hits = total_hits(q, delay=args.delay)
            rows.append({"qid": it.qid, "hop": h.index, "subject": subj,
                         "gold": gold, "query": q, "total_hits": hits})
            time.sleep(args.delay)
        if i % 5 == 0 or i == len(targets):
            print(f"  {i}/{len(targets)} items", flush=True)

    ok = [r for r in rows if r["total_hits"] is not None]
    failed = len(rows) - len(ok)
    print(f"\n{len(ok)} measurements ({failed} API failures)")

    hits = sorted(r["total_hits"] for r in ok)
    n = len(hits)

    def frac_ge(t):
        return sum(1 for h in hits if h >= t) / n

    print(f"\n=== R, corpus redundancy on live Wikipedia ===")
    print(f"  median R = {hits[n//2]}")
    print(f"  mean R   = {sum(hits)/n:.0f}")
    print(f"  min / max = {hits[0]} / {hits[-1]}")
    print(f"\n  {'threshold':<34} {'frac of facts':>14}")
    for t, lab in ((1, "R >= 1  (fact present at all)"),
                   (3, "R >= 3  (cert f=1, keyword agg)"),
                   (4, "R >= 4  (cert f=1, string vote)"),
                   (5, "R >= 5  (cert f=2, keyword agg)"),
                   (10, "R >= 10"),
                   (50, "R >= 50")):
        print(f"  {lab:<34} {frac_ge(t):>14.2f}")

    by_hop = collections.defaultdict(list)
    for r in ok:
        by_hop[r["hop"]].append(r["total_hits"])
    print(f"\n  by hop:")
    for hp in sorted(by_hop):
        v = sorted(by_hop[hp])
        print(f"    hop {hp}: median {v[len(v)//2]}, "
              f"frac R>=3 = {sum(1 for x in v if x >= 3)/len(v):.2f}  (n={len(v)})")

    json.dump({"config": vars(args), "n": n, "api_failures": failed,
               "median_R": hits[n//2], "mean_R": sum(hits)/n,
               "min_R": hits[0], "max_R": hits[-1],
               "frac_ge": {str(t): frac_ge(t) for t in (1, 3, 4, 5, 10, 50)},
               "rows": rows},
              open(os.path.join(args.out, "corpus_redundancy_R.json"), "w"),
              indent=1)

    print(f"\n=== comparison ===")
    print(f"  MuSiQue R (by construction)      : 1")
    print(f"  live Wikipedia R (median)        : {hits[n//2]}")
    print(f"  certification threshold          : 3 (keyword agg, f=1)")
    print(f"\n  MEASURED r (retrievable) so far, all on MuSiQue pools:")
    print(f"    EA0 curated pool               : 0.70")
    print(f"    S3 pooled 15k, BM25            : 0.75")
    print(f"    S1 slot vote                   : 1.26")

    print("\nWHAT THIS SHOWS. If R is far above 3, MuSiQue's R=1 is a dataset")
    print("artifact and the corpus is NOT the obstacle. The obstacle is then")
    print("whether a retriever surfaces redundant evidence, which is unmeasured")
    print("and needs a dense passage index. See Needs HPC in the research log.")
    print("\nWHAT IT DOES NOT SHOW. total_hits counts articles CO-MENTIONING the")
    print("subject and answer, which is an upper bound on assertion of the")
    print("relation: a filmography listing co-mentions without asserting in a")
    print("form an isolated group could answer from. R is an upper bound on r.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
