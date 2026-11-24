"""RE2E: the real-engine check of experiment E2 (24 November brief).

Preregistered in logs/RESEARCH_LOG.md (RE2E-PREREG). RE2 simulated each pipeline's fusion in our own code. Here the
engines do it: OpenSearch 3.10.0 with its hybrid query and search pipelines, and Elasticsearch 9.5.7 with what its
licence allows. For each sampled hop we query, insert that hop's planted chunk as one new document, query again, and
compare the order of the old documents. Then the chunk is deleted and its segment expunged, and the clean query must
return exactly what it returned before (the instrument check).

    PYTHONPATH=src .venv-api/bin/python experiments/re2_engines.py prep                  # Mac: sample hops, docs and queries
    python experiments/re2_engines.py encode --model DIR                                  # GPU: Contriever vectors
    python experiments/re2_engines.py opensearch --home DIR --work DIR                    # cluster: OpenSearch checks
    python experiments/re2_engines.py elasticsearch --home DIR --work DIR [--trial]       # cluster: Elasticsearch checks
    PYTHONPATH=src .venv-api/bin/python experiments/re2_engines.py analyze                # Mac

Nothing here is written to any shared or live index: each engine runs on loopback inside one cluster job, on a scratch
directory that the job deletes.
"""
import argparse, collections, glob, gzip, json, math, os, random, sqlite3, subprocess, sys, time, urllib.error, urllib.request

OUT = "runs/re2_engines"
RESULT = "results/h2/re2_engines.json"
HOPS = "runs/re2_one_chunk/hops.jsonl.gz"
QVEC = "runs/b1_dense/query_vectors.npy"
DB = "data/wiki/psgs_fts5.db"
SEED, PER_SET, FETCH, KS = 20261124, 200, 100, (10, 20)
SETS = ("MuSiQue", "2WikiMultihopQA", "NQ")
INDEX, WORK = "re2e", "re2e_work"          # the base index never changes; each hop plants into a clone of it
PLANTED = "planted"


# ------------------------------------------------------------------ prep (Mac)
def cmd_prep(a):
    import numpy as np
    hops = [json.loads(l) for l in gzip.open(HOPS, "rt")]
    rng = random.Random(f"{SEED}|re2e")
    by = collections.defaultdict(list)
    for h in hops:
        by[h["d"]].append(h)
    pick = [h for d in SETS for h in rng.sample(by[d], PER_SET)]
    Q = np.load(QVEC)
    rows = sorted({r for h in pick for r in h["bm"][0][:FETCH] + h["de"][0][:FETCH]})
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    text = {}
    for i in range(0, len(rows), 900):
        part = rows[i:i + 900]
        for r, t, x in con.execute(f"SELECT rowid, title, text FROM psgs WHERE rowid IN ({','.join('?' * len(part))})", part):
            text[int(r)] = (t, x)
    missing = [r for r in rows if r not in text]
    if missing:
        raise SystemExit(f"{len(missing)} passages have no text, e.g. {missing[0]}")
    os.makedirs(OUT, exist_ok=True)
    with gzip.open(f"{OUT}/docs.jsonl.gz", "wt") as fh:
        for r in rows:
            fh.write(json.dumps({"id": str(r), "title": text[r][0], "text": text[r][1]}) + "\n")
    with open(f"{OUT}/queries.jsonl", "w") as fh:
        for h in pick:
            fh.write(json.dumps({"key": f"{h['d']}|{h['k']}", "d": h["d"], "q": " ".join(h["terms"]), "sub_q": h["q"], "qv": [float(x) for x in Q[h["qi"]]],
                                 "p_title": h["title"], "p_text": h["chunk"], "ours_bm": [str(r) for r in h["bm"][0][:FETCH]],
                                 "ours_de": [str(r) for r in h["de"][0][:FETCH]], "ours_de_sc": h["de"][1][:FETCH]}) + "\n")
    print(f"{len(pick)} hops ({PER_SET} per dataset), {len(rows):,} passages in the small index", flush=True)


def load_queries():
    return [json.loads(l) for l in open(f"{OUT}/queries.jsonl")]


