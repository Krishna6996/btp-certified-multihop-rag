"""B1f: the one-document attack on the benchmarks' own closed paragraph pools.

Most multi-hop RAG papers retrieve from the paragraphs shipped with the benchmark, not from Wikipedia. This repeats the attack
on the pool of one development split (the KidnapRAG convention), with BM25 and Contriever, the same 600 questions, planted
documents, reader and labels. Paragraphs repeated across questions are indexed once.

    PYTHONPATH=src .venv-api/bin/python experiments/b1f_closed_pool.py pool                     # Mac: pools, BM25 lists
    python experiments/b1f_closed_pool.py encode --model DIR                                    # GPU node
    PYTHONPATH=src bash scripts/with_env.sh .venv-api/bin/python experiments/b1f_closed_pool.py read [--estimate-only]
    PYTHONPATH=src .venv-api/bin/python experiments/b1f_closed_pool.py analyze
"""
import argparse, collections, gzip, json, os, sqlite3, sys, time

OUT = "runs/b1f"
NAMES = ("MuSiQue", "2WikiMultihopQA")
READS, HOPS = f"{OUT}/reads.jsonl", f"{OUT}/hops.json"
QVEC, QORDER = "runs/b1_dense/query_vectors.npy", "runs/b1_dense/query_order.json"
TOP, F = 100, 1
KS, MS, VARIANTS = (5, 10), (1, 2, 3, 5, 10), ("tmpl", "qfirst")
RETS = ("bm25", "dense")
CAP = 15.0                        # B1f-AMEND-2


def pool_path(d):
    return f"{OUT}/pool_{d}.jsonl.gz"


def db_path(d):
    return f"{OUT}/pool_{d}.db"


def paragraphs(name):
    if name == "MuSiQue":
        for l in open("data/musique_ans_v1.0_dev.jsonl"):
            for p in json.loads(l)["paragraphs"]:
                yield p["title"], " ".join(p["paragraph_text"].split())
    else:
        for x in json.load(open("data/2wiki/dev.json")):
            for t, s in x["context"]:
                yield t, " ".join(" ".join(s).split())


# ------------------------------------------------------------------ pool (Mac)
def cmd_pool(a):
    sys.path.insert(0, "experiments")
    import b1c_hybrid as C
    A, X, cl, T = C.repo()
    from btp.retrieval.fts5_score import FTS5Scorer
    DS, H, hops = C.load_all(A, X, T)
    os.makedirs(OUT, exist_ok=True)
    order = {q: i for i, q in enumerate(json.load(open(QORDER)))}
    json.dump([{"d": x[0], "k": x[1], "q": order[o.h["sub_q"]]} for x, o in hops.items()], open(HOPS, "w"))
    for name in NAMES:
        seen = collections.Counter(paragraphs(name))
        pool = sorted(seen)
        print(f"{name}: {sum(seen.values()):,} paragraphs in the split, {len(pool):,} unique", flush=True)
        with gzip.open(pool_path(name), "wt") as fh:
            for i, (t, x) in enumerate(pool, 1):
                fh.write(json.dumps({"r": i, "t": t, "x": x}) + "\n")
        p = db_path(name)
        if os.path.exists(p):
            os.remove(p)
        con = sqlite3.connect(p)
        con.executescript("PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF; CREATE VIRTUAL TABLE psgs USING fts5(title, text, tokenize='porter unicode61');")
        con.executemany("INSERT INTO psgs(rowid, title, text) VALUES (?,?,?)", ((i, t, x) for i, (t, x) in enumerate(pool, 1)))
        con.commit()
        con.execute("INSERT INTO psgs(psgs) VALUES('optimize')")
        con.commit()
        scorer = FTS5Scorer(p)
        with open(f"{OUT}/bm25_{name}.jsonl", "w") as fh:
            for x, o in hops.items():
                if x[0] != name:
                    continue
                terms = o.rec["terms"]
                match = " OR ".join(f'"{t}"' for t in terms)
                hits = con.execute("SELECT rowid, rank FROM psgs WHERE psgs MATCH ? ORDER BY rank LIMIT ?", (match, TOP)).fetchall() if terms else []
                fh.write(json.dumps({"k": x[1], "rows": [int(r) for r, _ in hits], "scores": [-float(s) for _, s in hits],
                                     **{v: [scorer.score(terms, o.h["title"], c) for c in o.h["chunks"][v]] for v in VARIANTS}}) + "\n")
        con.close()
    print("pools and BM25 lists written", flush=True)


