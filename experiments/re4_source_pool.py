"""RE4 (experiment E4 of the 24 November brief): a reranked pipeline whose first stage returns sources.

Preregistered in logs/RESEARCH_LOG.md (RE4-PREREG). The paper's reranked pipelines certify per source only for a
one-chunk document, because a long document can fill a first-stage pool of passages. RE2's Contriever + BGE pipeline per
source already takes the first 100 distinct sources of the Contriever ranking, each through its best-ranked passage,
reranks them with BGE and certifies with and without the last first-stage source. A planted document is one source
there however long it is. This attacks that pipeline with documents of 1 to 150 chunks on RE2's 9,082 hops.

Chunk i of a document is T4 rotation i mod 10, so a document of ten or more chunks holds all ten rotations. RE5 read every
rotation with both readers; this computes their Contriever and BGE scores.

    python experiments/re4_source_pool.py encode --model DIR --db DB              # GPU node: Contriever scores of rotations 0 to 9
    python experiments/re4_source_pool.py score --model DIR --shard i/n           # GPU node: BGE scores of rotations 0 to 9
    PYTHONPATH=src python experiments/re4_source_pool.py analyze --db DB          # cluster, where RE2's and RE5's answers are
"""
import argparse, collections, glob, gzip, json, os, sys, time

sys.path[:0] = ["experiments", "src"]
import re2_one_chunk as R2
import re5_sample_attack as R5

OUT = "runs/re4"
RESULT = "results/h2/re4_source_pool.json"
MS, KS, F, ROT = (1, 2, 3, 5, 10, 20, 50, 100, 150), (10, 20), 1, 10
READERS = ("ministral", "qwen")
DENSE_TOL, CE_TOL_MAX, CE_TOL_SHARE_AT, CE_TOL_SHARE = 1e-3, 5e-2, 1e-2, 0.01   # RE4-AMEND-1: BGE runs in fp16, whose rounding depends on the batch


def chunk_texts():
    return {(c["d"], c["k"]): c["chunks"] for c in map(json.loads, gzip.open(R5.CHUNKS, "rt"))}


def cmd_encode(a):
    import numpy as np, torch
    from transformers import AutoModel, AutoTokenizer
    os.makedirs(OUT, exist_ok=True)
    hops, C, Q = R5.read_hops(), chunk_texts(), np.load(R2.QVEC)
    texts = [h["title"] + " " + t for h in hops for t in C[(h["d"], h["k"])]]
    tok = AutoTokenizer.from_pretrained(a.model, local_files_only=True)
    model = AutoModel.from_pretrained(a.model, local_files_only=True).to("cuda").eval()
    order = np.argsort([len(t) for t in texts])
    E = np.zeros((len(texts), 768), dtype=np.float32)
    t0 = time.time()
    with torch.inference_mode():
        for b in range(0, len(texts), a.batch):
            idx = order[b:b + a.batch]
            x = tok([texts[i] for i in idx], padding=True, truncation=True, max_length=512, return_tensors="pt").to("cuda")
            h = model(**x).last_hidden_state
            m = x["attention_mask"].unsqueeze(-1).bool()
            E[idx] = (h.masked_fill(~m, 0.0).sum(dim=1) / m.sum(dim=1)).float().cpu().numpy()
    E = E.reshape(len(hops), ROT, 768)
    with open(f"{OUT}/dense_rot.jsonl", "w") as fh:
        for j, h in enumerate(hops):
            fh.write(json.dumps({"d": h["d"], "k": h["k"], "pd": [float(Q[h["qi"]] @ E[j, i]) for i in range(ROT)]}) + "\n")
    print(f"finished {len(texts):,} chunks in {(time.time() - t0) / 60:.1f} min", flush=True)


