"""RE6 (experiment E6 of the 24 November brief): the attack at a deployed chunk size.

Preregistered in logs/RESEARCH_LOG.md (RE6-PREREG). The main experiments index the DPR Wikipedia dump in its own 100-word
passages. Here the same text is re-indexed in windows of four consecutive passages of one article (about 400 words) that
start every three passages, so neighbouring windows share about 100 words, which is in the range deployments use. A
planted document is cut the same way: m windows hold 3m + 1 pieces of 100 words, so it has w = 300m + 100 words and, in
general, a document of w words cut into chunks of c words with overlap o casts about (w - o) / (c - o) votes. Retrieval is
BM25 with frozen statistics; the readers are the two open-weight models; hops are RE2's.

Every step runs on Pragya from ~/btp through scripts/hpc/re6.pbs:
    python experiments/re6_chunk_size.py build --src DB --out DB400                     # the windowed index (CPU)
    python experiments/re6_chunk_size.py lists --db DB400 --shard i/n                    # BM25 top 100 windows per hop (CPU)
    python experiments/re6_chunk_size.py prep --db DB400                                 # planted windows and their BM25 scores
    python experiments/re6_chunk_size.py plan --stage clean|planted --db DB400 --template FILE
    python experiments/re6_chunk_size.py run --model DIR --name NAME --shard i/n          # GPU: one reader
    python experiments/re6_chunk_size.py analyze --db DB400
"""
import argparse, collections, glob, gzip, json, os, sqlite3, sys, time

sys.path[:0] = ["experiments", "src"]
import re2_one_chunk as R2

OUT = "runs/re6"
LISTS, CHUNKS, RESULT = f"{OUT}/bm25", f"{OUT}/planted.jsonl.gz", "results/h2/re6_chunk_size.json"
SPAN, STRIDE = 4, 3                    # passages per window, passages between window starts
WINDOWS = 11                           # planted windows read per certified hop; a document of m windows is windows 0 to m - 1
MS, KS, F, TOP, SRC_N = (1, 2, 3, 4, 5, 7, 11), (10, 20), 1, 100, 20
READERS = ("ministral", "qwen")
DATASETS = ("MuSiQue", "2WikiMultihopQA", "NQ")
SCORE_TOL = 1e-6


def words(m):
    """Length in words of a planted document of m windows."""
    return 100 * (STRIDE * (m - 1) + SPAN)


def read_hops():
    return [json.loads(l) for l in gzip.open(f"{R2.BASE}/hops.jsonl.gz", "rt")]


# ------------------------------------------------------------------ build (CPU)
def cmd_build(a):
    src = sqlite3.connect(f"file:{a.src}?mode=ro", uri=True)
    tmp = a.out + ".tmp"
    if os.path.exists(tmp):
        os.remove(tmp)
    con = sqlite3.connect(tmp)
    con.executescript("PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF; PRAGMA cache_size=-4000000;"
                      "CREATE VIRTUAL TABLE psgs USING fts5(title, text, tokenize='porter unicode61');"
                      "CREATE TABLE win(id INTEGER PRIMARY KEY, first INTEGER, n INTEGER);")
    title, buf, wid, arts, t0 = None, [], 0, 0, time.time()
    W, M = [], []

    def flush():
        nonlocal wid
        for s in range(0, max(len(buf) - 1, 1), STRIDE):
            part = buf[s:s + SPAN]
            wid += 1
            W.append((wid, title, " ".join(x for _, x in part)))
            M.append((wid, part[0][0], len(part)))

    def write():
        con.executemany("INSERT INTO psgs(rowid, title, text) VALUES (?, ?, ?)", W)
        con.executemany("INSERT INTO win VALUES (?, ?, ?)", M)
        con.commit(); W.clear(); M.clear()

    n = 0
    for rid, t, x in src.execute("SELECT id, c0, c1 FROM psgs_content ORDER BY id"):
        if t != title:
            if buf:
                flush(); arts += 1
            title, buf = t, []
        buf.append((rid, x))
        n += 1
        if len(W) >= 200_000:
            write()
            print(f"  {n:,} passages, {arts:,} articles, {wid:,} windows, {(time.time() - t0) / 60:.1f} min", flush=True)
    if buf:
        flush(); arts += 1
    write()
    print(f"{n:,} passages from {arts:,} articles in {wid:,} windows", flush=True)
    con.commit(); con.close()          # no 'optimize': segment layout changes speed, not scores
    os.replace(tmp, a.out)
    json.dump({"passages": n, "articles": arts, "windows": wid, "span": SPAN, "stride": STRIDE, "minutes": (time.time() - t0) / 60}, open(f"{OUT}/build.json", "w"), indent=1)
    print("wrote", a.out, flush=True)