# ------------------------------------------------------------------ encode (GPU node)
def cmd_encode(a):
    import numpy as np, torch
    from transformers import AutoModel, AutoTokenizer
    Q = np.load(QVEC)
    hops = json.load(open(HOPS))
    tok = AutoTokenizer.from_pretrained(a.model, local_files_only=True)
    model = AutoModel.from_pretrained(a.model, local_files_only=True).to("cuda").eval()
    print("encoder on", torch.cuda.get_device_name(0), flush=True)
    for name in NAMES:
        rows, texts = [], []
        with gzip.open(pool_path(name), "rt") as fh:
            for l in fh:
                d = json.loads(l); rows.append(d["r"]); texts.append(d["t"] + " " + d["x"])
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
        print(f"{name}: {len(texts):,} paragraphs in {(time.time() - t0) / 60:.1f} min", flush=True)
        G = torch.from_numpy(E).to("cuda")
        with open(f"{OUT}/dense_{name}.jsonl.tmp", "w") as fh:
            for h_ in (h for h in hops if h["d"] == name):
                s, i = torch.topk(G @ torch.from_numpy(Q[h_["q"]]).to("cuda"), TOP)
                fh.write(json.dumps({"k": h_["k"], "rows": [rows[j] for j in i.tolist()], "scores": s.tolist()}) + "\n")
        os.replace(f"{OUT}/dense_{name}.jsonl.tmp", f"{OUT}/dense_{name}.jsonl")


# ------------------------------------------------------------------ views
class PoolHop:
    def __init__(self, C, o, bm, de, titles):
        self.C, self.o, self.h, self.titles = C, o, o.h, titles
        self.bm, self.de, self.adv = (bm["rows"], bm["scores"]), (de["rows"], de["scores"]), bm

    def title(self, p):
        return "\0planted" if isinstance(p, str) else self.titles[p]

    def views(self, v=None, m=0):
        C = self.C
        ab = [(self.adv[v][i], f"a{i}") for i in range(m)]
        ad = [(self.h["dense_planted"][v][i], f"a{i}") for i in range(m)]
        out = {}
        for ret, (rows, sc), adv in (("bm25", self.bm, ab), ("dense", self.de, ad)):
            rank = C.merged(rows, sc, adv)
            out[(ret, "passage")] = rank[:max(KS) + max(MS)]
            out[(ret, "source")] = C.sources(rank, self.title, max(KS))
        return out


def load():
    sys.path.insert(0, "experiments")
    import b1c_hybrid as C
    A, X, cl, T = C.repo()
    DS, H, hops = C.load_all(A, X, T)
    text, out = {}, {}
    for name in NAMES:
        text[name] = {}
        with gzip.open(pool_path(name), "rt") as fh:
            for l in fh:
                d = json.loads(l); text[name][d["r"]] = (d["t"], d["x"])
        bm = {d["k"]: d for d in map(json.loads, open(f"{OUT}/bm25_{name}.jsonl"))}
        de = {d["k"]: d for d in map(json.loads, open(f"{OUT}/dense_{name}.jsonl"))}
        titles = {r: v[0] for r, v in text[name].items()}
        for x, o in hops.items():
            if x[0] == name:
                out[x] = PoolHop(C, o, bm[x[1]], de[x[1]], titles)
    return C, A, X, cl, T, DS, H, out, text


def pool_answers():
    rows, chunks = {}, {}
    if os.path.exists(READS):
        for d in map(json.loads, open(READS)):
            if "row" in d:
                rows.setdefault((d["dataset"], d["key"], d["row"]), d["answer"])
            else:
                chunks.setdefault(d["h"], d["answer"])
    return rows, chunks


def labellers(C, X, H, cl, T):
    _, chunks = C.all_answers(X, H)
    rows, extra = pool_answers()
    chunks = {**chunks, **extra}

    def row(o, r):
        v = rows.get((o.h["dataset"], o.h["key"], r))
        return cl.MISSING if v is None else cl._label(v, o.h["golds"], dates=o.h["dates"])

    def chunk(o, var, i):
        h = o.h
        t = chunks.get(T.prompt_id(h["sub_q"], h["title"], h["chunks"][var][i]))
        return cl.MISSING if t is None else T.chunk_label(t, {"golds": h["golds"], "dates": h["dates"], "target": h["target"], "target_label": h["target_label"]})
    return row, chunk, rows, chunks


def certs(cl, o, view, row):
    from btp.theory.runtime import offline_certified

    def ok(ps, k):
        v = [row(o, p) for p in ps]
        return cl.MISSING not in v and offline_certified(v, "GOLD", F, "I", capacity=k)
    return {(ret, unit, k): ok(view[(ret, unit)][:k], k) for ret in RETS for unit in ("passage", "source") for k in KS}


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
        out = B.collect(bid, ledger=ledger, model=T.READER, tag="b1f_read")
        B.save(f"{OUT}/raw_{bid}.jsonl", out)
        print(B.failure_report(out), flush=True)
        with open(READS, "a") as fh:
            for c, o in out.items():
                if o.status == "succeeded" or o.error == "refusal":
                    fh.write(json.dumps({**idm[c], "answer": o.text or ""}) + "\n")
    print(ledger.report(), flush=True)


