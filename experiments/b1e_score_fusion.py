"""B1e: score fusion that keeps clean passages in order.

Preregistered in logs/RESEARCH_LOG.md (B1e-PREREG). Rank fusion breaks the condition Theorem 1 needs, because a planted
chunk shifts ranks and clean passages can swap. Here every candidate gets both a BM25 and a Contriever score, and the two
are added after scaling by constants fixed once from clean data, so a clean passage's score cannot depend on what was
planted. Per-query min-max scaling, common in production hybrid search, is the contrast: its scale depends on the list.

    PYTHONPATH=src .venv-api/bin/python experiments/b1e_score_fusion.py export        # Mac
    python experiments/b1e_score_fusion.py encode --model DIR                         # GPU node, torch and transformers only
    PYTHONPATH=src bash scripts/with_env.sh .venv-api/bin/python experiments/b1e_score_fusion.py read [--estimate-only]
    PYTHONPATH=src .venv-api/bin/python experiments/b1e_score_fusion.py analyze
"""
import argparse, collections, gzip, json, os, random, sqlite3, sys, time

OUT = "runs/b1e"
BM25_EXTRA, DENSE_EXTRA, JOB, CHECK = f"{OUT}/bm25_extra.jsonl", f"{OUT}/dense_extra.jsonl", f"{OUT}/encode_input.json.gz", f"{OUT}/encode_check.json"
CONST, READS = f"{OUT}/constants.json", f"{OUT}/reads.jsonl"
QVEC, QORDER = "runs/b1_dense/query_vectors.npy", "runs/b1_dense/query_order.json"
FETCH, POOL, F = 100, 100, 1
KS, MS, VARIANTS = (5, 10, 20), (1, 2, 3, 5, 10), ("tmpl", "qfirst")
RETS = ("sf", "sf_bge", "mm")          # fixed fusion, fixed fusion + BGE, per-query min-max
CAP = 4.0
SEED, N_CHECK = 20261123, 2000
BM25_TOL, DENSE_TOL = 1e-6, 0.01


# ------------------------------------------------------------------ export (Mac)
def cmd_export(a):
    sys.path.insert(0, "experiments")
    import b1c_hybrid as C
    A, X, cl, T = C.repo()
    from btp.retrieval.fts5_score import FTS5Scorer
    DS, H, hops = C.load_all(A, X, T)
    text = {}
    with gzip.open(C.PASSAGES, "rt") as fh:
        for l in fh:
            d = json.loads(l); text[d["r"]] = (d["t"], d["x"])
    sc = FTS5Scorer(T.DB)
    rng = random.Random(SEED)
    os.makedirs(OUT, exist_ok=True)

    pairs = [(x, r, s) for x, o in hops.items() for r, s in zip(*o.bm)]
    worst = 0.0
    for x, r, s in rng.sample(pairs, N_CHECK):
        worst = max(worst, abs(sc.score(hops[x].rec["terms"], *text[r]) - s))
    print(f"BM25 rescoring on {N_CHECK:,} saved scores: largest difference {worst:.2e}", flush=True)
    if worst > BM25_TOL:
        raise SystemExit("BM25 rescoring does not reproduce the saved scores; stopping (B1e-PREREG)")

    t0, n = time.time(), 0
    with open(BM25_EXTRA + ".tmp", "w") as fh:
        for x, o in hops.items():
            terms = o.rec["terms"]
            extra = {str(r): sc.score(terms, *text[r]) for r in set(o.de[0]) - set(o.bm[0])}
            n += len(extra)
            fh.write(json.dumps({"d": x[0], "k": x[1], "rows": extra}) + "\n")
    os.replace(BM25_EXTRA + ".tmp", BM25_EXTRA)
    print(f"{n:,} BM25 scores for Contriever-only rows in {(time.time() - t0) / 60:.1f} min", flush=True)

    order = {q: i for i, q in enumerate(json.load(open(QORDER)))}
    dense_pairs = [(x, r, s) for x, o in hops.items() for r, s in zip(*o.de)]
    checks = collections.defaultdict(list)
    for x, r, s in rng.sample(dense_pairs, N_CHECK):
        checks[x].append([r, s])
    rows, job = set(), []
    for x, o in hops.items():
        need = sorted(set(o.bm[0]) - set(o.de[0]))
        rows |= set(need) | {r for r, _ in checks[x]}
        job.append({"d": x[0], "k": x[1], "q": order[o.h["sub_q"]], "need": need, "check": checks[x]})
    rows = sorted(rows)
    with gzip.open(JOB, "wt") as fh:
        json.dump({"rows": rows, "texts": [text[r][0] + " " + text[r][1] for r in rows], "hops": job}, fh)
    print(f"{len(rows):,} passages to encode for {len(job):,} hops", flush=True)


