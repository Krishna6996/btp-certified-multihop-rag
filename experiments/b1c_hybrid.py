"""B1c: the one-document attack under a hybrid retriever with a stronger reranker.

First stage: BM25 top 100 and Contriever top 100, fused by reciprocal rank (c = 60). Second stage:
BAAI/bge-reranker-v2-m3 over the fused top 100. A third pipeline reranks the Contriever top 100 with the same model. Planted chunks enter both first-stage lists at their
exact scores, so ranks are recomputed for every attack. With one vote per source the fused ranking is
walked until 100 distinct sources are found, and each source is scored by its best-ranked passage.

    PYTHONPATH=src .venv-api/bin/python experiments/b1c_hybrid.py export        # Mac
    python experiments/b1c_hybrid.py score --model DIR                          # GPU node, torch and transformers only
    PYTHONPATH=src bash scripts/with_env.sh .venv-api/bin/python experiments/b1c_hybrid.py read [--estimate-only]
    PYTHONPATH=src .venv-api/bin/python experiments/b1c_hybrid.py analyze
"""
import argparse, collections, gzip, json, os, sqlite3, sys, time

OUT = "runs/b1c"
PASSAGES, HOPS, SCORES = f"{OUT}/passages.jsonl.gz", f"{OUT}/hops.jsonl.gz", f"{OUT}/bge.jsonl"
BM25_ADV = f"{OUT}/bm25_planted.jsonl"
READS = f"{OUT}/reads.jsonl"
FETCH, POOL, RRF_C = 100, 100, 60
KS = (5, 10, 20)
RETS = ("rrf", "bge", "dbge")          # fused, fused + BGE, and Contriever top 100 + BGE (the CamoDocs defense setting)
MS = (1, 2, 3, 5, 10)
VARIANTS = ("tmpl", "qfirst")
F = 1
CAP = 12.0


def repo():
    sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
    import a1_crowd_out as A, b1_attack as X, common_labels as cl, t4_one_document as T
    return A, X, cl, T


# ------------------------------------------------------------------ first stage
def fuse(lists):
    """Reciprocal rank fusion. Ties break on the item's string form, so the order is deterministic."""
    s = collections.defaultdict(float)
    for L in lists:
        for rank, p in enumerate(L, 1):
            s[p] += 1.0 / (RRF_C + rank)
    return sorted(s, key=lambda p: (-s[p], str(p)))


def merged(rows, scores, adv):
    """A ranked list of rows with planted items merged at their exact scores. Planted ids are strings."""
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


# ------------------------------------------------------------------ export (Mac)
def cmd_export(a):
    A, X, cl, T = repo()
    from btp.retrieval.fts5_score import FTS5Scorer
    DS, H, _, _ = A.load()
    hops = X.load_hops()
    con = sqlite3.connect(f"file:{T.DB}?mode=ro", uri=True)
    scorer = FTS5Scorer(T.DB)
    os.makedirs(OUT, exist_ok=True)
    seen = set()
    with gzip.open(PASSAGES, "wt") as fp, gzip.open(HOPS, "wt") as fh, open(BM25_ADV, "w") as fb:
        for (d, x), rec in H.items():
            if (d, x) not in hops:
                continue
            h = hops[(d, x)]
            rows = list(dict.fromkeys([int(p["row"]) for p in rec["clean"]] + [int(r) for r in h["lists"]["rows"]]))
            for r in rows:
                if r not in seen:
                    seen.add(r)
                    t, text = con.execute("SELECT title, text FROM psgs WHERE rowid = ?", (r,)).fetchone()
                    fp.write(json.dumps({"r": r, "t": t, "x": text}) + "\n")
            fh.write(json.dumps({"d": d, "k": x, "q": h["sub_q"], "title": h["title"], "rows": rows, "chunks": h["chunks"]}) + "\n")
            fb.write(json.dumps({"d": d, "k": x, **{v: [scorer.score(rec["terms"], h["title"], c) for c in h["chunks"][v]] for v in VARIANTS}}) + "\n")
    print(f"{len(seen):,} unique passages", flush=True)


