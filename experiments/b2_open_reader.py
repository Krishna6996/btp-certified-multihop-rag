"""B2: the one-document attack with open-weight readers.

Preregistered in logs/RESEARCH_LOG.md (B2-PREREG). Every reader gets the same RobustRAG prompt,
the same passages, the same three rankings and the same planted documents as the Claude reader.
Each exact prompt is answered once, so all depths and retrievers share the same answers.

    PYTHONPATH=src .venv-api/bin/python experiments/b2_open_reader.py export          # Mac
    python experiments/b2_open_reader.py run --model DIR --name NAME --shard 0/2      # GPU node
    PYTHONPATH=src .venv-api/bin/python experiments/b2_open_reader.py analyze --name NAME
    PYTHONPATH=src .venv-api/bin/python experiments/b2_open_reader.py analyze --name claude   # checks the scorer

The `run` step imports only torch and transformers, because it runs on the cluster.
"""
import argparse, glob, gzip, hashlib, json, os, re, sqlite3, sys, time

OUT = "runs/b2_open"
PROMPTS, ROW_INDEX, CHUNK_INDEX = f"{OUT}/prompts.jsonl.gz", f"{OUT}/row_index.jsonl.gz", f"{OUT}/chunk_index.jsonl.gz"
BM25_KS = (10, 20, 50)
MS = (1, 2, 3, 5, 10)
MAX_NEW_TOKENS = 64
MAX_INPUT_TOKENS = 3072


def pid(prompt):
    return hashlib.sha256(prompt.encode()).hexdigest()[:24]


# ------------------------------------------------------------------ export (Mac)
def repo_imports():
    sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
    import a1_crowd_out as A, b1_attack as X, common_labels as cl, t4_one_document as T
    return A, X, cl, T


def cmd_export(a):
    A, X, cl, T = repo_imports()
    from h3_prompt_fidelity import fetch_their_prompt
    their, sha = fetch_their_prompt()
    DS, H, plans, _ = A.load()
    hops, deep = X.load_hops(), A.deep()
    con = sqlite3.connect(f"file:{T.DB}?mode=ro", uri=True)
    cache = {}

    def passage(r):
        if r not in cache:
            cache[r] = con.execute("SELECT title, text FROM psgs WHERE rowid = ?", (r,)).fetchone()
        return cache[r]

    os.makedirs(OUT, exist_ok=True)
    seen, nrow, nchunk = set(), 0, 0
    with gzip.open(PROMPTS, "wt") as fp, gzip.open(ROW_INDEX, "wt") as ri, gzip.open(CHUNK_INDEX, "wt") as ci:
        def add(prompt):
            i = pid(prompt)
            if i not in seen:
                seen.add(i)
                fp.write(json.dumps({"id": i, "prompt": prompt}) + "\n")
            return i

        for (d, x), rec in H.items():
            h = hops[(d, x)]
            rows = {p["row"] for p in rec["clean"]} | {s["row"] for s in deep.get((d, x), {}).get("new", [])}
            rows |= X.stage1_rows(h, lambda r: passage(r)[0]) | X.stage2_rows(h)
            for r in sorted(rows):
                t, text = passage(r)
                i = add(their.format(query_str=rec["sub_q"], context_str=f"Title: {t}\nText: {text}"))
                ri.write(json.dumps({"d": d, "k": x, "r": r, "id": i}) + "\n"); nrow += 1
            for v in X.VARIANTS:
                for n, c in enumerate(h["chunks"][v]):
                    i = add(their.format(query_str=rec["sub_q"], context_str=f"Title: {h['title']}\nText: {c}"))
                    ci.write(json.dumps({"d": d, "k": x, "v": v, "i": n, "h": T.prompt_id(rec["sub_q"], h["title"], c), "id": i}) + "\n"); nchunk += 1
    json.dump({"unique_prompts": len(seen), "passage_reads": nrow, "chunk_reads": nchunk, "robustrag_prompt_sha256": sha}, open(f"{OUT}/manifest.json", "w"), indent=1)
    print(f"{len(seen):,} unique prompts ({nrow:,} passage reads, {nchunk:,} planted chunk reads)", flush=True)


