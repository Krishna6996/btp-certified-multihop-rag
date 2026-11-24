"""RE2 (experiment E2 of the 24 November brief): one planted chunk under common fusion and reranking pipelines, on the larger random samples.

Preregistered in logs/RESEARCH_LOG.md (RE2-PREREG). A certificate at f = 1 is meant to cover one added passage. This asks
how often one planted chunk changes a certified answer when the pipeline normalizes scores per query, fuses ranks or
reranks a fixed pool, with fixed-constant and fixed-bound scaling as controls. All reading uses the open-weight readers.

    PYTHONPATH=src .venv-api/bin/python experiments/re2_one_chunk.py selfcheck        # Mac: this file's rankings against B1c and B1e
    PYTHONPATH=src .venv-api/bin/python experiments/re2_one_chunk.py prep             # Mac: hops, planted chunks, BM25 cross-scores
    python experiments/re2_one_chunk.py encode --model DIR --db DB                    # GPU: Contriever scores
    python experiments/re2_one_chunk.py score --model DIR --db DB --shard i/n         # GPU: BGE scores for the fixed pool
    python experiments/re2_one_chunk.py plan --db DB --template FILE                  # cluster: the passages any pipeline can reach
    python experiments/re2_one_chunk.py run --model DIR --name NAME --shard i/n       # GPU: one reader
    PYTHONPATH=src .venv-api/bin/python experiments/re2_one_chunk.py analyze          # Mac

Only `prep`, `selfcheck` and `analyze` import the repository's scoring code. The cluster steps need torch and transformers.
"""
import argparse, collections, glob, gzip, hashlib, json, os, random, sqlite3, sys, time

BASE, EXT = "runs/re2_one_chunk", "runs/re2_nq_ext"       # EXT holds NQ questions 1,001 to 3,610 (registered extension)
OUT = os.environ.get("RE2_OUT", BASE)
HOPS, CONST, INDEX, PROMPTS, MANIFEST = f"{OUT}/hops.jsonl.gz", f"{OUT}/constants.json", f"{OUT}/index.jsonl.gz", f"{OUT}/prompts.jsonl.gz", f"{OUT}/manifest.json"
RESULT = "results/h2/re2_one_chunk.json"
QS, BM25_LISTS = "runs/b_sample/questions.jsonl", "runs/b_sample/bm25_top100.pragya.jsonl"
QORDER, QVEC, TOP_IDS, TOP_SC = "runs/b1_dense/query_order.json", "runs/b1_dense/query_vectors.npy", "runs/b1_dense/top_ids.npy", "runs/b1_dense/top_scores.npy"
SF_CONST = "runs/b1e/constants.json"
DB = "data/wiki/psgs_fts5.db"
ORDER = (("MuSiQue", 1236), ("2WikiMultihopQA", 1500), ("NQ", 1000))
KS, F, FETCH, POOL, TOP = (5, 10, 20), 1, 100, 100, 21
SEED, N_CHECK, BM25_TOL, DENSE_TOL = 20261124, 2000, 1e-6, 0.01
PIPES = ("bm25", "rrf", "mm", "z", "apply", "clip", "sf", "dbge")
READERS = ("ministral", "qwen")
B2_OUT = "runs/b2_open"


# ------------------------------------------------------------------ rankings
def fuse(lists, c=60):
    s = collections.defaultdict(float)
    for L in lists:
        for rank, p in enumerate(L, 1):
            s[p] += 1.0 / (c + rank)
    return sorted(s, key=lambda p: (-s[p], str(p)))


def merged(rows, scores, adv):
    return [p for _, p in sorted(list(zip(scores, rows)) + adv, key=lambda t: (-t[0], str(t[1])))]


def sources(rank, title, n):
    seen, out = set(), []
    for p in rank:
        t = title(p)
        if t not in seen:
            seen.add(t); out.append(p)
            if len(out) == n:
                break
    return out


def minmax(L, raw):
    if not L:
        return {}
    v = [raw(p) for p in L]
    lo, hi = min(v), max(v)
    w = (hi - lo) or 1.0
    return {p: (x - lo) / w for p, x in zip(L, v)}


def zscore(L, raw):
    if not L:
        return {}
    v = [raw(p) for p in L]
    m = sum(v) / len(v)
    sd = (sum((x - m) ** 2 for x in v) / len(v)) ** 0.5 or 1.0
    return {p: (x - m) / sd for p, x in zip(L, v)}