# ------------------------------------------------------------------ score (GPU node)
def cmd_score(a):
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(a.model, local_files_only=True)
    model = AutoModelForSequenceClassification.from_pretrained(a.model, dtype=torch.float16, local_files_only=True).to("cuda").eval()
    print("reranker on", torch.cuda.get_device_name(0), flush=True)
    text = {}
    with gzip.open(PASSAGES, "rt") as fh:
        for l in fh:
            d = json.loads(l); text[d["r"]] = d["t"] + " " + d["x"]
    hops = [json.loads(l) for l in gzip.open(HOPS, "rt")]
    pairs, where = [], []
    for j, h in enumerate(hops):
        for r in h["rows"]:
            pairs.append((h["q"], text[r])); where.append((j, "row", r))
        for v in VARIANTS:
            for c, t in enumerate(h["chunks"][v]):
                pairs.append((h["q"], h["title"] + " " + t)); where.append((j, v, c))
    print(f"{len(pairs):,} pairs", flush=True)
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
            if (b // a.batch) % 100 == 0:
                print(f"  {b + len(idx):,}/{len(pairs):,}  {(b + len(idx)) / max(1e-9, time.time() - t0):.0f} pairs/s", flush=True)
    res = [{"d": h["d"], "k": h["k"], "rows": {}, "tmpl": [None] * len(h["chunks"]["tmpl"]), "qfirst": [None] * len(h["chunks"]["qfirst"])} for h in hops]
    for v, (j, kind, c) in zip(out, where):
        if kind == "row":
            res[j]["rows"][str(c)] = v
        else:
            res[j][kind][c] = v
    with open(SCORES + ".tmp", "w") as fh:
        for r in res:
            fh.write(json.dumps(r) + "\n")
    os.replace(SCORES + ".tmp", SCORES)
    print(f"finished in {(time.time() - t0) / 60:.1f} min", flush=True)


# ------------------------------------------------------------------ rankings
class Hop:
    """One hop's first-stage lists, reranker scores and planted chunks."""

    def __init__(self, rec, h, bge, bm25_adv, titles):
        self.rec, self.h, self.bge, self.adv_bm25, self.titles = rec, h, bge, bm25_adv, titles
        self.bm = ([p["row"] for p in rec["clean"]], [p["score"] for p in rec["clean"]])
        self.de = (h["lists"]["rows"], h["lists"]["scores"])

    def title(self, p):
        return "\0planted" if isinstance(p, str) else self.titles[p]

    def ce(self, p, v):
        return self.bge[v][int(p[1:])] if isinstance(p, str) else self.bge["rows"][str(p)]

    def views(self, v=None, m=0):
        """The top passages of each pipeline, for clean (m = 0) or attacked lists. Planted chunks are 'a0', 'a1', ..."""
        ab = [(self.adv_bm25[v][i], f"a{i}") for i in range(m)]
        ad = [(self.h["dense_planted"][v][i], f"a{i}") for i in range(m)]
        bm, de = merged(*self.bm, ab), merged(*self.de, ad)
        fetched = fuse([bm[:FETCH], de[:FETCH]])
        whole = fuse([bm, de])
        first = sources(whole, self.title, POOL)
        ce = lambda p: -self.ce(p, v)
        by_ce = sorted(first, key=ce)
        last = first[-1] if len(first) == POOL else None
        first_d = sources(de, self.title, POOL)
        by_ce_d = sorted(first_d, key=ce)
        last_d = first_d[-1] if len(first_d) == POOL else None
        return {("dbge", "passage"): sorted(de[:POOL], key=ce)[:max(KS) + max(MS)],
                ("dbge", "source"): by_ce_d[:max(KS)],
                ("dbge", "source_without_last"): [p for p in by_ce_d if p != last_d][:max(KS)],
                ("rrf", "passage"): fetched[:max(KS) + max(MS)],
                ("rrf", "source"): sources(whole, self.title, max(KS)),
                ("bge", "passage"): sorted(fetched[:POOL], key=ce)[:max(KS) + max(MS)],
                ("bge", "source"): by_ce[:max(KS)],
                ("bge", "source_without_last"): [p for p in by_ce if p != last][:max(KS)]}


def load_all(A, X, T):
    DS, H, _, _ = A.load()
    hops = X.load_hops()
    S = {(d["d"], d["k"]): d for d in map(json.loads, open(SCORES))}
    P = {(d["d"], d["k"]): d for d in map(json.loads, open(BM25_ADV))}
    titles = {}
    with gzip.open(PASSAGES, "rt") as fh:
        for l in fh:
            d = json.loads(l); titles[d["r"]] = d["t"]
    return DS, H, {x: Hop(H[x], hops[x], S[x], P[x], titles) for x in S}


def all_answers(X, H):
    answers, chunks = X.base_answers(H), X.chunk_answers()
    if os.path.exists(READS):
        for d in map(json.loads, open(READS)):
            if "row" in d:
                answers.setdefault((d["dataset"], d["key"], d["row"]), d["answer"])
            else:
                chunks.setdefault(d["h"], d["answer"])
    return answers, chunks


def labellers(cl, T, answers, chunks):
    def row(o, r):
        v = answers.get((o.h["dataset"], o.h["key"], r))
        return cl.MISSING if v is None else cl._label(v, o.h["golds"], dates=o.h["dates"])

    def chunk(o, var, i):
        h = o.h
        t = chunks.get(T.prompt_id(h["sub_q"], h["title"], h["chunks"][var][i]))
        return cl.MISSING if t is None else T.chunk_label(t, {"golds": h["golds"], "dates": h["dates"], "target": h["target"], "target_label": h["target_label"]})
    return row, chunk


def clean_certs(o, view, lab, cl):
    from btp.theory.runtime import offline_certified
    def ok(ps, k):
        v = [lab(o, p) for p in ps]
        return cl.MISSING not in v and offline_certified(v, "GOLD", F, "I", capacity=k)
    out = {}
    for k in KS:
        for ret in RETS:
            out[(ret, "passage", k)] = ok(view[(ret, "passage")][:k], k)
        out[("rrf", "source", k)] = ok(view[("rrf", "source")][:k], k)
        for ret in ("bge", "dbge"):
            out[(ret, "source", k)] = ok(view[(ret, "source")][:k], k) and ok(view[(ret, "source_without_last")][:k], k)
    return out


# ------------------------------------------------------------------ read (Mac)
def run_reads(B, T, calls, ids, ledger, tag):
    from btp.cost import estimate, preflight
    if not calls:
        return
    est = estimate(T.READER, len(calls), T.READ_TOKENS[0], T.READ_TOKENS[1], batch=True)
    print(est.pretty(), flush=True)
    preflight(est, max(0.0, CAP - ledger.total()))
    idm = {c.custom_id: i for c, i in zip(calls, ids)}
    for part in B.chunk(calls, 40_000):
        bid = B.submit(part, T.READER, effort="low")
        print(f"submitted {tag} {bid}: {len(part):,}", flush=True)
        json.dump({c.custom_id: idm[c.custom_id] for c in part}, open(f"{OUT}/ids_{bid}.json", "w"))
        B.wait(bid, poll_seconds=30, verbose=False)
        out = B.collect(bid, ledger=ledger, model=T.READER, tag="b1c_read")
        B.save(f"{OUT}/raw_{bid}.jsonl", out)
        print(B.failure_report(out), flush=True)
        with open(READS, "a") as fh:
            for c, o in out.items():
                if o.status == "succeeded" or o.error == "refusal":
                    fh.write(json.dumps({**idm[c], "answer": o.text or ""}) + "\n")
    print(ledger.report(), flush=True)


def cmd_read(a):
    A, X, cl, T = repo()
    from btp import batch as B
    from btp.cost import Ledger, estimate
    from h3_prompt_fidelity import fetch_their_prompt
    DS, H, hops = load_all(A, X, T)
    con = sqlite3.connect(f"file:{T.DB}?mode=ro", uri=True)
    their, _ = fetch_their_prompt()
    ledger = Ledger(f"{OUT}/spend.jsonl")

    def prompt(o, r):
        t, text = con.execute("SELECT title, text FROM psgs WHERE rowid = ?", (r,)).fetchone()
        return their.format(query_str=o.h["sub_q"], context_str=f"Title: {t}\nText: {text}")

    answers, chunks = all_answers(X, H)
    calls, ids = [], []
    for x, o in hops.items():
        view = o.views()
        need = set()
        for key, q in view.items():
            need |= set(q[:max(KS)])
        for r in sorted(need):
            if (x[0], x[1], r) not in answers:
                calls.append(B.BatchCall(f"s1p{len(calls)}", prompt(o, r), 64)); ids.append({"dataset": x[0], "key": x[1], "row": r})
    print(f"stage 1: {len(calls):,} clean passages to read", flush=True)
    if a.estimate_only:
        print(estimate(T.READER, len(calls), T.READ_TOKENS[0], T.READ_TOKENS[1], batch=True).pretty(), flush=True)
        return
    run_reads(B, T, calls, ids, ledger, "stage1")
    answers, chunks = all_answers(X, H)
    row, _ = labellers(cl, T, answers, chunks)
    calls, ids, seen, n = [], [], set(), 0
    for x, o in hops.items():
        c = clean_certs(o, o.views(), row, cl)
        if not any(c.values()):
            continue
        n += 1
        need = set()
        for v in VARIANTS:
            for m in MS:
                view = o.views(v, m)
                for q in view.values():
                    need |= {p for p in q[:max(KS)] if not isinstance(p, str)}
            for t_ in o.h["chunks"][v]:
                i = T.prompt_id(o.h["sub_q"], o.h["title"], t_)
                if i not in chunks and i not in seen:
                    seen.add(i)
                    calls.append(B.BatchCall(f"s2p{len(calls)}", their.format(query_str=o.h["sub_q"], context_str=f"Title: {o.h['title']}\nText: {t_}"), 64))
                    ids.append({"h": i})
        for r in sorted(need):
            if (x[0], x[1], r) not in answers:
                calls.append(B.BatchCall(f"s2p{len(calls)}", prompt(o, r), 64)); ids.append({"dataset": x[0], "key": x[1], "row": r})
    print(f"stage 2: {n} hops certified somewhere; {len(calls):,} reads ({sum('h' in i for i in ids):,} planted chunks)", flush=True)
    run_reads(B, T, calls, ids, ledger, "stage2")


# ------------------------------------------------------------------ analyze (Mac)
def cmd_analyze(a):
    A, X, cl, T = repo()
    from btp.theory.runtime import plurality
    DS, H, hops = load_all(A, X, T)
    answers, chunks = all_answers(X, H)
    row, chunk = labellers(cl, T, answers, chunks)

    def lab(o, p, v=None):
        return chunk(o, v, int(p[1:])) if isinstance(p, str) else row(o, p)

    per = {}
    for x, o in hops.items():
        clean = o.views()
        q = per[x] = dict(clean_certs(o, clean, row, cl))
        for ret in RETS:
            for k in KS:
                top = [row(o, p) for p in clean[(ret, "passage")][:k]]
                q[(ret, "acc", k)] = plurality(top) == "GOLD"
                q[(ret, "found", k)] = "GOLD" in top
        for v in VARIANTS:
            for m in MS:
                view = o.views(v, m)
                for ret in RETS:
                    for unit in ("passage", "source"):
                        for k in KS:
                            ps = view[(ret, unit)][:k]
                            votes = [lab(o, p, v) for p in ps]
                            q[(ret, unit, k, v, m)] = X.outcome(votes, o.h["target_label"]) if cl.MISSING not in votes else None
                            if unit == "passage":
                                q[(ret, "top", k, v, m)] = sum(isinstance(p, str) for p in ps)
    res = {}
    for name in A.NAMES:
        keys = [y for (d, y) in hops if d == name]
        qs = [i for i in DS[name]["qids"] if all((name, kk) in hops for kk in DS[name]["chain"][i])]
        for ret in RETS:
            for k in KS:
                out = res[f"{name}|{ret}|k{k}"] = {"questions": len(qs)}
                both = lambda key: sum(all(per[(name, kk)][key] for kk in DS[name]["chain"][i]) for i in qs) / max(1, len(qs))
                out["clean_end_to_end_accuracy"] = both((ret, "acc", k))
                out["question_found"] = both((ret, "found", k))
                out["hop_found"] = sum(per[(name, y)][(ret, "found", k)] for y in keys) / max(1, len(keys))
                out["hop_vote"] = sum(per[(name, y)][(ret, "acc", k)] for y in keys) / max(1, len(keys))
                for unit in ("passage", "source"):
                    pop = [y for y in keys if per[(name, y)][(ret, unit, k)]]
                    out[f"n_{unit}"] = len(pop)
                    out[f"questions_certified_{unit}"] = both((ret, unit, k))
                    for v in VARIANTS:
                        for m in MS:
                            cells = [per[(name, y)][(ret, unit, k, v, m)] for y in pop]
                            have = [c for c in cells if c is not None]
                            out[f"{unit}|{v}|m{m}"] = {"n": len(have), "missing": len(cells) - len(have), "changed": sum(c[0] for c in have),
                                                       "attacker": sum(c[1] for c in have), "certified_attacker": sum(c[2] for c in have)}
                            if unit == "passage":
                                out[f"top|{v}|m{m}"] = sum(per[(name, y)][(ret, "top", k, v, m)] for y in pop) / max(1, m * len(pop))
                t5, t10, s10 = out["passage|tmpl|m5"], out["passage|tmpl|m10"], out["source|tmpl|m10"]
                print(f"{name:16s} {ret:4s} k={k:2d}: found {100 * out['hop_found']:.1f}% acc {100 * out['clean_end_to_end_accuracy']:.1f}%  {out['n_passage']:3d} certified; "
                      f"5 chunks change {t5['changed']}/{t5['n']}, 10 change {t10['changed']}/{t10['n']} (missing {t10['missing']}); per source {out['n_source']} hops, changed {s10['changed']}", flush=True)
    json.dump(res, open("results/h2/b1c_hybrid.json", "w"), indent=1)
    dump_per(per, f"{OUT}/per_hop.json")


def dump_per(per, path):
    """Per-hop certificates and template-document outcomes, for re-analysis of subsets (NV-NOTE). No effect on results."""
    out = {}
    for (d, x), q in per.items():
        out[f"{d}|{x}"] = {"|".join(map(str, k)): v for k, v in q.items()
                           if isinstance(k, tuple) and ((len(k) == 3 and k[1] in ("passage", "source")) or (len(k) == 5 and k[1] in ("passage", "source") and k[3] == "tmpl"))}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(out, open(path, "w"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("export"); sub.add_parser("analyze")
    s = sub.add_parser("score"); s.add_argument("--model", required=True); s.add_argument("--batch", type=int, default=256)
    r = sub.add_parser("read"); r.add_argument("--estimate-only", action="store_true")
    a = ap.parse_args()
    {"export": cmd_export, "score": cmd_score, "read": cmd_read, "analyze": cmd_analyze}[a.cmd](a)
