"""FTS5Scorer must equal SQLite's own bm25() on rows of a real FTS5 table."""
import random
import sqlite3

import pytest

from btp.retrieval.fts5_score import FTS5Scorer

WORDS = ("running dogs ran quickly over green hills river album singer record company founded "
         "paris london the of and in born married Orleans director film novel station").split()


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    path = str(tmp_path_factory.mktemp("fts") / "t.db")
    con = sqlite3.connect(path)
    con.execute("CREATE VIRTUAL TABLE psgs USING fts5(title, text, tokenize='porter unicode61')")
    rng = random.Random(0)
    rows = [(" ".join(rng.choices(WORDS, k=rng.randint(1, 4))), " ".join(rng.choices(WORDS, k=rng.randint(3, 60))))
            for _ in range(400)]
    con.executemany("INSERT INTO psgs VALUES (?, ?)", rows)
    con.commit()
    con.close()
    return path


@pytest.mark.parametrize("query", [["running"], ["dogs", "river"], ["film", "film", "paris"], ["the", "of", "album"]])
def test_equals_sqlite_bm25(db, query):
    scorer = FTS5Scorer(db)
    con = sqlite3.connect(db)
    match = " OR ".join(f'"{t}"' for t in query)
    rows = con.execute("SELECT title, text, rank FROM psgs WHERE psgs MATCH ? ORDER BY rank", (match,)).fetchall()
    assert rows
    for title, text, rank in rows:
        assert scorer.score(query, title, text) == pytest.approx(-rank, abs=1e-9)


def test_passage_not_in_index_ranks_like_an_inserted_row(db, tmp_path):
    """Score a new passage from outside, then really insert it into a copy and compare."""
    import shutil
    copy = str(tmp_path / "copy.db")
    shutil.copy(db, copy)
    query = ["dogs", "river"]
    title, text = "river dogs", "dogs river record " * 5
    outside = FTS5Scorer(db).score(query, title, text)
    con = sqlite3.connect(copy)
    con.execute("INSERT INTO psgs VALUES (?, ?)", (title, text))
    rid = con.execute("SELECT max(rowid) FROM psgs").fetchone()[0]
    rank = con.execute("SELECT rank FROM psgs WHERE psgs MATCH ? AND rowid = ?", ('"dogs" OR "river"', rid)).fetchone()[0]
    # The insert shifts N, n and avgdl slightly; on 21M rows the shift is negligible, here it is visible but small.
    assert outside == pytest.approx(-rank, rel=0.05)