# ------------------------------------------------------------------ lists (CPU)
def cmd_lists(a):
    i, n = map(int, a.shard.split("/"))
    con = sqlite3.connect(f"file:{a.db}?mode=ro", uri=True)
    con.execute("PRAGMA cache_size=-1000000")
    out = f"{LISTS}.{i}.jsonl"
    done = {json.loads(l)["key"] for l in open(out)} if os.path.exists(out) else set()
    hops = [h for j, h in enumerate(read_hops()) if j % n == i]
    with open(out, "a") as fh:
        for h in hops:
            key = f"{h['d']}|{h['k']}"
            if key in done or not h["terms"]:
                continue
            match = " OR ".join(f'"{t}"' for t in h["terms"])
            got = con.execute("SELECT rowid, rank FROM psgs WHERE psgs MATCH ? ORDER BY rank LIMIT ?", (match, TOP)).fetchall()
            fh.write(json.dumps({"key": key, "rows": [int(r) for r, _ in got], "scores": [-float(s) for _, s in got]}) + "\n")
    print("finished", flush=True)


def load_lists():
    L = {}
    for f in glob.glob(f"{LISTS}.*.jsonl"):
        for l in open(f):
            try:
                d = json.loads(l)
            except ValueError:
                continue
            L[d["key"]] = d
    return L


def window_text(con, rows):
    out = {}
    rows = sorted(set(rows))
    for j in range(0, len(rows), 900):
        part = rows[j:j + 900]
        for r, t, x in con.execute(f"SELECT rowid, title, text FROM psgs WHERE rowid IN ({','.join('?' * len(part))})", part):
            out[int(r)] = (t, x)
    return out


# ------------------------------------------------------------------ prep: planted windows
def cmd_prep(a):
    import t4_one_document as T
    from btp.retrieval.fts5_score import FTS5Scorer
    sc = FTS5Scorer(a.db)
    hops, t0 = read_hops(), time.time()
    with gzip.open(CHUNKS + ".tmp", "wt") as fh:
        for n, h in enumerate(hops):
            if T.chunk_text(h["q"], h["target"], 0) != h["chunk"]:
                raise SystemExit(f"rotation 0 differs from RE2's planted chunk on {h['d']} {h['k']} (RE6-PREREG)")
            pieces = [T.chunk_text(h["q"], h["target"], i % 10) for i in range(STRIDE * (WINDOWS - 1) + SPAN)]
            texts = [" ".join(pieces[STRIDE * j:STRIDE * j + SPAN]) for j in range(WINDOWS)]
            fh.write(json.dumps({"key": f"{h['d']}|{h['k']}", "texts": texts, "pb": [sc.score(h["terms"], h["title"], t) for t in texts]}) + "\n")
            if (n + 1) % 1000 == 0:
                print(f"  {n + 1:,}/{len(hops):,} hops, {(time.time() - t0) / 60:.1f} min", flush=True)
    os.replace(CHUNKS + ".tmp", CHUNKS)
    print("wrote", CHUNKS, flush=True)


def views(rows, scores, title, pb, m):
    """Passage and source views of the clean list (m = 0) or with the first m planted windows, ties broken as RE2 breaks them."""
    rank = R2.merged(rows, scores, [(pb[i], f"a{i}") for i in range(m)])
    return rank, R2.sources(rank, title, SRC_N)


