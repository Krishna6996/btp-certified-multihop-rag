"""BM25 top 100 for the larger question populations (B3, B5). No model calls.

Uses the same query construction and ranking as the saved runs. Writes one row per query to
runs/b_sample/bm25_top100.jsonl (passage ids and scores only) and resumes where it stopped.
Questions are taken in the seeded population order, so any prefix is a random sample.

    PYTHONPATH=src nice -n 10 .venv-api/bin/python experiments/b_bm25_lists.py
"""
import json, os, sqlite3, sys, time
sys.path.insert(0, "src")
from btp.retrieval.dense_index import FTS5Index

DB = "data/wiki/psgs_fts5.db"
OUT = "runs/b_sample/bm25_top100.jsonl"
ORDER = (("MuSiQue", 1236), ("2WikiMultihopQA", 1000), ("NQ", 1000), ("2WikiMultihopQA", 1500))


def main():
    rows = [json.loads(l) for l in open("runs/b_sample/questions.jsonl")]
    by = {}
    for r in rows:
        by.setdefault(r["dataset"], []).append(r)
    todo, seen = [], set()
    if os.path.exists(OUT):
        seen = {json.loads(l)["q"] for l in open(OUT)}
    planned = set()
    for name, n in ORDER:
        for r in by[name][:n]:
            for h in r["hops"]:
                if h["sub_q"] not in seen and h["sub_q"] not in planned:
                    planned.add(h["sub_q"]); todo.append(h["sub_q"])
    print(f"{len(seen):,} queries done, {len(todo):,} to run", flush=True)
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    con.execute("PRAGMA cache_size=-150000")
    t0 = time.time()
    with open(OUT, "a") as fh:
        for i, q in enumerate(todo):
            terms = FTS5Index._terms(q)
            hits = []
            if terms:
                match = " OR ".join(f'"{t}"' for t in terms)
                hits = con.execute("SELECT rowid, rank FROM psgs WHERE psgs MATCH ? ORDER BY rank LIMIT 100", (match,)).fetchall()
            fh.write(json.dumps({"q": q, "rows": [int(r) for r, _ in hits], "scores": [-float(s) for _, s in hits]}) + "\n")
            if (i + 1) % 50 == 0:
                fh.flush()
                print(f"  {i + 1:,}/{len(todo):,}  {time.time() - t0:.0f}s", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
