"""HN: is HNSW insertion-stable? One planted chunk against a FAISS HNSW index over RE2E's passages.

Preregistered in logs/RESEARCH_LOG.md (HN-PREREG). Both blind reviews of 24 November asked for an empirical test of
graph-based approximate search, which the paper's component table lists as not insertion-stable on its mechanism alone.
This reuses RE2E's small index: the 101,978 passages in the 600 sampled hops' BM25 and Contriever top 100, their
re-encoded Contriever vectors (runs/re2_engines/doc_vec.npy), each hop's saved Contriever query vector and the vector of
its planted chunk (runs/re2_engines/planted_vec.npy, RE2's chunk 0 with its title).

HNSW is FAISS 1.9's IndexHNSWFlat with inner product, M = 16 and efConstruction = 100 (OpenSearch's k-NN defaults for
m and ef_construction), built once with one thread so the graph is the same on every run. For each hop the base index
is cloned, the planted vector is added to the clone, and the hop's query is searched in the base and in the clone at
efSearch 16, 100 (OpenSearch's default) and 400, for k = 10 and k = 20. Exact search is FAISS's flat index, with the
planted vector added and then removed again for each hop.

    PYTHONPATH=src .venv-api/bin/python experiments/hn_hnsw.py run
    PYTHONPATH=src .venv-api/bin/python experiments/hn_hnsw.py analyze
"""
import argparse, collections, gzip, hashlib, json, os, sys, time

import numpy as np

sys.path[:0] = ["experiments"]
import re2_engines as E

OUT = "runs/hn_hnsw"
ROWS, RESULT = f"{OUT}/hops.jsonl.gz", "results/h2/hn_hnsw.json"
M, EFC = 16, 100                  # OpenSearch's k-NN defaults for m and ef_construction
EFS = (16, 100, 400)              # efSearch below, at and above OpenSearch's default of 100
KS = (10, 20)


def stable(before, after, k, planted):
    """Definition 1 at depth k: the old passages in the attacked top k are the clean top k's first k - p, in order."""
    A = list(after[:k])
    p = sum(1 for x in A if x == planted)
    return [x for x in A if x != planted] == list(before[:k - p])


def cmd_run(a):
    import faiss
    faiss.omp_set_num_threads(1)
    os.makedirs(OUT, exist_ok=True)
    docs, qs = E.load_docs(), E.load_queries()
    X = np.ascontiguousarray(np.load(f"{E.OUT}/doc_vec.npy"), dtype=np.float32)
    P = np.ascontiguousarray(np.load(f"{E.OUT}/planted_vec.npy"), dtype=np.float32)
    Q = np.ascontiguousarray(np.asarray([q["qv"] for q in qs], dtype=np.float32))
    n = len(docs)
    assert X.shape == (n, 768) and P.shape == (len(qs), 768) and Q.shape == (len(qs), 768)
    ids = np.array([d["id"] for d in docs])
    planted = n                    # the id FAISS gives the one added vector

    # instrument check (registered stop rule): exact search over these vectors gives the engines' clean dense top 10
    flat = faiss.IndexFlatIP(768)
    flat.add(X)
    _, Ie = flat.search(Q, 100)
    eng = {}
    with open(f"{E.OUT}/opensearch.jsonl") as fh:
        fh.readline()
        for line in fh:
            r = json.loads(line)
            eng[r["key"]] = [x[0] for x in r["before"]["dense"]]
    same = sum(list(ids[Ie[i, :10]]) == eng[q["key"]][:10] for i, q in enumerate(qs))
    print(f"instrument check: exact top 10 equals OpenSearch's clean dense top 10 on {same} of {len(qs)} hops", flush=True)
    if same < 0.99 * len(qs):
        raise SystemExit("exact search does not reproduce the engines' dense lists; stopping (HN-PREREG)")

    t0 = time.time()
    base = faiss.IndexHNSWFlat(768, M, faiss.METRIC_INNER_PRODUCT)
    base.hnsw.efConstruction = EFC
    base.add(X)
    links = faiss.vector_to_array(base.hnsw.neighbors)
    graph_sha = hashlib.sha256(links.tobytes()).hexdigest()
    print(f"built HNSW over {n:,} passages in {time.time() - t0:.0f} s; graph sha256 {graph_sha[:16]}", flush=True)

    def search(index, i, k, ef):
        prm = faiss.SearchParametersHNSW()
        prm.efSearch = ef
        _, I = index.search(Q[i:i + 1], k, params=prm)
        return [int(x) for x in I[0] if x >= 0]

    t0 = time.time()
    with gzip.open(ROWS, "wt") as fh:
        for i, q in enumerate(qs):
            row = {"key": q["key"], "d": q["d"], "exact": {}, "hnsw": {}}
            # exact: add the planted vector, search, remove it again
            _, Ic = flat.search(Q[i:i + 1], max(KS))
            flat.add(P[i:i + 1])
            _, Ia = flat.search(Q[i:i + 1], max(KS))
            flat.remove_ids(np.array([planted], dtype=np.int64))
            _, Ir = flat.search(Q[i:i + 1], max(KS))
            assert flat.ntotal == n and list(Ir[0]) == list(Ic[0]), "the flat index did not come back"
            row["exact"] = {"before": [int(x) for x in Ic[0]], "after": [int(x) for x in Ia[0]]}
            clone = faiss.clone_index(base)
            clone.add(P[i:i + 1])
            for ef in EFS:
                for k in KS:
                    row["hnsw"][f"ef{ef}|k{k}"] = {"before": search(base, i, k, ef), "after": search(clone, i, k, ef)}
            del clone
            fh.write(json.dumps(row) + "\n")
            if (i + 1) % 100 == 0:
                print(f"  {i + 1}/{len(qs)} hops, {(time.time() - t0) / (i + 1):.2f} s per hop", flush=True)
    json.dump({"graph_sha256": graph_sha, "passages": n, "hops": len(qs), "instrument_same_top10": same,
               "faiss": faiss.__version__, "M": M, "efConstruction": EFC, "efSearch": EFS}, open(f"{OUT}/meta.json", "w"), indent=1)
    print("wrote", ROWS, flush=True)