# ------------------------------------------------------------------ encode (GPU node)
def cmd_encode(a):
    import numpy as np, torch
    from transformers import AutoModel, AutoTokenizer
    job = json.load(gzip.open(JOB, "rt"))
    Q = np.load(QVEC)
    tok = AutoTokenizer.from_pretrained(a.model, local_files_only=True)
    model = AutoModel.from_pretrained(a.model, local_files_only=True).to("cuda").eval()
    print("encoder on", torch.cuda.get_device_name(0), next(model.parameters()).dtype, flush=True)
    texts = job["texts"]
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
            if (b // a.batch) % 100 == 0:
                print(f"  {b + len(idx):,}/{len(texts):,}  {(b + len(idx)) / max(1e-9, time.time() - t0):.0f} passages/s", flush=True)
    pos = {r: i for i, r in enumerate(job["rows"])}
    diffs = [abs(float(Q[h["q"]] @ E[pos[r]]) - s) for h in job["hops"] for r, s in h["check"]]
    rep = {"pairs": len(diffs), "largest_difference": max(diffs), "share_within_tolerance": sum(d <= DENSE_TOL for d in diffs) / len(diffs), "tolerance": DENSE_TOL}
    json.dump(rep, open(CHECK, "w"), indent=1)
    print("check against saved Contriever scores:", rep, flush=True)
    if rep["share_within_tolerance"] < 0.99:
        raise SystemExit("re-encoded passages do not reproduce the saved scores; stopping (B1e-PREREG)")
    with open(DENSE_EXTRA + ".tmp", "w") as fh:
        for h in job["hops"]:
            q = Q[h["q"]]
            fh.write(json.dumps({"d": h["d"], "k": h["k"], "rows": {str(r): float(q @ E[pos[r]]) for r in h["need"]}}) + "\n")
    os.replace(DENSE_EXTRA + ".tmp", DENSE_EXTRA)
    print(f"finished in {(time.time() - t0) / 60:.1f} min", flush=True)


# ------------------------------------------------------------------ rankings
def constants(hops, bx, dx):
    """The four scaling constants, computed once from every clean candidate and then frozen on disk."""
    if os.path.exists(CONST):
        return json.load(open(CONST))
    bs, ds = [], []
    for x, o in hops.items():
        bs += list(o.bm[1]) + list(bx[x].values())
        ds += list(o.de[1]) + list(dx[x].values())

    def ms(v):
        m = sum(v) / len(v)
        return m, (sum((y - m) ** 2 for y in v) / len(v)) ** 0.5
    (mb, sb), (md, sd) = ms(bs), ms(ds)
    out = {"mu_b": mb, "sd_b": sb, "mu_d": md, "sd_d": sd, "pairs": len(bs)}
    json.dump(out, open(CONST, "w"), indent=1)
    return out


class Fused:
    """One hop with both scores for every candidate."""

    def __init__(self, C, o, bx, dx, const):
        self.C, self.o = C, o
        self.b = dict(zip(o.bm[0], o.bm[1]))
        self.b.update({int(r): s for r, s in bx.items()})
        self.d = dict(zip(o.de[0], o.de[1]))
        self.d.update({int(r): s for r, s in dx.items()})
        self.c = (const["mu_b"], const["sd_b"], const["mu_d"], const["sd_d"])
        self.F = {r: self.fuse(self.b[r], self.d[r]) for r in self.b}

    def fuse(self, b, d):
        mb, sb, md, sd = self.c
        return (b - mb) / sb + (d - md) / sd

    def views(self, v=None, m=0):
        C, o = self.C, self.o
        ab = [(o.adv_bm25[v][i], f"a{i}") for i in range(m)]
        ad = [(o.h["dense_planted"][v][i], f"a{i}") for i in range(m)]
        bm, de = C.merged(*o.bm, ab), C.merged(*o.de, ad)
        planted = {ab[i][1]: self.fuse(ab[i][0], ad[i][0]) for i in range(m)}
        pb, pd = {p: s for s, p in ab}, {p: s for s, p in ad}
        rank = lambda items: sorted(items, key=lambda p: (-(planted[p] if isinstance(p, str) else self.F[p]), str(p)))
        fetched, whole = rank(set(bm[:FETCH]) | set(de[:FETCH])), rank(set(bm) | set(de))
        first = C.sources(whole, o.title, POOL)
        ce = lambda p: -o.ce(p, v)
        by_ce = sorted(first, key=ce)
        last = first[-1] if len(first) == POOL else None

        def scale(L, raw):
            vals = [raw(p) for p in L]
            lo, hi = min(vals), max(vals)
            w = (hi - lo) or 1.0
            return {p: (raw(p) - lo) / w for p in L}

        def minmax(bl, dl):
            Bn = scale(bl, lambda p: pb[p] if isinstance(p, str) else self.b[p])
            Dn = scale(dl, lambda p: pd[p] if isinstance(p, str) else self.d[p])
            return sorted(set(Bn) | set(Dn), key=lambda p: (-(Bn.get(p, 0.0) + Dn.get(p, 0.0)), str(p)))

        return {("sf", "passage"): fetched[:max(KS) + max(MS)],
                ("sf", "source"): C.sources(whole, o.title, max(KS)),
                ("sf_bge", "passage"): sorted(fetched[:POOL], key=ce)[:max(KS) + max(MS)],
                ("sf_bge", "source"): by_ce[:max(KS)],
                ("sf_bge", "source_without_last"): [p for p in by_ce if p != last][:max(KS)],
                ("mm", "passage"): minmax(bm[:FETCH], de[:FETCH])[:max(KS) + max(MS)],
                ("mm", "source"): C.sources(minmax(bm, de), o.title, max(KS))}


def load():
    sys.path.insert(0, "experiments")
    import b1c_hybrid as C
    A, X, cl, T = C.repo()
    DS, H, hops = C.load_all(A, X, T)
    bx = {(d["d"], d["k"]): d["rows"] for d in map(json.loads, open(BM25_EXTRA))}
    dx = {(d["d"], d["k"]): d["rows"] for d in map(json.loads, open(DENSE_EXTRA))}
    const = constants(hops, bx, dx)
    return C, A, X, cl, T, DS, H, {x: Fused(C, o, bx[x], dx[x], const) for x, o in hops.items()}


def all_answers(C, X, H):
    answers, chunks = C.all_answers(X, H)
    if os.path.exists(READS):
        for d in map(json.loads, open(READS)):
            if "row" in d:
                answers.setdefault((d["dataset"], d["key"], d["row"]), d["answer"])
            else:
                chunks.setdefault(d["h"], d["answer"])
    return answers, chunks


def certs(cl, o, view, lab):
    from btp.theory.runtime import offline_certified

    def ok(ps, k):
        v = [lab(o, p) for p in ps]
        return cl.MISSING not in v and offline_certified(v, "GOLD", F, "I", capacity=k)
    out = {}
    for k in KS:
        for ret in RETS:
            out[(ret, "passage", k)] = ok(view[(ret, "passage")][:k], k)
        for ret in ("sf", "mm"):
            out[(ret, "source", k)] = ok(view[(ret, "source")][:k], k)
        out[("sf_bge", "source", k)] = ok(view[("sf_bge", "source")][:k], k) and ok(view[("sf_bge", "source_without_last")][:k], k)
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
        out = B.collect(bid, ledger=ledger, model=T.READER, tag="b1e_read")
        B.save(f"{OUT}/raw_{bid}.jsonl", out)
        print(B.failure_report(out), flush=True)
        with open(READS, "a") as fh:
            for c, o in out.items():
                if o.status == "succeeded" or o.error == "refusal":
                    fh.write(json.dumps({**idm[c], "answer": o.text or ""}) + "\n")
    print(ledger.report(), flush=True)


def cmd_read(a):
    C, A, X, cl, T, DS, H, hops = load()
    from btp import batch as B
    from btp.cost import Ledger, estimate
    from h3_prompt_fidelity import fetch_their_prompt
    con = sqlite3.connect(f"file:{T.DB}?mode=ro", uri=True)
    their, _ = fetch_their_prompt()
    ledger = Ledger(f"{OUT}/spend.jsonl")

    def prompt(o, r):
        t, text = con.execute("SELECT title, text FROM psgs WHERE rowid = ?", (r,)).fetchone()
        return their.format(query_str=o.h["sub_q"], context_str=f"Title: {t}\nText: {text}")

    def stage2(only, answers, chunks):
        calls, ids, seen = [], [], set()
        for x, f in hops.items():
            if only is not None and x not in only:
                continue
            o, need = f.o, set()
            for v in VARIANTS:
                for m in MS:
                    for q in f.views(v, m).values():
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
        return calls, ids

    answers, chunks = all_answers(C, X, H)
    calls, ids = [], []
    for x, f in hops.items():
        need = set()
        for q in f.views().values():
            need |= set(q[:max(KS)])
        for r in sorted(need):
            if (x[0], x[1], r) not in answers:
                calls.append(B.BatchCall(f"s1p{len(calls)}", prompt(f.o, r), 64)); ids.append({"dataset": x[0], "key": x[1], "row": r})
    print(f"stage 1: {len(calls):,} clean passages to read", flush=True)
    if a.estimate_only:
        upper, _ = stage2(None, answers, chunks)
        print(f"stage 2, upper bound with every hop certified: {len(upper):,} reads", flush=True)
        print(estimate(T.READER, len(calls) + len(upper), T.READ_TOKENS[0], T.READ_TOKENS[1], batch=True).pretty(), flush=True)
        return
    run_reads(B, T, calls, ids, ledger, "stage1")
    answers, chunks = all_answers(C, X, H)
    row, _ = C.labellers(cl, T, answers, chunks)
    certified = {x for x, f in hops.items() if any(certs(cl, f.o, f.views(), row).values())}
    calls, ids = stage2(certified, answers, chunks)
    print(f"stage 2: {len(certified)} hops certified somewhere; {len(calls):,} reads ({sum('h' in i for i in ids):,} planted chunks)", flush=True)
    run_reads(B, T, calls, ids, ledger, "stage2")


# ------------------------------------------------------------------ analyze (Mac)
def cmd_analyze(a):
    C, A, X, cl, T, DS, H, hops = load()
    from btp.theory.runtime import plurality
    answers, chunks = all_answers(C, X, H)
    row, chunk = C.labellers(cl, T, answers, chunks)

    def lab(o, p, v=None):
        return chunk(o, v, int(p[1:])) if isinstance(p, str) else row(o, p)

    per, moved = {}, collections.Counter()
    for x, f in hops.items():
        o = f.o
        clean = f.views()
        q = per[x] = dict(certs(cl, o, clean, row))
        for ret in RETS:
            for k in KS:
                top = [row(o, p) for p in clean[(ret, "passage")][:k]]
                q[(ret, "acc", k)] = plurality(top) == "GOLD"
                q[(ret, "found", k)] = "GOLD" in top
        for v in VARIANTS:
            for m in MS:
                view = f.views(v, m)
                cp = [p for p in view[("sf", "source")] if not isinstance(p, str)]
                assert cp == clean[("sf", "source")][:len(cp)], f"fixed fusion moved a clean source: {x} {v} {m}"
                for ret in RETS:
                    for unit in ("passage", "source"):
                        for k in KS:
                            ps = view[(ret, unit)][:k]
                            votes = [lab(o, p, v) for p in ps]
                            q[(ret, unit, k, v, m)] = X.outcome(votes, o.h["target_label"]) if cl.MISSING not in votes else None
                            if unit == "passage":
                                q[(ret, "top", k, v, m)] = sum(isinstance(p, str) for p in ps)
        five = f.views("tmpl", 5)
        for ret in ("sf", "mm"):
            for k in KS:
                if q[(ret, "source", k)]:
                    c0 = clean[(ret, "source")][:k]
                    cp = [p for p in five[(ret, "source")][:k] if not isinstance(p, str)]
                    moved[(x[0], ret, k, "certified")] += 1
                    moved[(x[0], ret, k, "moved")] += cp != c0[:len(cp)]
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
                if ret in ("sf", "mm"):
                    out["order_moved_at_5_chunks"] = {"certified": moved[(name, ret, k, "certified")], "moved": moved[(name, ret, k, "moved")]}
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
                mv = out.get("order_moved_at_5_chunks")
                print(f"{name:16s} {ret:6s} k={k:2d}: found {100 * out['hop_found']:.1f}% acc {100 * out['clean_end_to_end_accuracy']:.1f}%  {out['n_passage']:3d} certified; "
                      f"5 chunks change {t5['changed']}/{t5['n']}, 10 change {t10['changed']}/{t10['n']} (missing {t10['missing']}); per source {out['n_source']} hops, changed {s10['changed']}"
                      + (f"; order moved {mv['moved']}/{mv['certified']}" if mv else ""), flush=True)
    json.dump(res, open("results/h2/b1e_fusion.json", "w"), indent=1)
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
    s = sub.add_parser("encode"); s.add_argument("--model", required=True); s.add_argument("--batch", type=int, default=128)
    r = sub.add_parser("read"); r.add_argument("--estimate-only", action="store_true")
    a = ap.parse_args()
    {"export": cmd_export, "encode": cmd_encode, "read": cmd_read, "analyze": cmd_analyze}[a.cmd](a)