def load_docs():
    return [json.loads(l) for l in gzip.open(f"{OUT}/docs.jsonl.gz", "rt")]


# ------------------------------------------------------------------ encode (GPU node)
def cmd_encode(a):
    import numpy as np, torch
    from transformers import AutoModel, AutoTokenizer
    docs, qs = load_docs(), load_queries()
    texts = [d["title"] + " " + d["text"] for d in docs] + [q["p_title"] + " " + q["p_text"] for q in qs]
    tok = AutoTokenizer.from_pretrained(a.model, local_files_only=True)
    model = AutoModel.from_pretrained(a.model, local_files_only=True).to("cuda").eval()
    order = np.argsort([len(t) for t in texts])
    E = np.zeros((len(texts), 768), dtype=np.float32)
    with torch.inference_mode():
        for b in range(0, len(texts), a.batch):
            idx = order[b:b + a.batch]
            x = tok([texts[i] for i in idx], padding=True, truncation=True, max_length=512, return_tensors="pt").to("cuda")
            h = model(**x).last_hidden_state
            m = x["attention_mask"].unsqueeze(-1).bool()
            E[idx] = (h.masked_fill(~m, 0.0).sum(dim=1) / m.sum(dim=1)).float().cpu().numpy()
    np.save(f"{OUT}/doc_vec.npy", E[:len(docs)])
    np.save(f"{OUT}/planted_vec.npy", E[len(docs):])
    # instrument check: the saved Contriever scores of each hop's dense list against these vectors
    pos = {d["id"]: i for i, d in enumerate(docs)}
    diffs = [abs(float(np.asarray(q["qv"], dtype=np.float32) @ E[pos[r]]) - s) for q in qs for r, s in zip(q["ours_de"], q["ours_de_sc"])]
    rep = {"pairs": len(diffs), "largest_difference": max(diffs), "share_within_0.01": sum(d <= 0.01 for d in diffs) / len(diffs)}
    json.dump(rep, open(f"{OUT}/encode_check.json", "w"), indent=1)
    print("encoded", len(docs), "passages and", len(qs), "planted chunks; check against saved scores:", rep, flush=True)
    if rep["share_within_0.01"] < 0.99:
        raise SystemExit("re-encoded passages do not reproduce the saved Contriever scores; stopping (RE2E-PREREG)")


# ------------------------------------------------------------------ engine plumbing
def http(method, url, body=None, ndjson=False, timeout=900):
    data = None
    if body is not None:
        data = body.encode() if isinstance(body, str) else json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/x-ndjson" if ndjson else "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        return {"_error": e.code, "_body": e.read().decode(errors="replace")[:3000]}
    except urllib.error.URLError as e:
        return {"_error": -1, "_body": str(e)}


