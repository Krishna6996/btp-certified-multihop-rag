"""Corpus redundancy R via the FTS5 index, not a linear grep.

WHY THIS EXISTS. `h2_measure_r.py --oracle` computes R by
`gzip -dc psgs_w100.tsv.gz | grep -F -i -f patterns`. Measured on this machine:
BSD grep at 100% CPU for 15 minutes with gzip already blocked on the pipe, i.e.
grep is the bottleneck, and 428 case-insensitive fixed patterns over ~13 GB
uncompressed was not going to finish in useful time. It also gated the judge
pass, which is the actual deliverable, behind itself in the same script.

The corpus is ALREADY INDEXED. An FTS5 phrase query is 0.01 s against 21,015,324
passages, so R is an indexed lookup rather than a scan. Measured speedup is
roughly three orders of magnitude.

DEFINITIONAL DIFFERENCE, and it matters for what R means:

  grep -F -i     raw case-insensitive SUBSTRING match over title+text
  FTS5 phrase    stemmed-token phrase match (tokenizer: porter unicode61)

These are not the same predicate. FTS5 will not match a name spanning a token
boundary oddly, and porter stemming means "Pictures" and "Picture" collide. For
proper nouns, which is what gold answers mostly are here, the token-phrase
definition is the more principled reading of "the corpus mentions this string",
but the numbers are not interchangeable with a substring count and the paper
must say which was used.

R is CORPUS redundancy. It is the pre-registered NEGATIVE control for H0: R must
predict certifiability WORSE than r_judge, or the "retrieved, not corpus" claim
is empty. It is not a certificate input.
"""
import argparse
import json
import os
import sqlite3
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from btp.seed import set_seed, SEED                              # noqa: E402
from btp.data import musique                                     # noqa: E402
from btp.data.musique import resolve_placeholders                # noqa: E402
from btp.decompose.canonical import is_comparison_question       # noqa: E402


def phrase_count(cur, s: str) -> int:
    esc = s.replace('"', '""')
    cur.execute("SELECT count(*) FROM psgs WHERE psgs MATCH ?", (f'"{esc}"',))
    return int(cur.fetchone()[0])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="data/wiki/psgs_fts5.db")
    ap.add_argument("--musique", default="data/musique_ans_v1.0_dev.jsonl")
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--out", default="results/h2/oracle_R_fts5.json")
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()
    set_seed(args.seed)

    items = [it for it in musique.load(args.musique, n_hops=2, limit=None)
             if not is_comparison_question(it.question)
             and it.supporting_paragraph(0) and it.supporting_paragraph(1)][: args.n]
    print(f"{len(items)} items (same filter and order as h2_measure_r.py)")

    con = sqlite3.connect(args.db)
    cur = con.cursor()
    cur.execute("SELECT count(*) FROM psgs")
    n_pass = cur.fetchone()[0]
    print(f"index: {n_pass:,} passages\n")

    cache, rows, t0 = {}, [], time.time()
    for it in items:
        # hop 0 gold is the bridge entity; hop 1 gold carries aliases
        for hop, golds in ((0, [it.hops[0].answer]),
                           (1, [it.hops[1].answer] + list(it.aliases))):
            counts = {}
            for g in golds:
                if len(g) < 3:
                    continue
                if g not in cache:
                    cache[g] = phrase_count(cur, g)
                counts[g] = cache[g]
            # R = the max over aliases: how many passages mention the answer at all.
            # Union would need a real disjunction query; max is a lower bound and is
            # stated as such.
            R = max(counts.values()) if counts else 0
            rows.append({"key": f"{it.qid}|{hop}", "qid": it.qid, "hop": hop,
                         "golds": golds, "per_gold": counts, "R_fts5_max": R})
    con.close()
    el = time.time() - t0
    print(f"{len(rows)} (item,hop) pairs, {len(cache)} distinct strings, {el:.1f}s")
    print(f"  = {el/max(len(cache),1)*1000:.1f} ms per distinct string")

    for hop in (0, 1):
        v = sorted(r["R_fts5_max"] for r in rows if r["hop"] == hop)
        n = len(v)
        lab = "bridge (hop 0)" if hop == 0 else "final (hop 1)"
        print(f"\n  {lab}: n={n}  median={v[n//2]}  mean={sum(v)/n:.0f}  "
              f"min={v[0]}  max={v[-1]}")
        for t in (1, 3, 10, 100):
            print(f"     frac R >= {t:<4}: {sum(1 for x in v if x >= t)/n:.3f}")

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    json.dump({"db": args.db, "n_passages": n_pass, "n_items": len(items),
               "predicate": "FTS5 stemmed-token phrase (porter unicode61), NOT substring",
               "R_definition": "max over gold aliases of passages matching the phrase; "
                               "a lower bound on the alias union",
               "seconds": el, "rows": rows},
              open(args.out, "w"), indent=1)
    print(f"\n-> {args.out}")
    print("\nR is the pre-registered NEGATIVE control for H0: it must predict")
    print("certifiability WORSE than r_judge. It is not a certificate input.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
