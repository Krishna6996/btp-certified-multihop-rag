"""S7: is r ~ 1 a property of multi-hop QA, or an artifact of MuSiQue?

THE QUESTION. Every redundancy number so far came from MuSiQue's curated
20-paragraph pools. MuSiQue was built by composing single-hop Wikidata
relations, so each hop has exactly ONE supporting paragraph BY CONSTRUCTION.
Concluding "multi-hop bridge facts are low-redundancy" from that would be
reading a dataset construction choice as a fact about the world.

S7 measures r for the SAME facts on real Wikipedia, which has natural fact
duplication. If r rises above 3 the redundancy wall is a MuSiQue artifact and
the certification programme is viable on a real corpus. If r stays ~1 the wall
is a property of bridge facts and the negative result is corpus-independent.

NO ANSWER LEAKAGE. The search query is the sub-question ONLY. Including the gold
answer would bias retrieval toward answer-bearing pages and manufacture the
redundancy under test. The gold answer is used only for scoring, never for
retrieval. This is the single most important design constraint in this script.

COMPARABILITY. Uses the naturalized sub-question form, matching EA0's
naturalized arm, so corpus is the only variable that changes.
"""
import argparse
import collections
import concurrent.futures as cf
import json
import os
import sys
import threading

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from btp.seed import set_seed, SEED                              # noqa: E402
from btp.data import musique                                     # noqa: E402
from btp.data.naturalize import naturalize                       # noqa: E402
from btp.data.wikipedia import corpus_for                        # noqa: E402
from btp.decompose.canonical import is_comparison_question       # noqa: E402
from btp.retrieval.bm25_only import BM25Retriever                # noqa: E402
from btp.defenses.robustrag import ISOLATED_PROMPT               # noqa: E402
from btp.metrics.qa import is_abstention, exact_match, token_f1  # noqa: E402
from btp.theory.certify import vote                              # noqa: E402
from btp.cost import estimate, preflight, Ledger                 # noqa: E402
from btp.io import write_jsonl                                   # noqa: E402

_lock = threading.Lock()