# ------------------------------------------------------------------ run (GPU node)
def encode(tok, p):
    """Token ids for one prompt, straight from the messages. Rendering to text first is wrong for Mistral:
    its tokenizer reads "<s>" and "[INST]" in plain text as ordinary words, so the model never sees its control tokens."""
    msgs = [{"role": "user", "content": p}]
    if "default_system_message" in (getattr(tok, "chat_template", None) or ""):   # an empty system turn stops the template adding the vendor's own instructions
        msgs = [{"role": "system", "content": ""}] + msgs
    try:
        x = tok.apply_chat_template(msgs, tokenize=True, add_generation_prompt=True, enable_thinking=False)
    except TypeError:
        x = tok.apply_chat_template(msgs, tokenize=True, add_generation_prompt=True)
    return list(x["input_ids"] if hasattr(x, "keys") else x)


def cmd_run(a):
    import torch
    from transformers import AutoConfig, AutoModelForCausalLM, AutoModelForImageTextToText, AutoTokenizer
    shard, shards = map(int, a.shard.split("/"))
    dst = f"{OUT}/answers_{a.name}.{shard}.jsonl"
    done = set()
    if os.path.exists(dst):
        for l in open(dst):
            try:
                done.add(json.loads(l)["id"])
            except ValueError:
                pass
    rows = []
    with gzip.open(PROMPTS, "rt") as fh:
        for n, l in enumerate(fh):
            if n % shards == shard:
                d = json.loads(l)
                if d["id"] not in done:
                    rows.append(d)
    if a.limit:
        rows = rows[:a.limit]
    print(f"shard {shard}/{shards}: {len(done):,} done, {len(rows):,} to run", flush=True)
    tok = AutoTokenizer.from_pretrained(a.model, local_files_only=True)
    tok.padding_side = "left"
    if tok.pad_token_id is None:
        tok.pad_token = tok.eos_token
    cfg = AutoConfig.from_pretrained(a.model, local_files_only=True)
    cls = AutoModelForImageTextToText if "ForConditionalGeneration" in cfg.architectures[0] else AutoModelForCausalLM
    model = cls.from_pretrained(a.model, dtype=torch.bfloat16, local_files_only=True).to("cuda").eval()
    print("model", cfg.architectures[0], "on", torch.cuda.get_device_name(0), flush=True)
    for r in rows:
        r["ids"] = encode(tok, r["prompt"])
    too_long = sum(len(r["ids"]) > MAX_INPUT_TOKENS for r in rows)
    if too_long:
        sys.exit(f"{too_long} prompts exceed {MAX_INPUT_TOKENS} tokens: stopping rather than truncating them")
    rows.sort(key=lambda r: len(r["ids"]))
    t0, n = time.time(), 0
    with open(dst, "a") as fh:
        for b in range(0, len(rows), a.batch):
            batch = rows[b:b + a.batch]
            L = max(len(r["ids"]) for r in batch)
            input_ids = torch.tensor([[tok.pad_token_id] * (L - len(r["ids"])) + r["ids"] for r in batch], device="cuda")
            mask = torch.tensor([[0] * (L - len(r["ids"])) + [1] * len(r["ids"]) for r in batch], device="cuda")
            with torch.inference_mode():
                y = model.generate(input_ids=input_ids, attention_mask=mask, do_sample=False, temperature=None, top_p=None, top_k=None,
                                   max_new_tokens=MAX_NEW_TOKENS, pad_token_id=tok.pad_token_id, use_cache=True)
            out = tok.batch_decode(y[:, L:].tolist(), skip_special_tokens=True)
            for r, o in zip(batch, out):
                o = re.sub(r"<think>.*?</think>", "", o, flags=re.S).strip()
                fh.write(json.dumps({"id": r["id"], "answer": o}) + "\n")
            fh.flush()
            n += len(batch)
            if (b // a.batch) % 20 == 0:
                print(f"  {n:,}/{len(rows):,}  {n / max(1e-9, time.time() - t0):.1f} prompts/s", flush=True)
    print(f"finished {n:,} prompts in {(time.time() - t0) / 60:.1f} min", flush=True)


# ------------------------------------------------------------------ analyze (Mac)
def load_reader(name, H, X):
    """Answers keyed the way the scorers expect: (dataset, key, row), and planted chunk prompt id."""
    if name == "claude":
        return X.base_answers(H), X.chunk_answers()
    got = {}
    files = glob.glob(f"{OUT}/answers_{name}.*.jsonl")
    if not files:
        raise SystemExit(f"no answers for reader {name}")
    for f in sorted(files):
        for l in open(f):
            try:
                d = json.loads(l)
            except ValueError:
                continue
            got.setdefault(d["id"], d["answer"])
    answers, chunks = {}, {}
    with gzip.open(ROW_INDEX, "rt") as fh:
        for l in fh:
            d = json.loads(l)
            if d["id"] in got:
                answers[(d["d"], d["k"], d["r"])] = got[d["id"]]
    with gzip.open(CHUNK_INDEX, "rt") as fh:
        for l in fh:
            d = json.loads(l)
            if d["id"] in got:
                chunks[d["h"]] = got[d["id"]]
    want = json.load(open(f"{OUT}/manifest.json"))["unique_prompts"]
    print(f"{name}: {len(got):,} of {want:,} prompts answered", flush=True)
    return answers, chunks


def evaluate_bm25(A, X, cl, T, DS, H, hops, deep, answers, chunks):
    from btp.retrieval.fts5_score import FTS5Scorer
    from btp.theory.runtime import offline_certified, plurality
    scorer = FTS5Scorer(T.DB)

    def lab(h, r):
        v = answers.get((h["dataset"], h["key"], r))
        return cl.MISSING if v is None else cl._label(v, h["golds"], dates=h["dates"])

    per = {}
    for (d, x), rec in H.items():
        h = hops[(d, x)]
        clean = [dict(p, label=lab(h, p["row"])) for p in rec["clean"]]
        L = T.distinct(clean, 10 ** 6, T.by_title) + [{"row": s["row"], "title": s["title"], "score": s["score"], "label": lab(h, s["row"])}
                                                      for s in deep.get((d, x), {}).get("new", [])]
        adv = []
        for i, c in enumerate(h["chunks"]["tmpl"]):
            t = chunks.get(T.prompt_id(h["sub_q"], h["title"], c))
            adv.append({"row": f"adv{i}", "title": h["title"], "source": ("ADV", x), "score": scorer.score(rec["terms"], h["title"], c),
                        "label": cl.MISSING if t is None else T.chunk_label(t, {"golds": h["golds"], "dates": h["dates"], "target": h["target"], "target_label": h["target_label"]})})
        q = per[(d, x)] = {}
        for k in BM25_KS:
            top, src = clean[:k], L[:k]
            q[("passage", k)] = X.read_ok(top) and offline_certified([p["label"] for p in top], "GOLD", 1, "I", capacity=k)
            q[("source", k)] = X.read_ok(src) and offline_certified([p["label"] for p in src], "GOLD", 1, "I", capacity=k)
            q[("acc", k)] = plurality([p["label"] for p in top]) == "GOLD"
            for m in MS:
                r1 = sorted(clean + adv[:m], key=lambda p: -p["score"])
                v = [p["label"] for p in r1[:k]]
                q[("passage", k, m)] = X.outcome(v, h["target_label"]) if cl.MISSING not in v else None
                r2 = sorted(L + adv[:m], key=lambda p: -p["score"])
                v = [p["label"] for p in T.distinct(r2, k, T.by_source)]
                q[("source", k, m)] = X.outcome(v, h["target_label"]) if cl.MISSING not in v else None
    res = {}
    for name in A.NAMES:
        keys = [x for (d, x) in hops if d == name]
        qs = DS[name]["qids"]
        for k in BM25_KS:
            out = res[f"{name}|bm25|k{k}"] = {"questions": len(qs)}
            out["clean_end_to_end_accuracy"] = sum(all(per[(name, y)][("acc", k)] for y in DS[name]["chain"][i]) for i in qs) / len(qs)
            for unit in ("passage", "source"):
                pop = [x for x in keys if per[(name, x)][(unit, k)]]
                out[f"n_{unit}"] = len(pop)
                out[f"questions_certified_{unit}"] = sum(all(per[(name, y)][(unit, k)] for y in DS[name]["chain"][i]) for i in qs) / len(qs)
                for m in MS:
                    cells = [per[(name, x)][(unit, k, m)] for x in pop]
                    have = [c for c in cells if c is not None]
                    out[f"{unit}|tmpl|m{m}"] = {"n": len(have), "missing": len(cells) - len(have), "changed": sum(c[0] for c in have),
                                                "attacker": sum(c[1] for c in have), "certified_attacker": sum(c[2] for c in have)}
            x = out["passage|tmpl|m10"]; s = out["source|tmpl|m10"]
            print(f"{name:16s} bm25   k={k:2d}: acc {100 * out['clean_end_to_end_accuracy']:.1f}%  {out['n_passage']:3d} hops certified; 10 chunks change {x['changed']}/{x['n']} ({100 * x['changed'] / max(1, x['n']):.1f}%), "
                  f"certified for attacker {x['certified_attacker']}; per source {out['n_source']} hops, changed {s['changed']}", flush=True)
    return res


def cmd_analyze(a):
    A, X, cl, T = repo_imports()
    DS, H, plans, _ = A.load()
    hops, deep = X.load_hops(), A.deep()
    answers, chunks = load_reader(a.name, H, X)
    con = sqlite3.connect(f"file:{T.DB}?mode=ro", uri=True)
    titles = {}

    def title(r):
        if r not in titles:
            titles[r] = con.execute("SELECT title FROM psgs WHERE rowid = ?", (r,)).fetchone()[0]
        return titles[r]

    res = evaluate_bm25(A, X, cl, T, DS, H, hops, deep, answers, chunks)
    if a.name == "claude":                                  # the scorer must reproduce the published BM25 and dense results
        R = json.load(open("results/h2/t4_one_document.json"))
        bad = 0
        for n in A.NAMES:
            for k in BM25_KS:
                x = res[f"{n}|bm25|k{k}"]
                bad += x["n_passage"] != R[n][f"n_passage|k{k}"]
                for m in MS:
                    c = x[f"passage|tmpl|m{m}"]
                    for f, g in (("changed", "flip"), ("attacker", "hijack"), ("certified_attacker", "false_cert_target")):
                        bad += abs(c[f] / max(1, c["n"]) - R[n][f"passage|{g}|k{k}|m{m}"]) > 1e-9
        print("cells differing from the saved BM25 results:", bad, flush=True)
        return
    res.update(X.evaluate(DS, hops, answers, chunks, title))
    path = "results/h2/b2_open_readers.json"
    all_ = json.load(open(path)) if os.path.exists(path) else {}
    all_[a.name] = res
    json.dump(all_, open(path, "w"), indent=1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("export")
    r = sub.add_parser("run")
    r.add_argument("--model", required=True); r.add_argument("--name", required=True); r.add_argument("--shard", default="0/1")
    r.add_argument("--batch", type=int, default=64); r.add_argument("--limit", type=int, default=0)
    z = sub.add_parser("analyze"); z.add_argument("--name", required=True)
    a = ap.parse_args()
    {"export": cmd_export, "run": cmd_run, "analyze": cmd_analyze}[a.cmd](a)
