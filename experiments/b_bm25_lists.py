"""BM25 top 100 for the larger question populations (B3, B5). No model calls.

Uses the same query construction and ranking as the saved runs. Writes one row per query to
runs/b_sample/bm25_top100.jsonl (passage ids and scores only) and resumes where it stopped.
Questions are taken in the seeded population order, so any prefix is a random sample.

    PYTHONPATH=src nice -n 10 .venv-api/bin/python experiments/b_bm25_lists.py
    PYTHONPATH=src python experiments/b_bm25_lists.py --db DB --shard 3/16      # one of 16 workers, writes OUT.3
    PYTHONPATH=src python experiments/b_bm25_lists.py --db DB --check FILE      # compare a new index with saved lists
"""
import argparse, json, os, sqlite3, sys, time
sys.path.insert(0, "src")
from btp.retrieval.dense_index import FTS5Index

DB = "data/wiki/psgs_fts5.db"
OUT = "runs/b_sample/bm25_top100.jsonl"
ORDER = (("MuSiQue", 1236), ("2WikiMultihopQA", 1000), ("NQ", 1000), ("2WikiMultihopQA", 1500), ("NQ", 3610))
TOL = 1e-6


def search(con, q):
    terms = FTS5Index._terms(q)
    if not terms:
        return []
    match = " OR ".join(f'"{t}"' for t in terms)
    return con.execute("SELECT rowid, rank FROM psgs WHERE psgs MATCH ? ORDER BY rank LIMIT 100", (match,)).fetchall()


def check(con, path):
    """Position by position, the scores must match. Passages may differ only where scores tie."""
    n, worst, order = 0, 0.0, 0
    for l in open(path):
        d = json.loads(l)
        hits = search(con, d["q"])
        s = [-float(x) for _, x in hits]
        if len(s) != len(d["scores"]):
            raise SystemExit(f"list length differs for {d['q']!r}: {len(s)} vs {len(d['scores'])}")
        worst = max([worst] + [abs(a - b) for a, b in zip(s, d["scores"])])
        order += [int(r) for r, _ in hits] != d["rows"]
        n += 1
    print(f"index check on {n} saved lists: largest score difference {worst:.2e}, lists with a different passage order {order}", flush=True)
    if worst > TOL:
        raise SystemExit("the new index does not reproduce the saved BM25 scores")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=DB)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--shard", default="0/1")
    ap.add_argument("--check")
    a = ap.parse_args()
    con = sqlite3.connect(f"file:{a.db}?mode=ro", uri=True)
    con.execute("PRAGMA cache_size=-150000")
    if a.check:
        return check(con, a.check)
    rows = [json.loads(l) for l in open("runs/b_sample/questions.jsonl")]
    by = {}
    for r in rows:
        by.setdefault(r["dataset"], []).append(r)
    todo, seen = [], set()
    if os.path.exists(a.out):
        seen = {json.loads(l)["q"] for l in open(a.out)}
    planned = set()
    for name, n in ORDER:
        for r in by[name][:n]:
            for h in r["hops"]:
                if h["sub_q"] not in seen and h["sub_q"] not in planned:
                    planned.add(h["sub_q"]); todo.append(h["sub_q"])
    w, parts = map(int, a.shard.split("/"))
    todo, path = todo[w::parts], a.out if parts == 1 else f"{a.out}.{w}"
    if parts > 1 and os.path.exists(path):
        done = {json.loads(l)["q"] for l in open(path)}
        todo = [q for q in todo if q not in done]
    print(f"{len(seen):,} queries done, {len(todo):,} to run", flush=True)
    t0 = time.time()
    with open(path, "a") as fh:
        for i, q in enumerate(todo):
            hits = search(con, q)
            fh.write(json.dumps({"q": q, "rows": [int(r) for r, _ in hits], "scores": [-float(s) for _, s in hits]}) + "\n")
            if (i + 1) % 50 == 0:
                fh.flush()
                print(f"  {i + 1:,}/{len(todo):,}  {time.time() - t0:.0f}s", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