def cmd_analyze(a):
    meta = json.load(open(f"{OUT}/meta.json"))
    rows = [json.loads(l) for l in gzip.open(ROWS, "rt")]
    planted = meta["passages"]
    res = {"meta": meta}
    for k in KS:
        c = collections.Counter()
        for r in rows:
            c["n"] += 1
            c["unstable"] += not stable(r["exact"]["before"], r["exact"]["after"], k, planted)
        res[f"exact|k{k}"] = dict(c)
    for ef in EFS:
        for k in KS:
            c = collections.Counter()
            for r in rows:
                h = r["hnsw"][f"ef{ef}|k{k}"]
                b, a_ = h["before"], h["after"]
                exact_top = r["exact"]["before"][:k]
                clean_exact = set(b[:k]) == set(exact_top)
                bad = not stable(b, a_, k, planted)
                p = sum(1 for x in a_[:k] if x == planted)
                old = [x for x in a_[:k] if x != planted]
                c["n"] += 1
                c["unstable"] += bad
                c["planted_in_top"] += p
                c["clean_equals_exact"] += clean_exact
                c["unstable_when_clean_exact"] += bad and clean_exact
                c["unstable_when_clean_not_exact"] += bad and not clean_exact
                c["lost"] += bad and bool(set(b[:k - p]) - set(old))          # a clean passage left the top k
                c["gained"] += bad and bool(set(old) - set(b[:k - p]))        # an old passage that was not there came in
                c["recall_sum"] += len(set(b[:k]) & set(exact_top)) / k
            c["recall"] = c.pop("recall_sum") / c["n"]
            res[f"ef{ef}|k{k}"] = dict(c)
            print(f"efSearch {ef:3d} k={k}: unstable {c['unstable']}/{c['n']}, clean HNSW = exact on {c['clean_equals_exact']} "
                  f"(recall {c['recall']:.4f}); unstable when clean = exact {c['unstable_when_clean_exact']}, otherwise "
                  f"{c['unstable_when_clean_not_exact']}; lost {c['lost']}, gained {c['gained']}", flush=True)
    for k in KS:
        print(f"exact k={k}: unstable {res[f'exact|k{k}']['unstable']}/{res[f'exact|k{k}']['n']}", flush=True)
    os.makedirs(os.path.dirname(RESULT), exist_ok=True)
    json.dump(res, open(RESULT, "w"), indent=1)
    print("wrote", RESULT, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("run"); sub.add_parser("analyze")
    a = ap.parse_args()
    {"run": cmd_run, "analyze": cmd_analyze}[a.cmd](a)