def run_concurrent(fn, jobs, workers, desc):
    out = [None] * len(jobs)
    done = 0
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(fn, j): i for i, j in enumerate(jobs)}
        for fut in cf.as_completed(futs):
            i = futs[fut]
            try:
                out[i] = fut.result()
            except Exception as e:                       # noqa: BLE001
                out[i] = {"error": f"{type(e).__name__}: {e}"}
            with _lock:
                done += 1
                if done % 100 == 0 or done == len(jobs):
                    print(f"  {desc}: {done}/{len(jobs)}", flush=True)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--musique", default="data/musique_ans_v1.0_dev.jsonl")
    ap.add_argument("--model", default="claude-sonnet-5")
    ap.add_argument("--n", type=int, default=25)
    ap.add_argument("--k", type=int, default=20)
    ap.add_argument("--pages", type=int, default=8)
    ap.add_argument("--effort", default="low")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--cap-usd", type=float, default=4.0)
    ap.add_argument("--i-accept-the-cost", action="store_true")
    ap.add_argument("--out", default="runs/s7")
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()

    set_seed(args.seed)
    items = [it for it in musique.load(args.musique, n_hops=2, limit=None)
             if not is_comparison_question(it.question)]
    targets = [it for it in items if it.supporting_paragraph(0)][: args.n]
    print(f"{len(targets)} target items (hop 0)")

    # ---- stage 1: build a real-Wikipedia corpus per target, no answer leak ----
    print("\nstage 1: fetching Wikipedia (serialized, API etiquette)")
    pools = []
    for i, it in enumerate(targets, 1):
        sub_q = naturalize(it.hops[0].question).text
        gold = it.hops[0].answer
        assert gold.lower() not in sub_q.lower(), \
            f"ANSWER LEAK in query for {it.qid}: {gold!r} appears in {sub_q!r}"
        passages = corpus_for(sub_q, n_pages=args.pages)
        pools.append({"qid": it.qid, "sub_question": sub_q, "gold": gold,
                      "passages": passages})
        if i % 5 == 0 or i == len(targets):
            print(f"  {i}/{len(targets)}  last pool: {len(passages)} passages "
                  f"from {len({p.title for p in passages})} pages", flush=True)

    usable = [p for p in pools if len(p["passages"]) >= args.k]
    print(f"\n{len(usable)}/{len(pools)} pools have at least k={args.k} passages")
    if not usable:
        print("FATAL: no usable pools")
        return 2

    # ---- stage 2: BM25 rank within each pool, then isolated generation ----
    jobs = []
    for p in usable:
        chunks = [x.as_chunk() for x in p["passages"]]
        ret = BM25Retriever(chunks)
        docs, idxs, scores = ret.retrieve(p["sub_question"], k=args.k)
        for rank, (doc, di, sc) in enumerate(zip(docs, idxs, scores)):
            jobs.append({"qid": p["qid"], "rank": rank,
                         "sub_question": p["sub_question"], "gold": p["gold"],
                         "page_title": p["passages"][di].title,
                         "bm25_score": sc, "passage": doc})
    print(f"\nstage 2: {len(jobs)} isolated-generation calls")
    est = estimate(args.model, len(jobs), 300, 9, batch=False)
    preflight(est, args.cap_usd, override=args.i_accept_the_cost)

    from btp.models.anthropic_backbone import AnthropicBackbone
    ledger = Ledger(os.path.join(args.out, "spend.jsonl"))
    llm = AnthropicBackbone(model=args.model, effort=args.effort,
                            max_new_tokens=64, ledger=ledger, tag="s7")

    def do(j):
        txt = llm.generate(ISOLATED_PROMPT.format(passage=j["passage"],
                                                  question=j["sub_question"]))[0]
        return {**{kk: vv for kk, vv in j.items() if kk != "passage"},
                "answer": txt, "abstained": is_abstention(txt),
                "correct": bool(exact_match(txt, j["gold"])),
                "f1": token_f1(txt, j["gold"])}

    rows = run_concurrent(do, jobs, args.workers, "S7")
    write_jsonl(os.path.join(args.out, "rows.jsonl"), [r for r in rows if r])
    ok = [r for r in rows if r and "error" not in r]

    # ---- analysis ----
    by_q = collections.defaultdict(list)
    for r in ok:
        by_q[r["qid"]].append(r)
    for v in by_q.values():
        v.sort(key=lambda x: x["rank"])

    rs, pages_supporting, curve = [], [], []
    for qid, v in by_q.items():
        n_corr = sum(1 for x in v if x["correct"])
        rs.append(n_corr)
        pages_supporting.append(len({x["page_title"] for x in v if x["correct"]}))
    n = len(rs)
    dist = collections.Counter(rs)

    print(f"\n=== r on REAL WIKIPEDIA, k={args.k}, {n} facts ===")
    print(f"  mean r   = {sum(rs)/n:.2f}")
    print(f"  median r = {sorted(rs)[n//2]}")
    print(f"  distribution: {dict(sorted(dist.items()))}")
    print(f"  distinct supporting PAGES (mean) = {sum(pages_supporting)/n:.2f}")

    print(f"\n  {'threshold':<26} {'frac of facts':>14}")
    for thr, label in ((1, "r >= 1  (any support)"),
                       (2, "r >= 2"),
                       (3, "r >= 3  (cert f=1, keyword)"),
                       (4, "r >= 4  (cert f=1, string)"),
                       (5, "r >= 5  (cert f=2, keyword)")):
        print(f"  {label:<26} {sum(x >= thr for x in rs)/n:>14.2f}")

    cert_str = sum(1 for rr in rs
                   if vote(args.k, rr, 1, 1, "disjoint", "displacement").certified)
    print(f"\n  certifiable f=1 under the string-voting bound: {cert_str}/{n} "
          f"= {cert_str/n:.2f}")

    for k in (1, 3, 5, 10, 20):
        if k > args.k:
            continue
        sub = [sum(1 for x in v[:k] if x["correct"]) for v in by_q.values()]
        curve.append({"k": k, "mean_r": sum(sub)/n,
                      "frac_r_ge_3": sum(x >= 3 for x in sub)/n})
    print(f"\n  r(k) on Wikipedia:")
    for c in curve:
        print(f"    k={c['k']:>3}  mean r={c['mean_r']:.2f}  "
              f"frac r>=3 = {c['frac_r_ge_3']:.2f}")

    os.makedirs("results/s7", exist_ok=True)
    json.dump({"config": vars(args), "n_facts": n, "mean_r": sum(rs)/n,
               "median_r": sorted(rs)[n//2], "distribution": dict(dist),
               "mean_distinct_supporting_pages": sum(pages_supporting)/n,
               "frac_ge": {str(t): sum(x >= t for x in rs)/n for t in (1,2,3,4,5)},
               "cert_f1_string_bound": cert_str/n, "r_of_k": curve,
               "per_fact_r": rs},
              open("results/s7/wikipedia_r.json", "w"), indent=1)

    print("\n=== comparison with MuSiQue ===")
    print(f"  MuSiQue curated pool (EA0)   : mean r ~ 0.70")
    print(f"  MuSiQue pooled 15k (S3)      : mean r ~ 0.75")
    print(f"  real Wikipedia (S7)          : mean r = {sum(rs)/n:.2f}")

    print("\n=== measured spend ===")
    print(ledger.report())
    print("\nCAVEATS: live Wikipedia not the Dec 2018 dump; MediaWiki page-level")
    print("search then word-window chunking, not passage-level dense retrieval.")
    print("Neither affects whether natural fact duplication EXISTS, which is the")
    print("question under test.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