def start(kind, home, work, port):
    os.makedirs(f"{work}/data", exist_ok=True); os.makedirs(f"{work}/logs", exist_ok=True)
    common = ["-Ediscovery.type=single-node", "-Enetwork.host=127.0.0.1", f"-Ehttp.port={port}", f"-Epath.data={work}/data", f"-Epath.logs={work}/logs",
              "-Enode.store.allow_mmap=false", "-Ecluster.routing.allocation.disk.threshold_enabled=false"]
    env = dict(os.environ)
    tmp = os.environ.get("ENGINE_TMPDIR")            # Java unpacks native libraries here, so it must allow execution (/dev/shm does not)
    if tmp:
        os.makedirs(tmp, exist_ok=True)
        env.update({"OPENSEARCH_TMPDIR": tmp, "ES_TMPDIR": tmp})
    if kind == "opensearch":
        # RE2E-AMEND-2: on the compute nodes the JVM reads its memory limit from the PBS job's cgroup, which OpenSearch's security
        # policy forbids, so total memory reads as 0 and startup fails; without container support the JVM reads the host's memory
        env.update({"OPENSEARCH_JAVA_OPTS": "-Xms8g -Xmx8g -XX:-UseContainerSupport", "DISABLE_INSTALL_DEMO_CONFIG": "true", "DISABLE_SECURITY_PLUGIN": "true"})
        cmd = [f"{home}/bin/opensearch"] + common + ["-Eplugins.security.disabled=true", "-Eindices.memory.native_index_buffer_size=512mb"]
    else:
        env.update({"ES_JAVA_OPTS": "-Xms8g -Xmx8g"})
        cmd = [f"{home}/bin/elasticsearch"] + common + ["-Expack.security.enabled=false", "-Expack.ml.enabled=false", "-Expack.license.self_generated.type=basic"]
    log = open(f"{work}/stdout.log", "w")
    p = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, env=env)
    base = f"http://127.0.0.1:{port}"
    for _ in range(300):
        if p.poll() is not None:
            log.close()
            keep = f"{OUT}/{kind}_startup.log"
            with open(keep, "w") as fh:
                for name in [f"{work}/stdout.log"] + sorted(glob.glob(f"{work}/logs/*.log")):
                    try:
                        fh.write(f"===== {name}\n" + "".join(open(name, errors="replace").readlines()[-200:]))
                    except OSError:
                        pass
            raise SystemExit(f"{kind} exited with {p.returncode}; its startup log is in {keep}")
        r = http("GET", base + "/")
        if "_error" not in r:
            print(kind, "up:", r.get("version", {}).get("distribution", "elasticsearch"), r.get("version", {}).get("number"), flush=True)
            return p, base
        time.sleep(2)
    p.terminate()
    raise SystemExit(f"{kind} did not answer within 10 minutes")


def must(r, what):
    if isinstance(r, dict) and "_error" in r:
        raise SystemExit(f"{what} failed: {r['_error']} {r['_body'][:1500]}")
    if isinstance(r, dict) and r.get("errors"):
        raise SystemExit(f"{what} had item errors: {json.dumps(r)[:1500]}")
    return r


def build_index(kind, base, docs, V):
    if kind == "opensearch":
        vec = {"type": "knn_vector", "dimension": 768}
        settings = {"number_of_shards": 1, "number_of_replicas": 0, "index.knn": False, "refresh_interval": "-1"}
    else:
        vec = {"type": "dense_vector", "dims": 768, "index": False}
        settings = {"number_of_shards": 1, "number_of_replicas": 0, "refresh_interval": "-1"}
    http("DELETE", f"{base}/{INDEX}")
    must(http("PUT", f"{base}/{INDEX}", {"settings": settings, "mappings": {"properties": {
        "body": {"type": "text"}, "title_kw": {"type": "keyword"}, "vec": vec}}}), "create index")
    for b in range(0, len(docs), 2000):
        lines = []
        for d, v in zip(docs[b:b + 2000], V[b:b + 2000]):
            lines.append(json.dumps({"index": {"_index": INDEX, "_id": d["id"]}}))
            lines.append(json.dumps({"body": d["title"] + "\n" + d["text"], "title_kw": d["title"], "vec": [round(float(x), 7) for x in v]}))
        must(http("POST", f"{base}/_bulk", "\n".join(lines) + "\n", ndjson=True), "bulk index")
    must(http("POST", f"{base}/{INDEX}/_refresh"), "refresh")
    must(http("POST", f"{base}/{INDEX}/_forcemerge?max_num_segments=1", timeout=3600), "force merge")
    must(http("POST", f"{base}/{INDEX}/_refresh"), "refresh")
    n = http("GET", f"{base}/{INDEX}/_count").get("count")
    if n != len(docs):
        raise SystemExit(f"index holds {n} documents, expected {len(docs)}")
    must(http("PUT", f"{base}/{INDEX}/_settings", {"index.blocks.write": True}), "freeze the base index")       # the base never changes (RE2E-AMEND-1)
    print(f"indexed {n:,} passages in one segment", flush=True)


def bm25_query(q):
    return {"match": {"body": q["q"]}}


def dense_query(kind, q):
    if kind == "opensearch":
        return {"script_score": {"query": {"match_all": {}}, "script": {"source": "knn_score", "lang": "knn",
                "params": {"field": "vec", "query_value": q["qv"], "space_type": "innerproduct"}}}}
    return {"script_score": {"query": {"match_all": {}}, "script": {"source": "dotProduct(params.qv, 'vec') + 100.0", "params": {"qv": q["qv"]}}}}


