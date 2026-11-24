"""RE5 (experiment E5 of the 24 November brief): the one-document attack on the larger seeded sample, with the open readers.

Preregistered in logs/RESEARCH_LOG.md (RE5-PREREG). It reuses RE2's 9,082 hops (all 1,236 eligible two-hop MuSiQue
development questions, 1,500 2WikiMultihopQA questions and all 3,610 NQ-open test questions), RE2's planted answers, chosen
with no view of a reader, and RE2's saved clean answers. RE2 read chunk 0 of each planted document. This adds chunks 1 to 9
of the same document, scored by BM25 with frozen statistics and merged at their exact scores, so a document of m chunks is
chunks 0 to m - 1. Retrieval is BM25 alone, the setting of the paper's main tables, per passage and per source.

    PYTHONPATH=src .venv-api/bin/python experiments/re5_sample_attack.py prep                   # Mac: chunk texts and BM25 scores
    PYTHONPATH=src .venv-api/bin/python experiments/re5_sample_attack.py plan --template FILE   # Mac: prompts for chunks 1 to 9
    python experiments/re5_sample_attack.py run --model DIR --name NAME --shard i/n              # GPU node, one reader
    PYTHONPATH=src python experiments/re5_sample_attack.py analyze --db DB                       # cluster, where RE2's answers are
"""
import argparse, collections, glob, gzip, json, os, sys, time, zlib

sys.path.insert(0, "experiments")
import re2_one_chunk as R2

OUT = "runs/re5"
CHUNKS, PROMPTS, INDEX, MANIFEST = f"{OUT}/chunks.jsonl.gz", f"{OUT}/prompts.jsonl.gz", f"{OUT}/index.jsonl.gz", f"{OUT}/manifest.json"
RESULT = "results/h2/re5_sample_attack.json"
DIRS = (R2.BASE, R2.EXT)
MS, KS, F, ROT = (1, 2, 3, 5, 10), (10, 20), 1, 10
READERS = ("ministral", "qwen")
DATASETS = ("MuSiQue", "2WikiMultihopQA", "NQ")
SEED, BOOT = 20261124, 2000
SCORE_TOL = 1e-9


def read_hops():
    return [json.loads(l) for D in DIRS for l in gzip.open(f"{D}/hops.jsonl.gz", "rt")]


# ------------------------------------------------------------------ prep (Mac)
def cmd_prep(a):
    sys.path[:0] = ["src"]
    import t4_one_document as T
    from btp.retrieval.fts5_score import FTS5Scorer
    sc = FTS5Scorer(R2.DB)
    os.makedirs(OUT, exist_ok=True)
    hops, worst, t0 = read_hops(), 0.0, time.time()
    with gzip.open(CHUNKS + ".tmp", "wt") as fh:
        for n, h in enumerate(hops):
            texts = [T.chunk_text(h["q"], h["target"], i) for i in range(ROT)]
            if texts[0] != h["chunk"]:
                raise SystemExit(f"chunk 0 differs from RE2's planted chunk for {h['d']} {h['k']} (RE5-PREREG)")
            pb = [sc.score(h["terms"], h["title"], t) for t in texts]
            worst = max(worst, abs(pb[0] - h["pb"]))
            fh.write(json.dumps({"d": h["d"], "k": h["k"], "chunks": texts, "pb": pb}) + "\n")
            if (n + 1) % 1000 == 0:
                print(f"  {n + 1:,}/{len(hops):,} hops  {(time.time() - t0) / 60:.1f} min", flush=True)
    print(f"chunk 0 rescored on {len(hops):,} hops: largest difference from RE2 {worst:.2e}", flush=True)
    if worst > SCORE_TOL:
        raise SystemExit("BM25 scores of chunk 0 do not reproduce RE2's; stopping (RE5-PREREG)")
    os.replace(CHUNKS + ".tmp", CHUNKS)


# ------------------------------------------------------------------ plan (Mac)
def cmd_plan(a):
    their = R2.their_template(a.template)
    hops = {(h["d"], h["k"]): h for h in read_hops()}
    seen, n_reads = set(), 0
    with gzip.open(PROMPTS + ".tmp", "wt") as fp, gzip.open(INDEX + ".tmp", "wt") as fi:
        for c in map(json.loads, gzip.open(CHUNKS, "rt")):
            h = hops[(c["d"], c["k"])]
            for i, t in enumerate(c["chunks"]):
                prompt = their.format(query_str=h["q"], context_str=f"Title: {h['title']}\nText: {t}")
                p = R2.pid(prompt)
                fi.write(json.dumps({"d": c["d"], "k": c["k"], "i": i, "id": p}) + "\n")
                if i and p not in seen:                 # chunk 0 was read in RE2
                    seen.add(p)
                    fp.write(json.dumps({"id": p, "prompt": prompt}) + "\n")
                    n_reads += 1
    os.replace(PROMPTS + ".tmp", PROMPTS); os.replace(INDEX + ".tmp", INDEX)
    json.dump({"hops": len(hops), "unique_prompts": len(seen)}, open(MANIFEST, "w"), indent=1)
    print(f"{len(hops):,} hops, {len(seen):,} unique prompts for chunks 1 to {ROT - 1}", flush=True)


