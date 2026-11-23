"""B1d: the attack at k = 5, the depth most published attack papers use, for BM25, Contriever and Contriever + MiniLM.

Uses the saved reads only: the top 5 is contained in the top 10 that was already read.

    PYTHONPATH=src .venv-api/bin/python experiments/b1d_depth5.py
"""
import json, sqlite3, sys

sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import a1_crowd_out as A, b1_attack as X, b2_open_reader as B2, common_labels as cl, t4_one_document as T

X.KS, B2.BM25_KS = (5,), (5,)
DS, H, _, _ = A.load()
hops, deep = X.load_hops(), A.deep()
answers, chunks = X.base_answers(H), X.chunk_answers()
con = sqlite3.connect(f"file:{T.DB}?mode=ro", uri=True)
titles = {}


def title(r):
    if r not in titles:
        titles[r] = con.execute("SELECT title FROM psgs WHERE rowid = ?", (r,)).fetchone()[0]
    return titles[r]


res = B2.evaluate_bm25(A, X, cl, T, DS, H, hops, deep, answers, chunks)
res.update(X.evaluate(DS, hops, answers, chunks, title))
json.dump(res, open("results/h2/b1d_k5.json", "w"), indent=1)