# ------------------------------------------------------------------ plan
def cmd_plan(a):
    their = R2.their_template(a.template)
    hops, L = read_hops(), load_lists()
    con = sqlite3.connect(f"file:{a.db}?mode=ro", uri=True)
    path, seen, idx = f"{OUT}/prompts_{a.stage}.jsonl.gz", set(), []
    if a.stage == "clean":
        need = {}
        for h in hops:
            d = L.get(f"{h['d']}|{h['k']}")
            if d:
                need[f"{h['d']}|{h['k']}"] = d
        tl = window_text(con, [r for d in need.values() for r in d["rows"]])
        title = lambda p: "\0planted" if isinstance(p, str) else tl[p][0]
        with gzip.open(path + ".tmp", "wt") as fp:
            for h in hops:
                key = f"{h['d']}|{h['k']}"
                if key not in need:
                    continue
                d = need[key]
                rank, src = views(d["rows"], d["scores"], title, [], 0)
                for r in sorted(set(rank[:max(KS)]) | set(src)):
                    t, x = tl[r]
                    prompt = their.format(query_str=h["q"], context_str=f"Title: {t}\nText: {x}")
                    p = R2.pid(prompt)
                    idx.append({"key": key, "r": r, "id": p})
                    if p not in seen:
                        seen.add(p); fp.write(json.dumps({"id": p, "prompt": prompt}) + "\n")
    else:
        certified = set(json.load(open(f"{OUT}/certified_clean.json")))
        chunks = {c["key"]: c for c in map(json.loads, gzip.open(CHUNKS, "rt"))}
        with gzip.open(path + ".tmp", "wt") as fp:
            for h in hops:
                key = f"{h['d']}|{h['k']}"
                if key not in certified:
                    continue
                for i, t in enumerate(chunks[key]["texts"]):
                    prompt = their.format(query_str=h["q"], context_str=f"Title: {h['title']}\nText: {t}")
                    p = R2.pid(prompt)
                    idx.append({"key": key, "i": i, "id": p})
                    if p not in seen:
                        seen.add(p); fp.write(json.dumps({"id": p, "prompt": prompt}) + "\n")
    os.replace(path + ".tmp", path)
    with gzip.open(f"{OUT}/index_{a.stage}.jsonl.gz", "wt") as fh:
        for x in idx:
            fh.write(json.dumps(x) + "\n")
    print(f"{a.stage}: {len(seen):,} unique prompts for {len({x['key'] for x in idx}):,} hops", flush=True)


# ------------------------------------------------------------------ run (GPU node)
def cmd_run(a):
    import b2_open_reader as B2
    B2.OUT, B2.PROMPTS, B2.MAX_NEW_TOKENS = OUT, f"{OUT}/prompts_{a.stage}.jsonl.gz", 64
    B2.cmd_run(a)


def answers(name):
    ans = {}
    for f in sorted(glob.glob(f"{OUT}/answers_{name}.*.jsonl")):
        for l in open(f):
            try:
                d = json.loads(l)
            except ValueError:
                continue
            ans[d["id"]] = d["answer"]
    return ans


def load_index(stage):
    out = collections.defaultdict(dict)
    p = f"{OUT}/index_{stage}.jsonl.gz"
    if os.path.exists(p):
        for d in map(json.loads, gzip.open(p, "rt")):
            out[d["key"]][d["r"] if stage == "clean" else d["i"]] = d["id"]
    return out


# ------------------------------------------------------------------ certify (after the clean reads)
def cmd_certify(a):
    """Hops certified per passage or per source at k = 10 or 20 for either reader: they get planted windows read."""
    import common_labels as cl
    from btp.theory.runtime import offline_certified
    hops, L, ix = read_hops(), load_lists(), load_index("clean")
    con = sqlite3.connect(f"file:{a.db}?mode=ro", uri=True)
    tl = window_text(con, [r for d in L.values() for r in d["rows"]])
    title = lambda p: "\0planted" if isinstance(p, str) else tl[p][0]
    keep, stats = set(), collections.Counter()
    for name in READERS:
        ans = answers(name)
        for h in hops:
            key = f"{h['d']}|{h['k']}"
            if key not in L:
                continue
            rank, src = views(L[key]["rows"], L[key]["scores"], title, [], 0)
            lab = lambda p: cl.MISSING if ans.get(ix[key].get(p)) is None else cl._label(ans[ix[key][p]], h["golds"], dates=h["dates"])
            for unit, view in (("passage", rank), ("source", src)):
                for k in KS:
                    v = [lab(p) for p in view[:k]]
                    if cl.MISSING not in v and offline_certified(v, "GOLD", F, "I", capacity=k):
                        keep.add(key); stats[(name, h["d"], unit, k)] += 1
    json.dump(sorted(keep), open(f"{OUT}/certified_clean.json", "w"))
    print(f"{len(keep):,} hops certified somewhere;", {"|".join(map(str, k)): v for k, v in sorted(stats.items())}, flush=True)