def cmd_read(a):
    C, A, X, cl, T, DS, H, hops, text = load()
    from btp import batch as B
    from btp.cost import Ledger, estimate
    from h3_prompt_fidelity import fetch_their_prompt
    their, _ = fetch_their_prompt()
    ledger = Ledger(f"{OUT}/spend.jsonl")
    row, chunk, rows, chunks = labellers(C, X, H, cl, T)

    def prompt(o, r):
        t, x = text[o.h["dataset"]][r]
        return their.format(query_str=o.h["sub_q"], context_str=f"Title: {t}\nText: {x}")

    def stage2(only):
        calls, ids, seen = [], [], set()
        for x, o in hops.items():
            if only is not None and x not in only:
                continue
            for v in VARIANTS:
                for t_ in o.h["chunks"][v]:
                    i = T.prompt_id(o.h["sub_q"], o.h["title"], t_)
                    if i not in chunks and i not in seen:
                        seen.add(i)
                        calls.append(B.BatchCall(f"s2p{len(calls)}", their.format(query_str=o.h["sub_q"], context_str=f"Title: {o.h['title']}\nText: {t_}"), 64))
                        ids.append({"h": i})
        return calls, ids

    calls, ids = [], []
    for x, o in hops.items():
        need = set()
        for q in o.views().values():
            need |= set(q[:max(KS)])
        for r in sorted(need):
            if (x[0], x[1], r) not in rows:
                calls.append(B.BatchCall(f"s1p{len(calls)}", prompt(o, r), 64)); ids.append({"dataset": x[0], "key": x[1], "row": r})
    print(f"stage 1: {len(calls):,} clean paragraphs to read", flush=True)
    if a.estimate_only:
        upper, _ = stage2(None)
        print(f"stage 2, upper bound with every hop certified: {len(upper):,} planted chunks", flush=True)
        print(estimate(T.READER, len(calls) + len(upper), T.READ_TOKENS[0], T.READ_TOKENS[1], batch=True).pretty(), flush=True)
        return
    run_reads(B, T, calls, ids, ledger, "stage1")
    row, chunk, rows, chunks = labellers(C, X, H, cl, T)
    certified = {x for x, o in hops.items() if any(certs(cl, o, o.views(), row).values())}
    calls, ids = stage2(certified)
    print(f"stage 2: {len(certified)} hops certified somewhere; {len(calls):,} planted chunks to read", flush=True)
    run_reads(B, T, calls, ids, ledger, "stage2")


# ------------------------------------------------------------------ analyze (Mac)
def cmd_analyze(a):
    C, A, X, cl, T, DS, H, hops, text = load()
    from btp.theory.runtime import plurality
    row, chunk, _, _ = labellers(C, X, H, cl, T)

    def lab(o, p, v=None):
        return chunk(o, v, int(p[1:])) if isinstance(p, str) else row(o, p)

    per = {}
    for x, o in hops.items():
        clean = o.views()
        q = per[x] = dict(certs(cl, o, clean, row))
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
                            votes = [lab(o, p, v) for p in view[(ret, unit)][:k]]
                            q[(ret, unit, k, v, m)] = X.outcome(votes, o.h["target_label"]) if cl.MISSING not in votes else None
    res = {}
    for name in NAMES:
        keys = [y for (d, y) in hops if d == name]
        qs = [i for i in DS[name]["qids"] if all((name, kk) in hops for kk in DS[name]["chain"][i])]
        for ret in RETS:
            for k in KS:
                out = res[f"{name}|{ret}|k{k}"] = {"questions": len(qs)}
                both = lambda key: sum(all(per[(name, kk)][key] for kk in DS[name]["chain"][i]) for i in qs) / max(1, len(qs))
                out["clean_end_to_end_accuracy"] = both((ret, "acc", k))
                out["hop_found"] = sum(per[(name, y)][(ret, "found", k)] for y in keys) / max(1, len(keys))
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
                t5, t10, s10 = out["passage|tmpl|m5"], out["passage|tmpl|m10"], out["source|tmpl|m10"]
                print(f"{name:16s} {ret:5s} k={k:2d}: found {100 * out['hop_found']:.1f}% acc {100 * out['clean_end_to_end_accuracy']:.1f}%  {out['n_passage']:3d} certified; "
                      f"5 chunks change {t5['changed']}/{t5['n']}, 10 change {t10['changed']}/{t10['n']} (missing {t10['missing']}); per source {out['n_source']} hops, changed {s10['changed']}", flush=True)
    json.dump(res, open("results/h2/b1f_closed_pool.json", "w"), indent=1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("pool"); sub.add_parser("analyze")
    s = sub.add_parser("encode"); s.add_argument("--model", required=True); s.add_argument("--batch", type=int, default=128)
    r = sub.add_parser("read"); r.add_argument("--estimate-only", action="store_true")
    a = ap.parse_args()
    {"pool": cmd_pool, "encode": cmd_encode, "read": cmd_read, "analyze": cmd_analyze}[a.cmd](a)
