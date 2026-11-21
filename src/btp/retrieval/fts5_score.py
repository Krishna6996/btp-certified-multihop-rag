"""FTS5's bm25() for a passage that is not in the index.

Lets an experiment rank a planted passage exactly against saved rankings without
writing to the index. Implements SQLite's fts5_aux.c: k1 = 1.2, b = 0.75,
IDF = log((N - n + 0.5) / (n + 0.5)) clamped to 1e-6 when it is not positive,
document length and term frequency counted over all columns. Each query term is
one phrase, repeats included, exactly as FTS5Index.search builds its query.
"""
import math
import sqlite3
from collections import Counter
from typing import Dict, List, Sequence

K1, B = 1.2, 0.75


def _varints(b: bytes) -> List[int]:
    out, i = [], 0
    while i < len(b):
        v = 0
        for j in range(9):
            c = b[i]
            i += 1
            if j == 8:
                v = (v << 8) | c
                break
            v = (v << 7) | (c & 0x7F)
            if not c & 0x80:
                break
        out.append(v)
    return out


class FTS5Scorer:
    def __init__(self, db_path: str, table: str = "psgs", columns: int = 2):
        self.con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        self.table = table
        block = self.con.execute(f"SELECT block FROM {table}_data WHERE id = 1").fetchone()[0]
        v = _varints(block)
        self.N, self.total_tokens = v[0], sum(v[1:1 + columns])
        self.avgdl = self.total_tokens / self.N
        self._mem = sqlite3.connect(":memory:")
        names = ", ".join(f"c{i}" for i in range(columns))
        self._mem.execute(f"CREATE VIRTUAL TABLE t USING fts5({names}, tokenize='porter unicode61')")
        self._mem.execute("CREATE VIRTUAL TABLE v USING fts5vocab(t, 'instance')")
        self._columns = columns
        self._df: Dict[str, int] = {}
        self._stem: Dict[str, str] = {}

    def tokens(self, *fields: str) -> List[str]:
        """Stemmed tokens of one row, as the index would store them."""
        vals = list(fields) + [""] * (self._columns - len(fields))
        self._mem.execute("DELETE FROM t")
        self._mem.execute(f"INSERT INTO t VALUES ({', '.join('?' * self._columns)})", vals)
        return [r[0] for r in self._mem.execute("SELECT term FROM v")]

    def stem(self, term: str) -> str:
        if term not in self._stem:
            t = self.tokens(term)
            self._stem[term] = t[0] if t else ""
        return self._stem[term]

    def df(self, term: str) -> int:
        """Rows of the index containing the query term."""
        if term not in self._df:
            q = '"' + term.replace('"', '""') + '"'
            self._df[term] = self.con.execute(f"SELECT count(*) FROM {self.table} WHERE {self.table} MATCH ?", (q,)).fetchone()[0]
        return self._df[term]

    def idf(self, term: str) -> float:
        n = self.df(term)
        x = math.log((self.N - n + 0.5) / (n + 0.5))
        return x if x > 0 else 1e-6

    def score(self, query_terms: Sequence[str], *fields: str) -> float:
        """The positive BM25 score (FTS5's rank is its negative)."""
        toks = self.tokens(*fields)
        tf, D = Counter(toks), len(toks)
        s = 0.0
        for q in query_terms:
            f = tf.get(self.stem(q), 0)
            s += self.idf(q) * (f * (K1 + 1.0)) / (f + K1 * (1 - B + B * D / self.avgdl))
        return s