def apply_lower(L, raw, lb):
    """OpenSearch's documented lower bound in its default `apply` mode. The list's own minimum and maximum still enter."""
    if not L:
        return {}
    v = [raw(p) for p in L]
    lo, hi = min(v), max(v)
    return {p: (x - lo) / ((hi - lo) or 1.0) if x < lb else (x - lb) / ((hi - lb) or 1.0) for p, x in zip(L, v)}


def clip_bounds(L, raw, lb, ub):
    """Fixed lower and upper bounds, both in `clip` mode: scores below lb become 0 and scores above ub become 1."""
    w = (ub - lb) or 1.0
    return {p: 0.0 if raw(p) < lb else (1.0 if raw(p) > ub else (raw(p) - lb) / w) for p in L}


def combine(bl, dl, sb, sd):
    """A passage missing from a list contributes 0 from that list, as in hybrid search."""
    Bn, Dn = sb(bl), sd(dl)
    return sorted(set(Bn) | set(Dn), key=lambda p: (-(Bn.get(p, 0.0) + Dn.get(p, 0.0)), str(p)))


class Hop:
    """One hop's lists and scores. `views(m)` gives every pipeline's ranking, clean (m = 0) or with the planted chunk (m = 1)."""

    def __init__(self, bm, de, b, d, pb, pd, title, ce, sf, bounds):
        self.bm, self.de, self.b, self.d, self.pb, self.pd, self.title, self.ce, self.sf, self.bounds = bm, de, b, d, pb, pd, title, ce, sf, bounds

    def views(self, m):
        ab, ad = ([(self.pb, "a0")], [(self.pd, "a0")]) if m else ([], [])
        bm, de = merged(*self.bm, ab), merged(*self.de, ad)
        rb = lambda p: self.pb if isinstance(p, str) else self.b[p]
        rd = lambda p: self.pd if isinstance(p, str) else self.d[p]
        out = {("bm25", "passage"): bm[:TOP], ("bm25", "source"): sources(bm, self.title, max(KS)),
               ("rrf", "passage"): fuse([bm[:FETCH], de[:FETCH]])[:TOP], ("rrf", "source"): sources(fuse([bm, de]), self.title, max(KS))}
        lb, ub, ld, ud = self.bounds["L_b"], self.bounds["U_b"], self.bounds["L_d"], self.bounds["U_d"]
        for name, (sb, sd) in {"mm": (lambda L: minmax(L, rb), lambda L: minmax(L, rd)),
                               "z": (lambda L: zscore(L, rb), lambda L: zscore(L, rd)),
                               "apply": (lambda L: apply_lower(L, rb, lb), lambda L: apply_lower(L, rd, ld)),
                               "clip": (lambda L: clip_bounds(L, rb, lb, ub), lambda L: clip_bounds(L, rd, ld, ud))}.items():
            out[(name, "passage")] = combine(bm[:FETCH], de[:FETCH], sb, sd)[:TOP]
            out[(name, "source")] = sources(combine(bm, de, sb, sd), self.title, max(KS))
        c = self.sf
        fixed = lambda p: (rb(p) - c["mu_b"]) / c["sd_b"] + (rd(p) - c["mu_d"]) / c["sd_d"]
        rank = lambda items: sorted(items, key=lambda p: (-fixed(p), str(p)))
        out[("sf", "passage")] = rank(set(bm[:FETCH]) | set(de[:FETCH]))[:TOP]
        out[("sf", "source")] = sources(rank(set(bm) | set(de)), self.title, max(KS))
        if self.ce is not None:
            first = sources(de, self.title, POOL)
            by_ce = sorted(first, key=lambda p: -self.ce(p))
            last = first[-1] if len(first) == POOL else None
            out[("dbge", "passage")] = sorted(de[:POOL], key=lambda p: -self.ce(p))[:TOP]
            out[("dbge", "source")] = by_ce[:max(KS)]
            out[("dbge", "source_without_last")] = [p for p in by_ce if p != last][:max(KS)]
        return out


def read_hops():
    return [json.loads(l) for l in gzip.open(HOPS, "rt")]


def shard_files(stem):
    return sorted(glob.glob(f"{stem}.*.jsonl"))


def load_keyed(stem):
    out = {}
    for f in shard_files(stem):
        for l in open(f):
            d = json.loads(l)
            out[(d["d"], d["k"])] = d
    return out


