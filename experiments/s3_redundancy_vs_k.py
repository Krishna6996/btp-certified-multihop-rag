"""S3: r(k), evidence redundancy as a function of retrieval depth.

WHY. S2 proved certification coverage is governed by corpus redundancy r, not by
defense design: no partition family or group size escapes r >= 2f+1. So r is the
only lever left, and every paper in the dossier fixes k and never reports r.

DEFINITION, operational rather than annotation-based. r is not "how many
paragraphs MuSiQue flagged as supporting" - that flag is defined only inside one
item's 20-paragraph pool and says nothing about a larger corpus. r is the
quantity that actually bounds the vote:

    r(k) = number of the top-k retrieved passages from which an ISOLATED group
           independently produces the correct answer

That is literally n_correct, measured, so it feeds the bound directly.

EFFICIENT DESIGN. Retrieve top-K_MAX once per sub-question and run isolated
generation on all of them. r(k) for every k <= K_MAX is then a prefix count over
the same calls. One pass buys the whole curve.

CORPUS. All 2-hop MuSiQue items pooled into one flat corpus, so passages from
other items can compete and can independently support an answer. This is an
INTERMEDIATE scale, far below Wikipedia, and BM25 is weaker than dense
retrieval, so the r measured here is a LOWER BOUND.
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
from btp.decompose.canonical import is_comparison_question       # noqa: E402
from btp.retrieval.bm25_only import BM25Retriever                # noqa: E402
from btp.defenses.robustrag import ISOLATED_PROMPT               # noqa: E402
from btp.metrics.qa import is_abstention, exact_match            # noqa: E402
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
                if done % 250 == 0 or done == len(jobs):
                    print(f"  {desc}: {done}/{len(jobs)}", flush=True)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--musique", default="data/musique_ans_v1.0_dev.jsonl")
    ap.add_argument("--model", default="claude-sonnet-5")
    ap.add_argument("--n-targets", type=int, default=50, help="items to probe")
    ap.add_argument("--kmax", type=int, default=50)
    ap.add_argument("--effort", default="low")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--cap-usd", type=float, default=8.0)
    ap.add_argument("--i-accept-the-cost", action="store_true")
    ap.add_argument("--out", default="runs/s3")
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()

    set_seed(args.seed)
    items = [it for it in musique.load(args.musique, n_hops=2, limit=None)
             if not is_comparison_question(it.question)]
    print(f"{len(items)} two-hop bridge items available")

    # Pooled corpus over ALL items, deduplicated so identical paragraphs shared
    # between items do not inflate redundancy artificially.
    seen, corpus, provenance = set(), [], []
    for it in items:
        for p in it.paragraphs:
            ch = p.as_chunk()
            if ch in seen:
                continue
            seen.add(ch)
            corpus.append(ch)
            provenance.append({"qid": it.qid, "para_idx": p.idx,
                               "is_supporting_in_own_item": p.is_supporting})
    print(f"pooled corpus: {len(corpus)} unique paragraphs "
          f"(deduped from {sum(len(i.paragraphs) for i in items)})")

    targets = items[: args.n_targets]
    ret = BM25Retriever(corpus)

    jobs = []
    for it in targets:
        gold0 = it.hops[0].answer
        for h in it.hops:
            sub_q = musique.resolve_placeholders(h.question, [gold0])
            docs, idxs, scores = ret.retrieve(sub_q, k=args.kmax)
            for rank, (doc, di, sc) in enumerate(zip(docs, idxs, scores)):
                jobs.append({
                    "qid": it.qid, "hop": h.index, "rank": rank,
                    "sub_question": sub_q, "gold": h.answer,
                    "corpus_idx": di, "bm25_score": sc,
                    "from_own_item": provenance[di]["qid"] == it.qid,
                    "passage": doc,
                })
    print(f"{len(targets)} items x 2 hops x kmax={args.kmax} = {len(jobs)} calls")

    est = estimate(args.model, len(jobs), 252, 9, batch=False)
    preflight(est, args.cap_usd, override=args.i_accept_the_cost)

    from btp.models.anthropic_backbone import AnthropicBackbone
    ledger = Ledger(os.path.join(args.out, "spend.jsonl"))
    llm = AnthropicBackbone(model=args.model, effort=args.effort,
                            max_new_tokens=64, ledger=ledger, tag="s3")

    def do(j):
        txt = llm.generate(ISOLATED_PROMPT.format(passage=j["passage"],
                                                  question=j["sub_question"]))[0]
        return {**{kk: vv for kk, vv in j.items() if kk != "passage"},
                "answer": txt, "abstained": is_abstention(txt),
                "correct": bool(exact_match(txt, j["gold"]))}

    rows = run_concurrent(do, jobs, args.workers, "S3")
    write_jsonl(os.path.join(args.out, "rows.jsonl"), rows)
    ok = [r for r in rows if r and "error" not in r]
    print(f"\nwrote {len(ok)}/{len(rows)} rows to {args.out}/rows.jsonl")

    # r(k) as a prefix count per hop
    by_hop = collections.defaultdict(list)
    for r in ok:
        by_hop[(r["qid"], r["hop"])].append(r)
    for v in by_hop.values():
        v.sort(key=lambda x: x["rank"])

    ks = [1, 3, 5, 10, 20, 30, 40, args.kmax]
    ks = sorted({k for k in ks if k <= args.kmax})
    curve = []
    print(f"\n=== r(k) over {len(by_hop)} hops ===")
    print(f"  {'k':>4} {'mean r':>8} {'median':>7} {'r>=1':>7} {'r>=3':>7} "
          f"{'r>=5':>7} {'cert f>=1':>10}")
    for k in ks:
        rs = [sum(1 for x in v[:k] if x["correct"]) for v in by_hop.values()]
        n = len(rs)
        med = sorted(rs)[n // 2]
        cert = sum(1 for rr in rs
                   if vote(k, rr, 1, 1, "disjoint", "displacement").certified)
        row = {"k": k, "mean_r": sum(rs)/n, "median_r": med,
               "frac_r_ge_1": sum(x >= 1 for x in rs)/n,
               "frac_r_ge_3": sum(x >= 3 for x in rs)/n,
               "frac_r_ge_5": sum(x >= 5 for x in rs)/n,
               "frac_certifiable_f1_displacement": cert/n,
               "n_hops": n}
        curve.append(row)
        print(f"  {k:>4} {row['mean_r']:>8.2f} {med:>7} "
              f"{row['frac_r_ge_1']:>7.2f} {row['frac_r_ge_3']:>7.2f} "
              f"{row['frac_r_ge_5']:>7.2f} {cert/n:>10.2f}")

    os.makedirs("results/s3", exist_ok=True)
    with open("results/s3/r_of_k.json", "w") as fh:
        json.dump({"config": vars(args), "curve": curve}, fh, indent=1)

    own = [r for r in ok if r["from_own_item"]]
    other = [r for r in ok if not r["from_own_item"]]
    print(f"\nprovenance of CORRECT-answering passages:")
    print(f"  from the question's own MuSiQue item : "
          f"{sum(r['correct'] for r in own)} of {len(own)} retrieved")
    print(f"  from OTHER items (pooled corpus)     : "
          f"{sum(r['correct'] for r in other)} of {len(other)} retrieved")
    print("  The second number is the redundancy a larger corpus buys.")

    print("\n=== measured spend ===")
    print(ledger.report())
    print("\nCAVEAT: BM25 only, and an intermediate corpus. Both make this a")
    print("LOWER BOUND on the redundancy dense retrieval over Wikipedia would find.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