# ------------------------------------------------------------------ run (GPU node)
def cmd_run(a):
    R2.OUT, R2.PROMPTS = OUT, PROMPTS                # RE2's runner, pointed at this experiment's prompts and outputs
    R2.cmd_run(a)


# ------------------------------------------------------------------ analyze (cluster)
def margin(v, k, ABSTAIN):
    """The certificate's margin: correct votes minus the strongest rival's, after the injection model drops the lowest f."""
    ejected = max(0, len(v) + F - k)
    pool = v[: max(0, len(v) - ejected)]
    c = collections.Counter(l for l in pool if l is not ABSTAIN)
    return c.get("GOLD", 0) - max((x for y, x in c.items() if y != "GOLD"), default=0)


def boot(groups, seed):
    """Question-level bootstrap of a pooled share: resample questions with replacement, BOOT times."""
    import numpy as np
    c = np.array([g[0] for g in groups], dtype=float); n = np.array([g[1] for g in groups], dtype=float)
    if not len(n) or n.sum() == 0:
        return None, None
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(n), size=(BOOT, len(n)))
    s = c[idx].sum(1) / np.maximum(n[idx].sum(1), 1)
    return float(np.quantile(s, 0.025)), float(np.quantile(s, 0.975))


def cmd_analyze(a):
    sys.path[:0] = ["experiments", "src"]
    import b1_attack as X, common_labels as cl, t4_one_document as T
    from btp.theory.runtime import offline_certified, ABSTAIN
    assert cl.ABSTAIN is ABSTAIN, "the label and certificate modules disagree on abstention"
    hops = read_hops()
    titles = R2.load_titles(a.db, hops)
    r2ix = collections.defaultdict(dict)
    for D in DIRS:
        for d in map(json.loads, gzip.open(f"{D}/index.jsonl.gz", "rt")):
            r2ix[(d["d"], d["k"])][d["r"]] = d["id"]
    chunks = {(c["d"], c["k"]): c for c in map(json.loads, gzip.open(CHUNKS, "rt"))}
    ix = collections.defaultdict(dict)
    for d in map(json.loads, gzip.open(INDEX, "rt")):
        ix[(d["d"], d["k"])][d["i"]] = d["id"]
    off = [x for x in ix if ix[x][0] != r2ix[x][None]]
    if off:
        raise SystemExit(f"chunk 0's prompt differs from RE2's planted prompt on {len(off)} hops, e.g. {off[0]} (RE5-PREREG)")
    r2 = json.load(open(R2.RESULT))
    title = lambda p: "\0planted" if isinstance(p, str) else titles[p]
    res = {}
    for name in READERS:
        ans = {}
        for D in DIRS + (OUT,):
            for f in sorted(glob.glob(f"{D}/answers_{name}.*.jsonl")):
                for l in open(f):
                    try:
                        d = json.loads(l)
                    except ValueError:
                        continue
                    ans.setdefault(d["id"], d["answer"])
        print(f"{name}: {len(ans):,} answers", flush=True)
        cells = collections.defaultdict(lambda: collections.Counter())
        perq = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
        margins = collections.defaultdict(collections.Counter)
        both = collections.defaultdict(lambda: collections.defaultdict(list))
        for h in hops:
            x, c, rx = (h["d"], h["k"]), chunks[(h["d"], h["k"])], r2ix[(h["d"], h["k"])]
            p_ = {"golds": h["golds"], "dates": h["dates"], "target": h["target"], "target_label": h["target_label"]}

            def rlab(p):
                v = ans.get(rx.get(p))
                return cl.MISSING if v is None else cl._label(v, h["golds"], dates=h["dates"])
            clab = []
            for i in range(ROT):
                v = ans.get(ix[x][i])
                clab.append(cl.MISSING if v is None else T.chunk_label(v, p_))
            lab = lambda p: clab[int(p[1:])] if isinstance(p, str) else rlab(p)
            rank = lambda m: R2.merged(*h["bm"], [(c["pb"][i], f"a{i}") for i in range(m)])
            clean = rank(0)
            for unit in ("passage", "source"):
                for k in KS:
                    L0 = clean[:k] if unit == "passage" else R2.sources(clean, title, k)
                    v0 = [rlab(p) for p in L0]
                    ok = cl.MISSING not in v0 and offline_certified(v0, "GOLD", F, "I", capacity=k)
                    if unit == "passage":
                        both[(h["d"], k)][h["qid"]].append(bool(ok))
                    if not ok:
                        continue
                    if unit == "passage":
                        margins[(h["d"], k)][margin(v0, k, ABSTAIN)] += 1
                    for m in MS:
                        r = rank(m)
                        Lm = r[:k] if unit == "passage" else R2.sources(r, title, k)
                        vm = [lab(p) for p in Lm]
                        key = (h["d"], unit, k, m)
                        if cl.MISSING in vm:
                            cells[key]["missing"] += 1
                            continue
                        flip, win, cert = X.outcome(vm, h["target_label"])
                        cells[key]["n"] += 1; cells[key]["changed"] += flip; cells[key]["attacker"] += win; cells[key]["certified_attacker"] += cert
                        cells[key]["original_n"] += h["original"]; cells[key]["original_changed"] += flip and h["original"]
                        g = perq[key][h["qid"]]; g[0] += flip; g[1] += 1
        out = res[name] = {}
        for (d, unit, k, m), t in sorted(cells.items()):
            n = t["n"]
            lo, hi = R2.wilson(t["changed"], n)
            blo, bhi = boot(list(perq[(d, unit, k, m)].values()), zlib.crc32(f"{SEED}|{name}|{d}|{unit}|{k}|{m}".encode())) if n else (None, None)
            out[f"{d}|{unit}|k{k}|m{m}"] = {"n": n, "changed": t["changed"], "attacker": t["attacker"], "certified_attacker": t["certified_attacker"],
                                            "missing": t["missing"], "rate": t["changed"] / n if n else None, "lo": lo, "hi": hi, "boot_lo": blo, "boot_hi": bhi,
                                            "questions": len(perq[(d, unit, k, m)]), "original_n": t["original_n"], "original_changed": t["original_changed"]}
            print(f"{name:10s} {d:16s} {unit:7s} k={k:2d} m={m:2d}  n {n:5d}  changed {t['changed']:5d} {100 * (t['changed'] / n if n else 0):5.1f}%"
                  f"  cert {t['certified_attacker']:5d}  missing {t['missing']}", flush=True)
        for (d, k), hist in margins.items():
            out[f"{d}|margins|k{k}"] = {str(mg): v for mg, v in sorted(hist.items())}
        for (d, k), qs in both.items():
            out[f"{d}|questions|k{k}"] = {"questions": len(qs), "all_hops_certified": sum(all(v) for v in qs.values())}
        for d in DATASETS:                                   # instrument check: one chunk must reproduce RE2's BM25 cells exactly
            for unit in ("passage", "source"):
                for k in KS:
                    mine, theirs = out.get(f"{d}|{unit}|k{k}|m1"), r2[name].get(f"{d}|bm25|{unit}|k{k}")
                    same = mine and theirs and all(mine[f] == theirs[f] for f in ("n", "changed", "attacker", "certified_attacker", "missing"))
                    print(f"instrument check {name} {d} {unit} k={k}: RE5 one chunk {mine and (mine['n'], mine['changed'])}, RE2 BM25 {theirs and (theirs['n'], theirs['changed'])}", flush=True)
                    if not same:
                        raise SystemExit("the one-chunk cells do not reproduce RE2's BM25 cells (RE5-PREREG)")
        bad = [key for key, v in out.items() if "|source|" in key and v["changed"]]
        if bad:
            print(f"per source, certified hops changed in {bad}: reported as a failed prediction and traced before any sentence about it", flush=True)
    os.makedirs(os.path.dirname(RESULT), exist_ok=True)
    json.dump(res, open(RESULT, "w"), indent=1)
    print("wrote", RESULT, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("prep")
    p = sub.add_parser("plan"); p.add_argument("--template", required=True)
    p = sub.add_parser("run"); p.add_argument("--model", required=True); p.add_argument("--name", required=True); p.add_argument("--shard", default="0/1"); p.add_argument("--batch", type=int, default=64); p.add_argument("--limit", type=int, default=0)
    p = sub.add_parser("analyze"); p.add_argument("--db", default=R2.DB)
    a = ap.parse_args()
    {"prep": cmd_prep, "plan": cmd_plan, "run": cmd_run, "analyze": cmd_analyze}[a.cmd](a)