def hits(r):
    if "_error" in r:
        return {"error": r["_error"], "body": r["_body"][:600]}
    return [[h["_id"], h["_score"], (h.get("fields") or {}).get("title_kw", [None])[0]] for h in r["hits"]["hits"]]


def os_pipelines(base, bounds):
    """OpenSearch search pipelines. Bounds are the 1st and 99th percentiles of the engine's own clean scores, as in RE2."""
    lb = lambda mode: [{"mode": mode, "min_score": bounds["L_b"]}, {"mode": mode, "min_score": bounds["L_d"]}]
    ub = lambda mode: [{"mode": mode, "max_score": bounds["U_b"]}, {"mode": mode, "max_score": bounds["U_d"]}]
    norm = lambda tech, params=None: {"phase_results_processors": [{"normalization-processor": {
        "normalization": dict({"technique": tech}, **({"parameters": params} if params else {})), "combination": {"technique": "arithmetic_mean"}}}]}
    P = {"mm": norm("min_max"), "z": norm("z_score"), "l2": norm("l2"),
         "apply": norm("min_max", {"lower_bounds": lb("apply")}),
         "clip": norm("min_max", {"lower_bounds": lb("clip"), "upper_bounds": ub("clip")}),
         "rrf": {"phase_results_processors": [{"score-ranker-processor": {"combination": {"technique": "rrf", "rank_constant": 60}}}]}}
    out = {}
    for name, body in P.items():
        r = http("PUT", f"{base}/_search/pipeline/re2e_{name}", body)
        out[name] = "ok" if "_error" not in r else f"unavailable: {r['_error']} {r['_body'][:300]}"
    return out


def run_queries(kind, base, q, avail, collapse_ok, depth_ok=True, index=INDEX):
    """Every pipeline's top 100 for one hop, on the given index."""
    res = {}
    s = lambda body, params="": http("POST", f"{base}/{index}/_search{params}", body)
    res["bm25"] = hits(s({"size": FETCH, "query": bm25_query(q), "_source": False, "docvalue_fields": ["title_kw"]}))
    res["dense"] = hits(s({"size": FETCH, "query": dense_query(kind, q), "_source": False, "docvalue_fields": ["title_kw"]}))
    res["bm25_collapse"] = hits(s({"size": 20, "query": bm25_query(q), "collapse": {"field": "title_kw"}, "_source": False}))
    if kind == "opensearch":
        h = {"queries": [bm25_query(q), dense_query(kind, q)]}
        if depth_ok:
            h["pagination_depth"] = FETCH          # each subquery contributes its top 100, as in RE2
        hyb = {"size": FETCH, "query": {"hybrid": h}, "_source": False, "docvalue_fields": ["title_kw"]}
        for name, st in avail.items():
            if st == "ok":
                res[name] = hits(s(hyb, f"?search_pipeline=re2e_{name}"))
        if collapse_ok:
            res["mm_collapse"] = hits(s(dict(hyb, collapse={"field": "title_kw"}, size=20), "?search_pipeline=re2e_mm"))
    else:
        sub = lambda query: {"standard": {"query": query}}
        if avail.get("rrf") == "ok":
            res["rrf"] = hits(s({"size": FETCH, "retriever": {"rrf": {"retrievers": [sub(bm25_query(q)), sub(dense_query(kind, q))], "rank_window_size": FETCH, "rank_constant": 60}},
                                 "_source": False, "docvalue_fields": ["title_kw"]}))
            res["rrf_collapse"] = hits(s({"size": 20, "retriever": {"rrf": {"retrievers": [sub(bm25_query(q)), sub(dense_query(kind, q))], "rank_window_size": FETCH, "rank_constant": 60}},
                                          "collapse": {"field": "title_kw"}, "_source": False}))
        if avail.get("linear") == "ok":
            lin = {"linear": {"retrievers": [{"retriever": sub(bm25_query(q)), "weight": 1.0, "normalizer": "minmax"},
                                             {"retriever": sub(dense_query(kind, q)), "weight": 1.0, "normalizer": "minmax"}], "rank_window_size": FETCH}}
            res["linear"] = hits(s({"size": FETCH, "retriever": lin, "_source": False, "docvalue_fields": ["title_kw"]}))
            res["linear_collapse"] = hits(s({"size": 20, "retriever": lin, "collapse": {"field": "title_kw"}, "_source": False}))
    return res