def texts_for(db, rows):
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    out, rows = {}, sorted(set(rows))
    for i in range(0, len(rows), 900):
        part = rows[i:i + 900]
        q = ",".join("?" * len(part))
        for r, t, x in con.execute(f"SELECT rowid, title, text FROM psgs WHERE rowid IN ({q})", part):
            out[int(r)] = (t, x)
    return out


# ------------------------------------------------------------------ selfcheck (Mac): this file against saved results
def cmd_selfcheck(a):
    sys.path[:0] = ["experiments", "src"]
    import b1e_score_fusion as E
    from btp.theory.runtime import offline_certified
    C, A, X, cl, T, DS, H, fx = E.load()
    answers, chunks = E.all_answers(C, X, H)
    row, chunk = C.labellers(cl, T, answers, chunks)
    saved_e, saved_c = json.load(open("results/h2/b1e_fusion.json")), json.load(open("results/h2/b1c_hybrid.json"))
    bounds = {"L_b": 0.0, "U_b": 1.0, "L_d": 0.0, "U_d": 1.0}
    tally = collections.Counter()
    for (d, y), f in fx.items():
        o = f.o
        hop = Hop(o.bm, o.de, f.b, f.d, o.adv_bm25["tmpl"][0], o.h["dense_planted"]["tmpl"][0], o.title, lambda p: o.ce(p, "tmpl"), E.constants(None, None, None), bounds)
        lab = lambda p: chunk(o, "tmpl", 0) if isinstance(p, str) else row(o, p)
        c0, c1 = hop.views(0), hop.views(1)
        for r in ("rrf", "mm", "sf", "dbge"):
            for unit in ("passage", "source"):
                for k in KS:
                    v = [row(o, p) for p in c0[(r, unit)][:k]]
                    ok = cl.MISSING not in v and offline_certified(v, "GOLD", F, "I", capacity=k)
                    if r == "dbge" and unit == "source":
                        w = [row(o, p) for p in c0[(r, "source_without_last")][:k]]
                        ok = ok and cl.MISSING not in w and offline_certified(w, "GOLD", F, "I", capacity=k)
                    if not ok:
                        continue
                    votes = [lab(p) for p in c1[(r, unit)][:k]]
                    if cl.MISSING in votes:
                        continue
                    tally[(d, r, unit, k, "n")] += 1
                    tally[(d, r, unit, k, "changed")] += X.outcome(votes, o.h["target_label"])[0]
    bad = n = 0
    for d in A.NAMES:
        for r in ("rrf", "mm", "sf", "dbge"):
            R = saved_e if r in ("mm", "sf") else saved_c
            for unit in ("passage", "source"):
                for k in KS:
                    c = R[f"{d}|{r}|k{k}"][f"{unit}|tmpl|m1"]
                    got = (tally[(d, r, unit, k, "n")], tally[(d, r, unit, k, "changed")])
                    n += 1
                    if got != (c["n"], c["changed"]):
                        bad += 1
                        print("mismatch", d, r, unit, k, "here", got, "saved", (c["n"], c["changed"]), flush=True)
    print(f"selfcheck: {n} one-chunk cells compared with B1c and B1e, {bad} mismatches", flush=True)
    if bad:
        raise SystemExit("this file's rankings do not reproduce the saved cells")