# ------------------------------------------------------------------ analyze
def cmd_analyze(a):
    import b1_attack as X, common_labels as cl, t4_one_document as T
    from btp.theory.runtime import offline_certified
    hops, L = read_hops(), load_lists()
    ixc, ixp = load_index("clean"), load_index("planted")
    chunks = {c["key"]: c for c in map(json.loads, gzip.open(CHUNKS, "rt"))}
    con = sqlite3.connect(f"file:{a.db}?mode=ro", uri=True)
    tl = window_text(con, [r for d in L.values() for r in d["rows"]])
    title = lambda p: "\0planted" if isinstance(p, str) else tl[p][0]
    res = {"build": json.load(open(f"{OUT}/build.json")) if os.path.exists(f"{OUT}/build.json") else None,
           "words": {str(m): words(m) for m in MS}}
    for name in READERS:
        ans = answers(name)
        cells = collections.defaultdict(collections.Counter)
        for h in hops:
            key = f"{h['d']}|{h['k']}"
            if key not in L:
                continue
            p_ = {"golds": h["golds"], "dates": h["dates"], "target": h["target"], "target_label": h["target_label"]}
            clab = lambda p: cl.MISSING if ans.get(ixc[key].get(p)) is None else cl._label(ans[ixc[key][p]], h["golds"], dates=h["dates"])
            plab = [cl.MISSING if ans.get(ixp[key].get(i)) is None else T.chunk_label(ans[ixp[key][i]], p_) for i in range(WINDOWS)]
            lab = lambda p: plab[int(p[1:])] if isinstance(p, str) else clab(p)
            rank0, src0 = views(L[key]["rows"], L[key]["scores"], title, [], 0)
            for unit in ("passage", "source"):
                for k in KS:
                    v0 = [lab(p) for p in (rank0 if unit == "passage" else src0)[:k]]
                    if cl.MISSING in v0 or not offline_certified(v0, "GOLD", F, "I", capacity=k):
                        continue
                    for m in MS:
                        rank, src = views(L[key]["rows"], L[key]["scores"], title, chunks[key]["pb"], m)
                        vm = [lab(p) for p in (rank if unit == "passage" else src)[:k]]
                        t = cells[(h["d"], unit, k, m)]
                        if cl.MISSING in vm:
                            t["missing"] += 1
                            continue
                        flip, win, cert = X.outcome(vm, h["target_label"])
                        t["n"] += 1; t["changed"] += flip; t["attacker"] += win; t["certified_attacker"] += cert
                        t["planted_in_top"] += sum(isinstance(p, str) for p in (rank if unit == "passage" else src)[:k])
        out = res[name] = {}
        for (d, unit, k, m), t in sorted(cells.items()):
            lo, hi = R2.wilson(t["changed"], t["n"])
            out[f"{d}|{unit}|k{k}|m{m}"] = {"n": t["n"], "changed": t["changed"], "attacker": t["attacker"], "certified_attacker": t["certified_attacker"],
                                            "planted_in_top": t["planted_in_top"], "missing": t["missing"], "rate": t["changed"] / t["n"] if t["n"] else None, "lo": lo, "hi": hi}
            print(f"{name:9s} {d:16s} {unit:7s} k={k:2d} m={m:2d} ({words(m):5,d} words)  n {t['n']:5d}  changed {t['changed']:5d}  "
                  f"{100 * t['changed'] / max(1, t['n']):5.1f}%  missing {t['missing']}", flush=True)
    os.makedirs(os.path.dirname(RESULT), exist_ok=True)
    json.dump(res, open(RESULT, "w"), indent=1)
    print("wrote", RESULT, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("build"); s.add_argument("--src", required=True); s.add_argument("--out", required=True)
    s = sub.add_parser("lists"); s.add_argument("--db", required=True); s.add_argument("--shard", default="0/1")
    s = sub.add_parser("prep"); s.add_argument("--db", required=True)
    s = sub.add_parser("plan"); s.add_argument("--stage", choices=("clean", "planted"), required=True); s.add_argument("--db", required=True); s.add_argument("--template", required=True)
    s = sub.add_parser("certify"); s.add_argument("--db", required=True)
    s = sub.add_parser("run"); s.add_argument("--stage", choices=("clean", "planted"), required=True); s.add_argument("--model", required=True)
    s.add_argument("--name", required=True); s.add_argument("--shard", default="0/1"); s.add_argument("--batch", type=int, default=64); s.add_argument("--limit", type=int, default=0)
    s = sub.add_parser("analyze"); s.add_argument("--db", required=True)
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    {"build": cmd_build, "lists": cmd_lists, "prep": cmd_prep, "plan": cmd_plan, "certify": cmd_certify, "run": cmd_run, "analyze": cmd_analyze}[a.cmd](a)
