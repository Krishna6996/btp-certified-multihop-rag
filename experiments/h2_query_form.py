"""Does query FORM change what BM25 retrieves, and therefore r_string?

CONFOUND UNDER TEST. H2 used MuSiQue's RAW sub-question form, which for 29-42%
of items is a relation triple ("Green >> performer"). That looks like a bad
search query, so low r_string could be a query-form artifact rather than a
property of retrieval.

WHY TERM-SET REASONING IS NOT ENOUGH. FTS5Index._terms drops a stoplist that
includes every question word, so "Who is the performer of Green?" and
"Green >> performer" reduce to the same two terms for 83.2% of the 600
sub-questions (results/h2/query_form_check.json). The remaining 16.8% differ
only by inflection or one term, and the index tokenizer is porter-stemming, so
"owned" and "owns" collapse at match time. That ARGUMENT predicts no effect. It
is still an argument, so this measures it.

ARMS DIFFER IN: the query string only. Same index, same k, same gold strings,
same r_string counting code, same items. Nothing else.

SCOPE. Only the 101 (item, hop) pairs whose term sets actually differ are
re-run; the other 499 are identical by construction and 10 are spot-checked to
verify that. This is a BM25-only result. A dense retriever encodes the full
surface form, so the confound is live there and moves to the HPC arm.
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from btp.seed import set_seed, SEED                              # noqa: E402
from btp.data import musique                                     # noqa: E402
from btp.data.musique import resolve_placeholders                # noqa: E402
from btp.data.naturalize import naturalize                       # noqa: E402
from btp.decompose.canonical import is_comparison_question       # noqa: E402
from btp.metrics.qa import normalize_answer                      # noqa: E402
from btp.retrieval.dense_index import FTS5Index                  # noqa: E402


def r_string(hits, golds_norm) -> int:
    n = 0
    for h in hits:
        blob = normalize_answer((h.title or "") + " " + (h.text or ""))
        if any(g and g in blob for g in golds_norm):
            n += 1
    return n


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="data/wiki/psgs_fts5.db")
    ap.add_argument("--musique", default="data/musique_ans_v1.0_dev.jsonl")
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--k", type=int, default=20)
    ap.add_argument("--spot-check", type=int, default=10)
    ap.add_argument("--out", default="results/h2/query_form_effect.json")
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()
    set_seed(args.seed)

    items = [it for it in musique.load(args.musique, n_hops=2, limit=None)
             if not is_comparison_question(it.question)
             and it.supporting_paragraph(0) and it.supporting_paragraph(1)][: args.n]

    pairs = []
    for it in items:
        for hop in (0, 1):
            raw = (it.hops[0].question if hop == 0
                   else resolve_placeholders(it.hops[1].question, [it.hops[0].answer]))
            nat_txt = naturalize(it.hops[hop].question).text
            nat = (nat_txt if hop == 0
                   else resolve_placeholders(nat_txt, [it.hops[0].answer]))
            golds = ([it.hops[0].answer] if hop == 0
                     else [it.hops[1].answer] + list(it.aliases))
            pairs.append({"key": f"{it.qid}|{hop}", "hop": hop, "raw": raw, "nat": nat,
                          "golds_norm": [normalize_answer(g) for g in golds],
                          "same_terms": set(FTS5Index._terms(raw)) == set(FTS5Index._terms(nat))})

    differ = [p for p in pairs if not p["same_terms"]]
    identical = [p for p in pairs if p["same_terms"]][: args.spot_check]
    print(f"{len(pairs)} pairs: {len(differ)} differ in terms, "
          f"{len(pairs)-len(differ)} identical ({args.spot_check} spot-checked)\n")

    idx = FTS5Index(args.db)
    rows, t0 = [], time.time()
    todo = differ + identical
    for i, p in enumerate(todo, 1):
        hr = idx.search([p["raw"]], args.k)[0]
        hn = idx.search([p["nat"]], args.k)[0]
        ids_r = [h.pid for h in hr]
        ids_n = [h.pid for h in hn]
        inter = len(set(ids_r) & set(ids_n))
        rows.append({**{k: v for k, v in p.items() if k != "golds_norm"},
                     "r_raw": r_string(hr, p["golds_norm"]),
                     "r_nat": r_string(hn, p["golds_norm"]),
                     "n_raw": len(hr), "n_nat": len(hn),
                     "overlap_at_k": inter / max(len(ids_r), 1),
                     "identical_ranking": ids_r == ids_n})
        if i % 25 == 0 or i == len(todo):
            print(f"  {i}/{len(todo)}  ({time.time()-t0:.0f}s)", flush=True)

    d = [r for r in rows if not r["same_terms"]]
    s = [r for r in rows if r["same_terms"]]

    print(f"\n=== spot-check: pairs whose TERMS are identical (n={len(s)}) ===")
    bad = [r for r in s if not r["identical_ranking"]]
    print(f"  identical ranking: {len(s)-len(bad)}/{len(s)}"
          + ("  <-- reasoning VERIFIED" if not bad else "  <-- reasoning WRONG, investigate"))

    if d:
        n = len(d)
        rr = sum(r["r_raw"] for r in d) / n
        rn = sum(r["r_nat"] for r in d) / n
        ov = sum(r["overlap_at_k"] for r in d) / n
        better = sum(1 for r in d if r["r_nat"] > r["r_raw"])
        worse = sum(1 for r in d if r["r_nat"] < r["r_raw"])
        print(f"\n=== pairs whose TERMS differ (n={n}), k={args.k} ===")
        print(f"  mean r_string, raw form        : {rr:.2f}")
        print(f"  mean r_string, naturalized form: {rn:.2f}")
        print(f"  mean top-k overlap between arms: {ov:.3f}")
        print(f"  naturalized better / worse / tie: {better} / {worse} / {n-better-worse}")
        print(f"  mean delta (nat - raw)         : {rn-rr:+.2f}")
        # paired sign test, exact, two-sided
        from math import comb
        m = better + worse
        if m:
            k_ = min(better, worse)
            p = min(1.0, 2 * sum(comb(m, i) for i in range(k_ + 1)) / 2 ** m)
            print(f"  exact paired sign test          : p = {p:.3f} (n_discordant={m})")

    json.dump({"config": vars(args), "n_pairs": len(pairs), "n_differ": len(differ),
               "rows": rows}, open(args.out, "w"), indent=1)
    print(f"\n-> {args.out}")
    print("\nBM25 ONLY. A dense retriever encodes the full surface form, so this")
    print("confound is live on the dense arm and moves to HPC.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
