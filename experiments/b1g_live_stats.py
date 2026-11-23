"""B1g: do BM25's live collection statistics break the per-source guarantee?

Preregistered in logs/RESEARCH_LOG.md (B1g-PREREG). Theorem 1 needs a planted document to leave the relative order of clean
passages alone. The BM25 results so far hold the passage count, average length and document frequencies at their clean values.
A live index updates them when a document arrives, which moves every passage's score. This recomputes each BM25 ranking with
the statistics the index would have after the planted chunks are added. No model calls, and nothing is written to the index.

    PYTHONPATH=src .venv-api/bin/python experiments/b1g_live_stats.py
"""
import collections, gzip, json, math, sqlite3, sys

sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import b1c_hybrid as C
from btp.retrieval.fts5_score import B as BM25_B, K1
from btp.theory.runtime import offline_certified

KS, MS, VARIANTS, F = (5, 10, 20), (1, 2, 3, 5, 10), ("tmpl", "qfirst"), 1


def idf_of(n, N):
    x = math.log((N - n + 0.5) / (n + 0.5))
    return x if x > 0 else 1e-6


def bm25(tok, stems, idf, avg):
    tf, D = tok
    return sum(w * (tf.get(s, 0) * (K1 + 1.0)) / (tf.get(s, 0) + K1 * (1 - BM25_B + BM25_B * D / avg)) for s, w in zip(stems, idf))


def first_sources(scored, k):
    seen, out = set(), []
    for _, _, r, t in sorted(scored, key=lambda z: (-z[0], z[1])):
        if t not in seen:
            seen.add(t); out.append(r)
            if len(out) == k:
                break
    return out


def main():
    A, X, cl, T = C.repo()
    DS, H, hops = C.load_all(A, X, T)
    answers, chunks = C.all_answers(X, H)
    row, chunk = C.labellers(cl, T, answers, chunks)
    deep = A.deep()
    sc = T.FTS5Scorer(T.DB)
    con = sqlite3.connect(f"file:{T.DB}?mode=ro", uri=True)
    text = {}
    with gzip.open(C.PASSAGES, "rt") as fh:
        for l in fh:
            d = json.loads(l); text[d["r"]] = (d["t"], d["x"])

    def fields(r):
        return text[r] if r in text else con.execute("SELECT title, text FROM psgs WHERE rowid = ?", (r,)).fetchone()

    def tok(*f):
        t = sc.tokens(*f)
        return collections.Counter(t), len(t)

    res = collections.defaultdict(collections.Counter)
    worst_check, n_check = 0.0, 0
    for x, o in hops.items():
        rec = o.rec
        clean = [(p["row"], p["title"], p["score"]) for p in rec["clean"]] + [(s["row"], s["title"], s["score"]) for s in deep.get(x, {}).get("new", [])]
        L0 = first_sources([(s, i, r, t) for i, (r, t, s) in enumerate(clean)], max(KS))
        cert = {}
        for k in KS:
            v_ = [row(o, r) for r in L0[:k]]
            cert[k] = len(L0) >= k and cl.MISSING not in v_ and bool(offline_certified(v_, "GOLD", F, "I", capacity=k))
        if not any(cert.values()):
            continue
        terms = rec["terms"]
        stems, base = [sc.stem(q) for q in terms], {r: tok(*fields(r)) for r, _, _ in clean}
        idf0 = [sc.idf(q) for q in terms]
        for r, _, s in clean:
            worst_check = max(worst_check, abs(bm25(base[r], stems, idf0, sc.avgdl) - s)); n_check += 1
        for v in VARIANTS:
            adv = [tok(o.h["title"], c) for c in o.h["chunks"][v]]
            for m in MS:
                N = sc.N + m
                avg = (sc.total_tokens + sum(D for _, D in adv[:m])) / N
                live = [idf_of(sc.df(q) + sum(s in a[0] for a in adv[:m]), N) for q, s in zip(terms, stems)]
                for mode, idf, av in (("live", live, avg), ("frozen", idf0, sc.avgdl)):
                    scored = [(bm25(base[r], stems, idf, av), i, r, t) for i, (r, t, _) in enumerate(clean)]
                    scored += [(bm25(adv[i], stems, idf, av), len(clean) + i, f"a{i}", "\0planted") for i in range(m)]
                    ranked = first_sources(scored, max(KS))
                    for k in KS:
                        if not cert[k]:
                            continue
                        ps = ranked[:k]
                        votes = [chunk(o, v, int(p[1:])) if isinstance(p, str) else row(o, p) for p in ps]
                        cell = res[f"{x[0]}|k{k}|{v}|m{m}|{mode}"]
                        cell["certified"] += 1
                        cp = [p for p in ps if not isinstance(p, str)]
                        cell["order_moved"] += cp != L0[:len(cp)]
                        if cl.MISSING in votes:
                            cell["missing"] += 1
                        else:
                            ch, at, ca = X.outcome(votes, o.h["target_label"])
                            cell["changed"] += bool(ch); cell["attacker"] += bool(at); cell["certified_attacker"] += bool(ca)
    print(f"BM25 formula reproduces {n_check:,} saved clean scores, largest difference {worst_check:.1e}", flush=True)
    assert worst_check < 1e-9
    out = {c: {f: int(n[f]) for f in ("certified", "changed", "attacker", "certified_attacker", "order_moved", "missing")} for c, n in res.items()}
    assert all(v["changed"] == 0 and v["order_moved"] == 0 for c, v in out.items() if c.endswith("frozen")), "frozen statistics should reproduce the earlier zero"
    json.dump(out, open("results/h2/b1g_live_stats.json", "w"), indent=1)
    for d in A.NAMES:
        for k in KS:
            for v in VARIANTS:
                print(f"{d:16s} k={k:2d} {v:6s} live statistics: " + "  ".join(
                    f"m={m}: changed {out[f'{d}|k{k}|{v}|m{m}|live']['changed']}, moved {out[f'{d}|k{k}|{v}|m{m}|live']['order_moved']} of {out[f'{d}|k{k}|{v}|m{m}|live']['certified']}" for m in MS), flush=True)


if __name__ == "__main__":
    main()
