"""Build a SQLite FTS5 (BM25) index over psgs_w100 by streaming the .gz.

Why this exists. The dense BGE index needs a GPU and the cluster. BM25 is one
of the three pre-registered retrievers, and it can be built on a laptop with no
GPU, no torch, and no 13 GB unpacked TSV: the gzip is streamed straight into
SQLite. That unblocks a Wikipedia-scale H2 (the BM25 arm) before cluster access
exists. BM25 is the WEAKER retriever, so any r it finds is a lower bound on the
dense arm (retrieval/bm25_only.py states the direction).

Layout: rowid = passage id from the TSV; columns title, text; tokenizer
porter+unicode61. ~20 GB for 21M passages. Resumable at the granularity of the
whole build only (SQLite has no cheap partial resume), so it runs under nohup.

    python scripts/build_fts5_wiki.py --gz data/wiki/psgs_w100.tsv.gz \
        --db data/wiki/psgs_fts5.db
"""
import argparse
import csv
import gzip
import io
import json
import os
import sqlite3
import sys
import time


def rows(gz_path, limit=None):
    with gzip.open(gz_path, "rt", encoding="utf-8", errors="replace", newline="") as fh:
        rd = csv.reader(fh, delimiter="\t", quotechar='"')
        first = next(rd)
        if not (first and first[0].lower() == "id"):
            yield first
        for i, r in enumerate(rd):
            if limit is not None and i >= limit:
                return
            yield r


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gz", required=True)
    ap.add_argument("--db", required=True)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--batch", type=int, default=20000)
    args = ap.parse_args()

    if os.path.exists(args.db):
        print(f"{args.db} exists; delete it to rebuild")
        return 2
    con = sqlite3.connect(args.db)
    con.executescript("""
        PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF; PRAGMA temp_store=FILE;
        PRAGMA cache_size=-800000;
        CREATE VIRTUAL TABLE psgs USING fts5(title, text, tokenize='porter unicode61');
    """)
    t0 = time.time()
    n = 0
    buf = []
    bad = 0
    for r in rows(args.gz, args.limit):
        if len(r) < 3:
            bad += 1
            continue
        try:
            pid = int(r[0])
        except ValueError:
            bad += 1
            continue
        buf.append((pid, r[2], r[1]))
        if len(buf) >= args.batch:
            con.executemany("INSERT INTO psgs(rowid, title, text) VALUES (?,?,?)", buf)
            n += len(buf)
            buf.clear()
            if n % (args.batch * 25) == 0:
                el = time.time() - t0
                print(f"  {n:>11,} rows  {n/el:,.0f} rows/s  elapsed {el/60:.1f} min", flush=True)
    if buf:
        con.executemany("INSERT INTO psgs(rowid, title, text) VALUES (?,?,?)", buf)
        n += len(buf)
    con.commit()
    print(f"inserted {n:,} rows ({bad} malformed skipped) in {(time.time()-t0)/60:.1f} min; optimizing...", flush=True)
    con.execute("INSERT INTO psgs(psgs) VALUES('optimize')")
    con.commit()
    con.close()
    manifest = {"tsv": os.path.abspath(args.gz), "db": os.path.abspath(args.db), "n_passages": n,
                "encoder": "bm25-fts5", "index_kind": "fts5", "limit": args.limit,
                "recall_check": {"recall_at_k": 1.0, "k": None, "note": "exact BM25, no approximation"},
                "build_minutes": round((time.time() - t0) / 60, 1),
                "built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    json.dump(manifest, open(args.db + ".manifest.json", "w"), indent=1)
    print(f"done: {n:,} passages, {os.path.getsize(args.db)/1e9:.1f} GB, {manifest['build_minutes']} min")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