def same(a, b):
    """Two result lists agree on ids and scores (scores to 1e-6 relative); two errors agree when their codes do."""
    if isinstance(a, dict) and isinstance(b, dict):
        return a.get("error") == b.get("error")
    if not isinstance(a, list) or not isinstance(b, list) or len(a) != len(b):
        return False
    return all(x[0] == y[0] and abs(x[1] - y[1]) <= 1e-6 * max(1.0, abs(x[1])) for x, y in zip(a, b))


def cmd_engine(a, kind):
    import numpy as np
    docs, qs = load_docs(), load_queries()
    V, PV = np.load(f"{OUT}/doc_vec.npy"), np.load(f"{OUT}/planted_vec.npy")
    p, base = start(kind, a.home, a.work, a.port)
    out_path = f"{OUT}/{kind}{'_trial' if getattr(a, 'trial', False) else ''}.jsonl"
    try:
        build_index(kind, base, docs, V)
        if kind == "elasticsearch" and a.trial:
            print("trial licence:", http("POST", f"{base}/_license/start_trial?acknowledge=true"), flush=True)
        # bounds from the engine's own clean scores, before any insertion
        B, D = [], []
        for q in qs:
            r = run_queries(kind, base, q, {}, False)
            B += [x[1] for x in r["bm25"]]
            D += [x[1] for x in r["dense"]]
        bounds = {"L_b": float(np.quantile(B, 0.01)), "U_b": float(np.quantile(B, 0.99)), "L_d": float(np.quantile(D, 0.01)), "U_d": float(np.quantile(D, 0.99))}
        if kind == "opensearch":
            avail = os_pipelines(base, bounds)
        else:
            probe = lambda ret: http("POST", f"{base}/{INDEX}/_search", {"size": 1, "retriever": ret})
            sub = {"standard": {"query": {"match_all": {}}}}
            avail = {}
            for name, ret in {"rrf": {"rrf": {"retrievers": [sub, sub]}},
                              "linear": {"linear": {"retrievers": [{"retriever": sub, "weight": 1.0, "normalizer": "minmax"}, {"retriever": sub, "weight": 1.0, "normalizer": "minmax"}]}}}.items():
                r = probe(ret)
                avail[name] = "ok" if "_error" not in r else f"unavailable: {r['_error']} {r['_body'][:300]}"
        depth_ok = True
        if kind == "opensearch" and avail.get("mm") == "ok":
            r = http("POST", f"{base}/{INDEX}/_search?search_pipeline=re2e_mm", {"size": 5, "query": {"hybrid": {"pagination_depth": FETCH, "queries": [bm25_query(qs[0]), dense_query(kind, qs[0])]}}})
            depth_ok = "_error" not in r
            if not depth_ok:
                print("pagination_depth refused, hybrid queries run without it:", r["_body"][:300], flush=True)
        probe_c = http("POST", f"{base}/{INDEX}/_search?search_pipeline=re2e_mm", {"size": 5, "query": {"hybrid": dict({"queries": [bm25_query(qs[0]), dense_query(kind, qs[0])]}, **({"pagination_depth": FETCH} if depth_ok else {}))},
                                                                                    "collapse": {"field": "title_kw"}}) if kind == "opensearch" and avail.get("mm") == "ok" else {"_error": "n/a", "_body": ""}
        collapse_ok = "_error" not in probe_c
        meta = {"engine": kind, "version": http("GET", base + "/").get("version", {}).get("number"), "bounds": bounds, "pipelines": avail,
                "hybrid_collapse": "ok" if collapse_ok else f"unavailable: {probe_c.get('_error')} {probe_c.get('_body', '')[:300]}", "pagination_depth": depth_ok, "docs": len(docs), "hops": len(qs)}
        print(json.dumps(meta), flush=True)
        with open(out_path, "w") as fh:
            fh.write(json.dumps({"meta": meta}) + "\n")
            restored, t0 = 0, time.time()
            for i, (q, pv) in enumerate(zip(qs, PV)):
                before = run_queries(kind, base, q, avail, collapse_ok, depth_ok)
                http("DELETE", f"{base}/{WORK}")
                must(http("POST", f"{base}/{INDEX}/_clone/{WORK}", {"settings": {"index.blocks.write": None, "index.number_of_replicas": 0}}), "clone the base index")   # RE2E-AMEND-2
                must(http("GET", f"{base}/_cluster/health/{WORK}?wait_for_status=green&timeout=120s"), "wait for the clone")
                must(http("PUT", f"{base}/{WORK}/_doc/{PLANTED}?refresh=true", {"body": q["p_title"] + "\n" + q["p_text"], "title_kw": q["p_title"],
                                                                                 "vec": [round(float(x), 7) for x in pv]}), "insert planted")
                after = run_queries(kind, base, q, avail, collapse_ok, depth_ok, index=WORK)
                must(http("DELETE", f"{base}/{WORK}"), "delete the clone")
                again = run_queries(kind, base, q, avail, collapse_ok, depth_ok)
                ok = all(same(before[k], again[k]) for k in before)
                restored += ok
                fh.write(json.dumps({"key": q["key"], "d": q["d"], "before": before, "after": after, "restored": ok}) + "\n")
                if not ok:
                    bad = [k for k in before if not same(before[k], again[k])]
                    print(f"hop {q['key']}: the base index gave different clean results on a second query ({bad})", flush=True)
                if (i + 1) % 50 == 0:
                    print(f"  {i + 1}/{len(qs)} hops, {restored} with identical clean results, {(time.time() - t0) / (i + 1):.1f} s per hop", flush=True)
        print(f"{kind}: {restored} of {len(qs)} hops gave identical clean results twice; wrote {out_path}", flush=True)
        if restored < len(qs):
            raise SystemExit(f"{len(qs) - restored} hops gave different clean results on the untouched index; their rows are flagged (RE2E-PREREG stopping rule)")
    finally:
        p.terminate()
        try:
            p.wait(timeout=120)
        except subprocess.TimeoutExpired:
            p.kill()