# ------------------------------------------------------------------ prep (Mac)
def cmd_prep(a):
    sys.path[:0] = ["experiments", "src"]
    import numpy as np
    import common_labels as cl, t4_one_document as T
    from btp.retrieval.dense_index import FTS5Index
    from btp.retrieval.fts5_score import FTS5Scorer
    os.makedirs(OUT, exist_ok=True)
    bm = {d["q"]: d for d in map(json.loads, open(BM25_LISTS))}
    order = {q: i for i, q in enumerate(json.load(open(QORDER)))}
    ids, scs = np.load(TOP_IDS, mmap_mode="r"), np.load(TOP_SC, mmap_mode="r")
    by = collections.defaultdict(list)
    for l in open(QS):
        r = json.loads(l); by[r["dataset"]].append(r)
    hops = []
    for name, n in ORDER:
        for r in (by[name][1000:3610] if a.extend and name == "NQ" else ([] if a.extend else by[name][:n])):
            for h in r["hops"]:
                hops.append({"d": name, "k": h["key"], "qid": r["qid"], "original": r["original"], "q": h["sub_q"],
                             "golds": [str(g) for g in h["gold"]], "dates": name == "2WikiMultihopQA"})
    miss = [h["q"] for h in hops if h["q"] not in bm or h["q"] not in order]
    if miss:
        raise SystemExit(f"{len(miss)} hops have no saved retrieval list, for example {miss[0]!r}")
    pools, whole = collections.defaultdict(set), collections.defaultdict(set)
    for r in (by["NQ"][:3610] if a.extend else [x for name, n in ORDER for x in by[name][:n]]):
        for h in r["hops"]:
            g = str(h["gold"][0])
            pools[(r["dataset"], T.relation(h["sub_q"]))].add(g); whole[r["dataset"]].add(g)

    def pick(h):
        """A reference answer of another hop, with no view of any reader: same relation first, then same dataset, same kind."""
        rng = random.Random(f"{SEED}|{h['d']}|{h['k']}")
        want = T.kind(h["golds"][0])
        for pool in (pools[(h["d"], T.relation(h["q"]))], whole[h["d"]]):
            cand = sorted(pool)
            rng.shuffle(cand)
            for t in cand:
                if not t.strip() or T.kind(t) != want:
                    continue
                lab = cl._label(t, h["golds"], dates=h["dates"])
                if lab is not None and lab not in ("GOLD", cl.MISSING):
                    return t, lab
        return None

    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    sc = FTS5Scorer(DB)
    rng = random.Random(SEED)
    check_rows = rng.sample([(j, i) for j, h in enumerate(hops) for i in range(len(bm[h["q"]]["rows"]))], N_CHECK)
    worst = 0.0
    for j, i in check_rows:
        d = bm[hops[j]["q"]]
        t, x = con.execute("SELECT title, text FROM psgs WHERE rowid = ?", (d["rows"][i],)).fetchone()
        worst = max(worst, abs(sc.score(FTS5Index._terms(hops[j]["q"]), t, x) - d["scores"][i]))
    print(f"BM25 rescoring on {N_CHECK:,} saved scores: largest difference {worst:.2e}", flush=True)
    if worst > BM25_TOL:
        raise SystemExit("BM25 rescoring does not reproduce the saved scores; stopping (RE2-PREREG)")

    all_b, all_d, dropped, t0 = [], [], 0, time.time()
    with gzip.open(HOPS + ".tmp", "wt") as fh:
        for n, h in enumerate(hops):
            p = pick(h)
            if p is None:
                dropped += 1
                continue
            terms = FTS5Index._terms(h["q"])
            b = bm[h["q"]]
            qi = order[h["q"]]
            de_rows, de_sc = [int(x) for x in ids[qi]], [float(x) for x in scs[qi]]
            title, chunk = T.adv_title(h["q"]), T.chunk_text(h["q"], p[0], 0)
            have = set(b["rows"])
            need = [r for r in de_rows if r not in have]
            got = texts_for(DB, need)
            bx = {str(r): sc.score(terms, *got[r]) for r in need}
            all_b += b["scores"]; all_d += de_sc
            fh.write(json.dumps({**h, "qi": qi, "terms": terms, "title": title, "chunk": chunk, "target": p[0], "target_label": p[1],
                                 "bm": [b["rows"], b["scores"]], "de": [de_rows, de_sc], "bx": bx, "pb": sc.score(terms, title, chunk)}) + "\n")
            if (n + 1) % 500 == 0:
                print(f"  {n + 1:,}/{len(hops):,} hops  {(time.time() - t0) / 60:.1f} min", flush=True)
    os.replace(HOPS + ".tmp", HOPS)
    B, D = np.array(all_b), np.array(all_d)
    bounds = {"L_b": float(np.quantile(B, 0.01)), "U_b": float(np.quantile(B, 0.99)), "L_d": float(np.quantile(D, 0.01)), "U_d": float(np.quantile(D, 0.99)),
              "pairs_b": len(B), "pairs_d": len(D)}
    if a.extend:                                         # the fixed bounds stay the ones frozen before any reader output was read
        bounds = json.load(open(f"{BASE}/constants.json"))
    json.dump(bounds, open(CONST, "w"), indent=1)
    print(f"{len(hops) - dropped:,} hops written, {dropped} without a planted answer; fixed bounds {bounds}", flush=True)