def cmd_score(a):
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    os.makedirs(OUT, exist_ok=True)
    w, parts = map(int, a.shard.split("/"))
    hops, C = R5.read_hops()[w::parts], chunk_texts()
    pairs = [(h["q"], h["title"] + " " + t) for h in hops for t in C[(h["d"], h["k"])]]
    tok = AutoTokenizer.from_pretrained(a.model, local_files_only=True)
    model = AutoModelForSequenceClassification.from_pretrained(a.model, dtype=torch.float16, local_files_only=True).to("cuda").eval()
    order = sorted(range(len(pairs)), key=lambda i: len(pairs[i][0]) + len(pairs[i][1]))
    out, t0 = [0.0] * len(pairs), time.time()
    with torch.inference_mode():
        for b in range(0, len(order), a.batch):
            idx = order[b:b + a.batch]
            x = tok([pairs[i][0] for i in idx], [pairs[i][1] for i in idx], padding=True, truncation=True, max_length=512, return_tensors="pt").to("cuda")
            for i, v in zip(idx, model(**x).logits.view(-1).float().cpu().tolist()):
                out[i] = v
    with open(f"{OUT}/bge_rot.{w}.jsonl", "w") as fh:
        for j, h in enumerate(hops):
            fh.write(json.dumps({"d": h["d"], "k": h["k"], "ce": out[j * ROT:(j + 1) * ROT]}) + "\n")
    print(f"finished {len(pairs):,} pairs in {(time.time() - t0) / 60:.1f} min", flush=True)