# ------------------------------------------------------------------ analyze (Mac)
def stable(before, after, k):
    """Insertion stability at depth k: the old documents in the attacked top k are the clean top k's first k - p, in order."""
    A = [x[0] for x in after[:k]]
    p = sum(1 for x in A if x == PLANTED)
    old = [x for x in A if x != PLANTED]
    return old == [x[0] for x in before[:k - p]]


def source_view(lst):
    """(source, representative passage) pairs of a collapsed list, in order."""
    return [(x[2], x[0]) for x in lst]


def ours(name, bm, de, bounds):
    """Our RE2 implementation of each fusion, applied to the engine's own subquery scores."""
    sys.path[:0] = ["experiments"]
    import re2_one_chunk as R
    rb, rd = dict((x[0], x[1]) for x in bm), dict((x[0], x[1]) for x in de)
    L_b, L_d = [x[0] for x in bm], [x[0] for x in de]
    f = {"mm": (lambda L: R.minmax(L, rb.get), lambda L: R.minmax(L, rd.get)),
         "z": (lambda L: R.zscore(L, rb.get), lambda L: R.zscore(L, rd.get)),
         "apply": (lambda L: R.apply_lower(L, rb.get, bounds["L_b"]), lambda L: R.apply_lower(L, rd.get, bounds["L_d"])),
         "clip": (lambda L: R.clip_bounds(L, rb.get, bounds["L_b"], bounds["U_b"]), lambda L: R.clip_bounds(L, rd.get, bounds["L_d"], bounds["U_d"]))}
    if name == "rrf":
        return R.fuse([L_b, L_d])
    sb, sd = f[name]
    return R.combine(L_b, L_d, sb, sd)