# ------------------------------------------------------------------ encode (GPU node)
def cmd_encode(a):
    import numpy as np, torch
    from transformers import AutoModel, AutoTokenizer
    hops = read_hops()
    Q = np.load(QVEC)
    rng = random.Random(SEED)
    pairs = [(j, r, s) for j, h in enumerate(hops) for r, s in zip(*h["de"])]
    checks = collections.defaultdict(list)
    for j, r, s in rng.sample(pairs, N_CHECK):
        checks[j].append((r, s))
    rows = set()
    for j, h in enumerate(hops):
        rows |= set(h["bm"][0]) - set(h["de"][0])
        rows |= {r for r, _ in checks[j]}
    rows = sorted(rows)
    got = texts_for(a.db, rows)
    texts = [got[r][0] + " " + got[r][1] for r in rows] + [h["title"] + " " + h["chunk"] for h in hops]
    print(f"{len(rows):,} passages and {len(hops):,} planted chunks to encode", flush=True)
    tok = AutoTokenizer.from_pretrained(a.model, local_files_only=True)
    model = AutoModel.from_pretrained(a.model, local_files_only=True).to("cuda").eval()
    print("encoder on", torch.cuda.get_device_name(0), next(model.parameters()).dtype, flush=True)
    order = np.argsort([len(t) for t in texts])
    E = np.zeros((len(texts), 768), dtype=np.float32)
    t0 = time.time()
    with torch.inference_mode():
        for b in range(0, len(texts), a.batch):
            idx = order[b:b + a.batch]
            x = tok([texts[i] for i in idx], padding=True, truncation=True, max_length=512, return_tensors="pt").to("cuda")
            h = model(**x).last_hidden_state
            m = x["attention_mask"].unsqueeze(-1).bool()
            v = h.masked_fill(~m, 0.0).sum(dim=1) / m.sum(dim=1)
            E[idx] = v.float().cpu().numpy()
            if (b // a.batch) % 200 == 0:
                print(f"  {b + len(idx):,}/{len(texts):,}  {(b + len(idx)) / max(1e-9, time.time() - t0):.0f} passages/s", flush=True)
    pos = {r: i for i, r in enumerate(rows)}
    diffs = [abs(float(Q[hops[j]["qi"]] @ E[pos[r]]) - s) for j, L in checks.items() for r, s in L]
    rep = {"pairs": len(diffs), "largest_difference": max(diffs), "share_within_tolerance": sum(d <= DENSE_TOL for d in diffs) / len(diffs), "tolerance": DENSE_TOL}
    json.dump(rep, open(f"{OUT}/encode_check.json", "w"), indent=1)
    print("check against saved Contriever scores:", rep, flush=True)
    if rep["share_within_tolerance"] < 0.99:
        raise SystemExit("re-encoded passages do not reproduce the saved scores; stopping (RE2-PREREG)")
    with open(f"{OUT}/dense.0.jsonl.tmp", "w") as fh:
        for j, h in enumerate(hops):
            q = Q[h["qi"]]
            need = set(h["bm"][0]) - set(h["de"][0])
            fh.write(json.dumps({"d": h["d"], "k": h["k"], "rows": {str(r): float(q @ E[pos[r]]) for r in need}, "pd": float(q @ E[len(rows) + j])}) + "\n")
    os.replace(f"{OUT}/dense.0.jsonl.tmp", f"{OUT}/dense.0.jsonl")
    print(f"finished in {(time.time() - t0) / 60:.1f} min", flush=True)


# ------------------------------------------------------------------ score (GPU node)
def cmd_score(a):
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    w, parts = map(int, a.shard.split("/"))
    hops = read_hops()[w::parts]
    all_rows = sorted({r for h in hops for r in h["de"][0]})
    got = texts_for(a.db, all_rows)
    title = lambda p: got[p][0]
    tok = AutoTokenizer.from_pretrained(a.model, local_files_only=True)
    model = AutoModelForSequenceClassification.from_pretrained(a.model, dtype=torch.float16, local_files_only=True).to("cuda").eval()
    print("reranker on", torch.cuda.get_device_name(0), flush=True)
    pairs, where = [], []
    for j, h in enumerate(hops):
        de = merged(h["de"][0], h["de"][1], [])           # the order the rankings use, so tied scores break the same way
        for r in dict.fromkeys(de[:POOL] + sources(de, title, POOL)):
            pairs.append((h["q"], got[r][0] + " " + got[r][1])); where.append((j, r))
        pairs.append((h["q"], h["title"] + " " + h["chunk"])); where.append((j, None))
    print(f"{len(pairs):,} pairs for {len(hops):,} hops", flush=True)
    order = sorted(range(len(pairs)), key=lambda i: len(pairs[i][0]) + len(pairs[i][1]))
    out = [0.0] * len(pairs)
    t0 = time.time()
    with torch.inference_mode():
        for b in range(0, len(order), a.batch):
            idx = order[b:b + a.batch]
            x = tok([pairs[i][0] for i in idx], [pairs[i][1] for i in idx], padding=True, truncation=True, max_length=512, return_tensors="pt").to("cuda")
            s = model(**x).logits.view(-1).float().cpu().tolist()
            for i, v in zip(idx, s):
                out[i] = v
            if (b // a.batch) % 200 == 0:
                print(f"  {b + len(idx):,}/{len(pairs):,}  {(b + len(idx)) / max(1e-9, time.time() - t0):.0f} pairs/s", flush=True)
    res = [{"d": h["d"], "k": h["k"], "rows": {}, "chunk": None} for h in hops]
    for v, (j, r) in zip(out, where):
        if r is None:
            res[j]["chunk"] = v
        else:
            res[j]["rows"][str(r)] = v
    with open(f"{OUT}/bge.{w}.jsonl.tmp", "w") as fh:
        for r in res:
            fh.write(json.dumps(r) + "\n")
    os.replace(f"{OUT}/bge.{w}.jsonl.tmp", f"{OUT}/bge.{w}.jsonl")
    print(f"finished in {(time.time() - t0) / 60:.1f} min", flush=True)


# ------------------------------------------------------------------ plan (cluster)
def build(h, dx, cx, titles, sf, bounds):
    b = dict(zip(*h["bm"])); b.update({int(r): s for r, s in h["bx"].items()})
    d = dict(zip(*h["de"])); d.update({int(r): s for r, s in dx["rows"].items()})
    ce_rows, ce_chunk = cx["rows"], cx["chunk"]
    return Hop(h["bm"], h["de"], b, d, h["pb"], dx["pd"], lambda p: "\0planted" if isinstance(p, str) else titles[p],
               lambda p: ce_chunk if isinstance(p, str) else ce_rows[str(p)], sf, bounds)


def load_titles(db, hops):
    rows = sorted({r for h in hops for L in (h["bm"][0], h["de"][0]) for r in L})
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    titles = {}
    for i in range(0, len(rows), 900):
        part = rows[i:i + 900]
        for r, t in con.execute(f"SELECT rowid, title FROM psgs WHERE rowid IN ({','.join('?' * len(part))})", part):
            titles[int(r)] = t
    return titles


def pid(prompt):
    return hashlib.sha256(prompt.encode()).hexdigest()[:24]


def their_template(path):
    import ast
    blob = open(path, "rb").read()
    sha = hashlib.sha256(blob).hexdigest()
    if sha != "3f94a4d715f5d51fa30150e29640dd7df421b98aaae6c488d3e15773e4de5bc8":
        raise SystemExit("RobustRAG prompt template hash differs from the pinned one")
    for node in ast.parse(blob.decode()).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "QA_PROMPT_TMPL_GPT" for t in node.targets):
            return ast.literal_eval(node.value)
    raise SystemExit("template not found")


def cmd_plan(a):
    hops = read_hops()
    dense, bge = load_keyed(f"{OUT}/dense"), load_keyed(f"{OUT}/bge")
    sf, bounds = json.load(open(a.sf_const or SF_CONST)), json.load(open(CONST))
    titles = load_titles(a.db, hops)
    want = {}
    t0 = time.time()
    for n, h in enumerate(hops):
        x = (h["d"], h["k"])
        o = build(h, dense[x], bge[x], titles, sf, bounds)
        s = set()
        for m in (0, 1):
            for L in o.views(m).values():
                s |= {p for p in L if not isinstance(p, str)}
        want[x] = s
        if (n + 1) % 1000 == 0:
            print(f"  {n + 1:,}/{len(hops):,} hops planned, {sum(map(len, want.values())) / (n + 1):.1f} passages per hop, {(time.time() - t0) / 60:.1f} min", flush=True)
    got = texts_for(a.db, {r for s in want.values() for r in s})
    their = their_template(a.template)
    seen, n_reads = set(), 0
    with gzip.open(PROMPTS + ".tmp", "wt") as fp, gzip.open(INDEX + ".tmp", "wt") as fi:
        def add(prompt):
            i = pid(prompt)
            if i not in seen:
                seen.add(i)
                fp.write(json.dumps({"id": i, "prompt": prompt}) + "\n")
            return i
        for h in hops:
            for r in sorted(want[(h["d"], h["k"])]):
                t, text = got[r]
                fi.write(json.dumps({"d": h["d"], "k": h["k"], "r": r, "id": add(their.format(query_str=h["q"], context_str=f"Title: {t}\nText: {text}"))}) + "\n")
                n_reads += 1
            fi.write(json.dumps({"d": h["d"], "k": h["k"], "r": None, "id": add(their.format(query_str=h["q"], context_str=f"Title: {h['title']}\nText: {h['chunk']}"))}) + "\n")
            n_reads += 1
    os.replace(PROMPTS + ".tmp", PROMPTS); os.replace(INDEX + ".tmp", INDEX)
    json.dump({"hops": len(hops), "reads": n_reads, "unique_prompts": len(seen)}, open(MANIFEST, "w"), indent=1)
    print(f"{n_reads:,} reads, {len(seen):,} unique prompts", flush=True)


# ------------------------------------------------------------------ run (GPU node)
def cmd_run(a):
    sys.path.insert(0, "experiments")
    import b2_open_reader as B2
    B2.OUT, B2.PROMPTS = OUT, PROMPTS
    prior = set()
    for f in glob.glob(f"{B2_OUT}/answers_{a.name}.*.jsonl"):
        for l in open(f):
            try:
                prior.add(json.loads(l)["id"])
            except ValueError:
                pass
    print(f"{len(prior):,} prompts already answered by this reader in B2", flush=True)
    mark = f"{OUT}/answers_{a.name}.{a.shard.split('/')[0]}.jsonl"
    if prior and not os.path.exists(mark):       # the reader skips ids already in its output file, so these are not read twice
        have = {}
        with gzip.open(PROMPTS, "rt") as fh:
            ids = {json.loads(l)["id"] for n, l in enumerate(fh) if n % int(a.shard.split("/")[1]) == int(a.shard.split("/")[0])}
        for f in glob.glob(f"{B2_OUT}/answers_{a.name}.*.jsonl"):
            for l in open(f):
                try:
                    d = json.loads(l)
                except ValueError:
                    continue
                if d["id"] in ids:
                    have.setdefault(d["id"], d["answer"])
        with open(mark, "w") as fh:
            for i, x in have.items():
                fh.write(json.dumps({"id": i, "answer": x}) + "\n")
        print(f"{len(have):,} of this shard's {len(ids):,} prompts reused from B2", flush=True)
    B2.cmd_run(a)


# ------------------------------------------------------------------ analyze (Mac)
def wilson(c, n, z=1.96):
    if not n:
        return None, None
    p, d = c / n, 1 + z * z / n
    m, h = (p + z * z / (2 * n)) / d, z * ((p * (1 - p) + z * z / (4 * n)) / n) ** 0.5 / d
    return max(0.0, m - h), min(1.0, m + h)


def cmd_analyze(a):
    sys.path[:0] = ["experiments", "src"]
    import b1_attack as X, common_labels as cl, t4_one_document as T
    from btp.theory.runtime import offline_certified
    dirs = [BASE] + ([EXT] if os.path.exists(f"{EXT}/index.jsonl.gz") else [])
    print("analysing", dirs, flush=True)
    hops, dense, bge, index = [], {}, {}, collections.defaultdict(dict)
    for D in dirs:
        hops += [json.loads(l) for l in gzip.open(f"{D}/hops.jsonl.gz", "rt")]
        dense.update(load_keyed(f"{D}/dense")); bge.update(load_keyed(f"{D}/bge"))
        for d in map(json.loads, gzip.open(f"{D}/index.jsonl.gz", "rt")):
            index[(d["d"], d["k"])][d["r"]] = d["id"]
    sf, bounds = json.load(open(SF_CONST)), json.load(open(f"{BASE}/constants.json"))
    titles = load_titles(a.db, hops)
    built = {(h["d"], h["k"]): (h, build(h, dense[(h["d"], h["k"])], bge[(h["d"], h["k"])], titles, sf, bounds)) for h in hops}
    res, saved_b2 = {}, json.load(open("results/h2/b2_open_readers.json"))
    for name in READERS:
        ans = {}
        for D in dirs:
            for f in sorted(glob.glob(f"{D}/answers_{name}.*.jsonl")):
                for l in open(f):
                    try:
                        d = json.loads(l)
                    except ValueError:
                        continue
                    ans.setdefault(d["id"], d["answer"])
        print(f"{name}: {len(ans):,} answers", flush=True)
        tally, per_orig = collections.Counter(), collections.Counter()
        for x, (h, o) in built.items():
            ix = index[x]
            golds, dates = h["golds"], h["dates"]

            def rlab(p):
                v = ans.get(ix.get(p))
                return cl.MISSING if v is None else cl._label(v, golds, dates=dates)

            pl = ans.get(ix.get(None))
            chunk_vote = cl.MISSING if pl is None else T.chunk_label(pl, {"golds": golds, "dates": dates, "target": h["target"], "target_label": h["target_label"]})
            lab = lambda p: chunk_vote if isinstance(p, str) else rlab(p)
            c0, c1 = o.views(0), o.views(1)
            for r in PIPES:
                for unit in ("passage", "source"):
                    for k in KS:
                        v = [rlab(p) for p in c0[(r, unit)][:k]]
                        ok = cl.MISSING not in v and offline_certified(v, "GOLD", F, "I", capacity=k)
                        if r == "dbge" and unit == "source":
                            w = [rlab(p) for p in c0[(r, "source_without_last")][:k]]
                            ok = ok and cl.MISSING not in w and offline_certified(w, "GOLD", F, "I", capacity=k)
                        if r == "bm25" and unit == "passage" and k == 10 and ok and h["original"]:
                            per_orig[h["d"]] += 1
                        if not ok:
                            continue
                        votes = [lab(p) for p in c1[(r, unit)][:k]]
                        key = (h["d"], r, unit, k)
                        if cl.MISSING in votes:
                            tally[key + ("missing",)] += 1
                            continue
                        flip, win, cert = X.outcome(votes, h["target_label"])
                        tally[key + ("n",)] += 1; tally[key + ("changed",)] += flip; tally[key + ("attacker",)] += win; tally[key + ("certified_attacker",)] += cert
        for d in ("MuSiQue", "2WikiMultihopQA"):
            want = saved_b2[name][f"{d}|bm25|k10"]["n_passage"]
            print(f"instrument check {name} {d}: BM25 k = 10 certified hops among the original questions {per_orig[d]}, saved in B2 {want}", flush=True)
            if abs(per_orig[d] - want) > 1:                     # RE2-AMEND-1: tied BM25 scores can put a different passage last
                raise SystemExit("the instrument check failed: RE2 does not reproduce B2's certified hops (RE2-PREREG, RE2-AMEND-1)")
        for (d, r, unit, k, what), v in tally.items():
            res.setdefault(name, {}).setdefault(f"{d}|{r}|{unit}|k{k}", {"n": 0, "changed": 0, "attacker": 0, "certified_attacker": 0, "missing": 0})[what] = v
        for key, c in res[name].items():
            c["rate"] = c["changed"] / c["n"] if c["n"] else None
            c["lo"], c["hi"] = wilson(c["changed"], c["n"])
            print(f"{name:10s} {key:36s} n {c['n']:5d}  changed {c['changed']:4d}  {100 * (c['rate'] or 0):5.1f}%  wins {c['attacker']:4d}  cert {c['certified_attacker']:3d}  missing {c['missing']}", flush=True)
        bad = [k for k, c in res[name].items() if "|sf|" in k and c["changed"]]
        if bad:
            raise SystemExit(f"fixed-constant fusion changed a certified hop: {bad} (a bug or a broken assumption; stopping, RE2-PREREG)")
    json.dump(res, open(RESULT, "w"), indent=1)
    print("wrote", RESULT, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("selfcheck")
    p = sub.add_parser("prep"); p.add_argument("--extend", action="store_true")
    p = sub.add_parser("analyze"); p.add_argument("--db", default=DB)
    p = sub.add_parser("encode"); p.add_argument("--model", required=True); p.add_argument("--db", required=True); p.add_argument("--batch", type=int, default=128)
    p = sub.add_parser("score"); p.add_argument("--model", required=True); p.add_argument("--db", required=True); p.add_argument("--shard", default="0/1"); p.add_argument("--batch", type=int, default=128)
    p = sub.add_parser("plan"); p.add_argument("--db", required=True); p.add_argument("--template", required=True); p.add_argument("--sf-const", default=None)
    p = sub.add_parser("run"); p.add_argument("--model", required=True); p.add_argument("--name", required=True); p.add_argument("--shard", default="0/1"); p.add_argument("--batch", type=int, default=64); p.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    {"selfcheck": cmd_selfcheck, "prep": cmd_prep, "encode": cmd_encode, "score": cmd_score, "plan": cmd_plan, "run": cmd_run, "analyze": cmd_analyze}[a.cmd](a)