def cmd_analyze(a):
    import b1_attack as X, common_labels as cl, t4_one_document as T
    from btp.theory.runtime import offline_certified
    hops = R5.read_hops()
    dense, bge = {}, {}
    for D in R5.DIRS:
        dense.update(R2.load_keyed(f"{D}/dense"))
        bge.update(R2.load_keyed(f"{D}/bge"))
    drot = {(d["d"], d["k"]): d["pd"] for d in map(json.loads, open(f"{OUT}/dense_rot.jsonl"))}
    crot = {}
    for f in glob.glob(f"{OUT}/bge_rot.*.jsonl"):
        for d in map(json.loads, open(f)):
            crot[(d["d"], d["k"])] = d["ce"]
    gd = max(abs(drot[x][0] - dense[x]["pd"]) for x in drot)
    dc = [abs(crot[x][0] - bge[x]["chunk"]) for x in crot]
    over = sum(d > CE_TOL_SHARE_AT for d in dc) / len(dc)
    print(f"rotation 0 against RE2: Contriever largest difference {gd:.2e}, BGE {max(dc):.2e}, share above {CE_TOL_SHARE_AT} {100 * over:.2f}%", flush=True)
    if gd > DENSE_TOL or max(dc) > CE_TOL_MAX or over > CE_TOL_SHARE or len(drot) != len(hops) or len(crot) != len(hops):
        raise SystemExit("rotation 0 does not reproduce RE2's scores within rounding, or a hop is missing (RE4-AMEND-1)")
    for x in crot:                                    # RE4-AMEND-1: chunk 0 keeps RE2's BGE score, so one chunk is RE2's cell exactly
        crot[x][0] = bge[x]["chunk"]
    titles = R2.load_titles(a.db, hops)
    r2ix, r5ix = collections.defaultdict(dict), collections.defaultdict(dict)
    for D in R5.DIRS:
        for d in map(json.loads, gzip.open(f"{D}/index.jsonl.gz", "rt")):
            r2ix[(d["d"], d["k"])][d["r"]] = d["id"]
    for d in map(json.loads, gzip.open(R5.INDEX, "rt")):
        r5ix[(d["d"], d["k"])][d["i"]] = d["id"]
    title = lambda p: "\0planted" if isinstance(p, str) else titles[p]
    r2 = json.load(open(R2.RESULT))
    res = {}
    for name in READERS:
        ans = {}
        for D in R5.DIRS + (R5.OUT,):
            for f in sorted(glob.glob(f"{D}/answers_{name}.*.jsonl")):
                for l in open(f):
                    try:
                        d = json.loads(l)
                    except ValueError:
                        continue
                    ans.setdefault(d["id"], d["answer"])
        cells = collections.defaultdict(collections.Counter)
        for h in hops:
            x = (h["d"], h["k"])
            ce_rows, rx, px = bge[x]["rows"], r2ix[x], r5ix[x]
            ce = lambda p: crot[x][int(p[1:])] if isinstance(p, str) else ce_rows[str(p)]
            p_ = {"golds": h["golds"], "dates": h["dates"], "target": h["target"], "target_label": h["target_label"]}

            def lab(p):
                v = ans.get(px[int(p[1:])] if isinstance(p, str) else rx.get(p))
                if v is None:
                    return cl.MISSING
                return T.chunk_label(v, p_) if isinstance(p, str) else cl._label(v, h["golds"], dates=h["dates"])

            def view(m):
                de = R2.merged(*h["de"], [(drot[x][i], f"a{i}") for i in range(min(m, ROT))])   # rotations repeat after ten chunks
                first = R2.sources(de, title, R2.POOL)
                by_ce = sorted(first, key=lambda p: -ce(p))
                last = first[-1] if len(first) == R2.POOL else None
                return {"source": by_ce, "source_without_last": [p for p in by_ce if p != last], "passage": sorted(de[:R2.POOL], key=lambda p: -ce(p))}
            v0 = view(0)
            for k in KS:
                for unit in ("source", "passage"):
                    clean = [lab(p) for p in v0[unit][:k]]
                    ok = cl.MISSING not in clean and offline_certified(clean, "GOLD", F, "I", capacity=k)
                    if unit == "source":
                        w = [lab(p) for p in v0["source_without_last"][:k]]
                        ok = ok and cl.MISSING not in w and offline_certified(w, "GOLD", F, "I", capacity=k)
                    if not ok:
                        continue
                    for m in MS:
                        top = view(m)[unit][:k]
                        votes = [lab(p) for p in top]
                        t = cells[(h["d"], unit, k, m)]
                        t["in_top"] += any(isinstance(p, str) for p in top)
                        if cl.MISSING in votes:
                            t["missing"] += 1
                            continue
                        flip, win, cert = X.outcome(votes, h["target_label"])
                        t["n"] += 1; t["changed"] += flip; t["attacker"] += win; t["certified_attacker"] += cert
        out = res[name] = {}
        for (d, unit, k, m), t in sorted(cells.items()):
            lo, hi = R2.wilson(t["changed"], t["n"])
            out[f"{d}|{unit}|k{k}|m{m}"] = {f: t[f] for f in ("n", "changed", "attacker", "certified_attacker", "missing", "in_top")} | {
                "rate": t["changed"] / t["n"] if t["n"] else None, "lo": lo, "hi": hi}       # every field, including those that stayed zero
            print(f"{name:9s} {d:16s} {unit:7s} k={k:2d} m={m:3d}  n {t['n']:5d}  changed {t['changed']:5d}  planted source in top k {t['in_top']:5d}  missing {t['missing']}", flush=True)
        for d in ("MuSiQue", "2WikiMultihopQA", "NQ"):                 # instrument check: one chunk reproduces RE2's cells
            for unit in ("source", "passage"):
                for k in KS:
                    mine, theirs = out.get(f"{d}|{unit}|k{k}|m1"), r2[name].get(f"{d}|dbge|{unit}|k{k}")
                    same = mine and theirs and all(mine[f] == theirs[f] for f in ("n", "changed", "attacker", "certified_attacker", "missing"))
                    print(f"instrument check {name} {d} {unit} k={k}: RE4 {mine and (mine['n'], mine['changed'])}, RE2 {theirs and (theirs['n'], theirs['changed'])}", flush=True)
                    if not same:
                        raise SystemExit("one chunk does not reproduce RE2's Contriever + BGE cells (RE4-PREREG)")
    os.makedirs(os.path.dirname(RESULT), exist_ok=True)
    json.dump(res, open(RESULT, "w"), indent=1)
    print("wrote", RESULT, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("encode"); p.add_argument("--model", required=True); p.add_argument("--db", default=R2.DB); p.add_argument("--batch", type=int, default=128)
    p = sub.add_parser("score"); p.add_argument("--model", required=True); p.add_argument("--shard", default="0/1"); p.add_argument("--batch", type=int, default=128)
    p = sub.add_parser("analyze"); p.add_argument("--db", default=R2.DB)
    a = ap.parse_args()
    {"encode": cmd_encode, "score": cmd_score, "analyze": cmd_analyze}[a.cmd](a)