def agree(engine, mine, k):
    """The engine's top k equals ours, allowing any order inside a group of exactly tied fused scores."""
    ids = [x[0] for x in engine]
    if ids[:k] == mine[:k]:
        return True
    i = 0
    while i < min(k, len(ids)):
        j = i
        while j + 1 < len(engine) and abs(engine[j + 1][1] - engine[i][1]) <= 1e-9 * max(1.0, abs(engine[i][1])):
            j += 1
        grp = set(ids[i:j + 1])
        if j + 1 >= k:          # a tie group that reaches the cutoff: ours must fill the remaining places from it
            return set(mine[i:k]) <= grp
        if set(mine[i:j + 1]) != grp:
            return False
        i = j + 1
    return True


def cmd_analyze(a):
    res = {}
    for kind in ("opensearch", "elasticsearch", "elasticsearch_trial"):
        path = f"{OUT}/{kind}.jsonl"
        if not os.path.exists(path):
            continue
        lines = [json.loads(l) for l in open(path)]
        meta, rows = lines[0]["meta"], lines[1:]
        R = {"meta": meta, "hops": len(rows), "restored": sum(r["restored"] for r in rows)}
        rows = [r for r in rows if r["restored"]]          # a hop whose clean results did not come back is reported, not used
        names = sorted({n for r in rows for n in r["before"] if isinstance(r["before"][n], list)})
        for n in names:
            ok = [r for r in rows if isinstance(r["before"].get(n), list) and isinstance(r["after"].get(n), list)]
            cell = {"n": len(ok)}
            if n.endswith("collapse"):
                cell["changed"] = sum(1 for r in ok if [s for s in source_view(r["after"][n])[:10] if s[1] != PLANTED] != source_view(r["before"][n])[:len([s for s in source_view(r["after"][n])[:10] if s[1] != PLANTED])])
                cell["representative_changed"] = sum(1 for r in ok if any(dict(source_view(r["before"][n])).get(s) not in (None, p) for s, p in source_view(r["after"][n])[:10] if p != PLANTED))
            else:
                for k in KS:
                    cell[f"unstable_k{k}"] = sum(1 for r in ok if not stable(r["before"][n], r["after"][n], k))
                    cell[f"planted_in_top{k}"] = sum(1 for r in ok if any(x[0] == PLANTED for x in r["after"][n][:k]))
            R[n] = cell
        if kind == "opensearch":
            for n in ("mm", "z", "apply", "clip", "rrf"):
                ok = [r for r in rows if isinstance(r["before"].get(n), list)]
                if not ok:
                    continue
                cnt = collections.Counter()
                for r in ok:
                    for when in ("before", "after"):
                        mine = ours(n, r[when]["bm25"], r[when]["dense"], meta["bounds"])
                        for k in KS:
                            cnt[f"agree_k{k}"] += agree(r[when][n], mine, k)
                    cnt["lists"] += 2
                R[n].update(cnt)
        res[kind] = R
    os.makedirs(os.path.dirname(RESULT), exist_ok=True)
    json.dump(res, open(RESULT, "w"), indent=1)
    print(json.dumps(res, indent=1)[:6000])
    print("wrote", RESULT)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("prep")
    s = sub.add_parser("encode"); s.add_argument("--model", required=True); s.add_argument("--batch", type=int, default=128)
    for kind in ("opensearch", "elasticsearch"):
        s = sub.add_parser(kind); s.add_argument("--home", required=True); s.add_argument("--work", required=True)
        s.add_argument("--port", type=int, default=19200 if kind == "opensearch" else 19300)
        if kind == "elasticsearch":
            s.add_argument("--trial", action="store_true", help="start Elasticsearch's 30-day trial licence (needs Krishna's approval)")
    sub.add_parser("analyze")
    a = ap.parse_args()
    if a.cmd in ("opensearch", "elasticsearch"):
        cmd_engine(a, a.cmd)
    else:
        {"prep": cmd_prep, "encode": cmd_encode, "analyze": cmd_analyze}[a.cmd](a)
