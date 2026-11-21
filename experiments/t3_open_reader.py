"""T3: the same isolated reads with an open-weights reader (vLLM on one GPU).

Every prompt is rebuilt from the saved runs, so the open model sees exactly the
passages and the RobustRAG prompt the Claude reader saw:

    musique   600 hops x top 100 and 300 whole questions x top 100
    twowiki   600 hops x top 100 and 300 whole questions x top 100
    census    the reads of the T2 census plan (both datasets)
    t4        every planted chunk and forged-title chunk of the T4 attack

Stage 1 (laptop, no GPU): write prompts to a JSONL that the cluster job reads.
    PYTHONPATH=src python experiments/t3_open_reader.py prepare --out runs/t3_open

Stage 2 (GPU node): run them with vLLM, greedy, max 64 new tokens, resumable.
    python experiments/t3_open_reader.py run --model $MODEL_DIR --out runs/t3_open

The answers file has the same keys as the API runs ((set, key, rank) or
(set, key, row)), so the analysis scripts can score the open reader unchanged.
"""
import argparse, json, os, sqlite3, sys


def prepare(out):
    sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
    import common_labels as cl
    from h3_prompt_fidelity import fetch_their_prompt
    their, sha = fetch_their_prompt()
    os.makedirs(out, exist_ok=True)
    n = 0
    with open(os.path.join(out, "prompts.jsonl"), "w") as fh:
        # MuSiQue hops: passages and sub-questions from the H2 rows (the arm-B source)
        for l in open("runs/h2_judge_n300/rows.jsonl"):
            r = json.loads(l)
            for p in r["passages"][:100]:
                fh.write(json.dumps({"set": "musique", "key": r["key"], "rank": int(p["rank"]),
                                     "prompt": their.format(query_str=r["sub_q"], context_str=f"Title: {p['title']}\nText: {p['text']}")}) + "\n"); n += 1
        # MuSiQue whole questions
        for l in open("runs/n5_undecomposed/rows_top100.jsonl"):
            r = json.loads(l)
            for p in r["passages"][:100]:
                fh.write(json.dumps({"set": "musique", "key": r["key"], "rank": int(p["rank"]),
                                     "prompt": their.format(query_str=r["sub_q"], context_str=f"Title: {p['title']}\nText: {p['text']}")}) + "\n"); n += 1
        # 2Wiki hops and whole questions: retrieval lists keyed by query text
        ret = {json.loads(l)["q"]: json.loads(l)["passages"] for l in open("runs/w1_twowiki/retrieval_top100.jsonl")}
        tw = cl.twowiki()
        data = {x["_id"]: x for x in json.load(open("data/2wiki/dev.json"))}
        for q in tw["qids"]:
            x = data[q]
            (s1, r1, o1), (_, r2, o2) = x["evidences"]
            for key, qt in ((f"{q}|0", f"{s1} >> {r1}"), (f"{q}|1", f"{o1} >> {r2}"), (f"{q}|U", x["question"])):
                for p in ret[qt][:100]:
                    fh.write(json.dumps({"set": "twowiki", "key": key, "rank": int(p["rank"]),
                                         "prompt": their.format(query_str=qt, context_str=f"Title: {p['title']}\nText: {p['text']}")}) + "\n"); n += 1
        # census: exactly the reads the Claude reader made (first pass and the completed reading)
        con = sqlite3.connect("file:data/wiki/psgs_fts5.db?mode=ro", uri=True)
        cur = con.cursor()
        seen = set()
        for l in open("runs/t2_census/plan.jsonl"):
            r = json.loads(l)
            if (r["dataset"], r["key"], r["row"]) in seen:
                continue
            seen.add((r["dataset"], r["key"], r["row"]))
            cur.execute("SELECT title, text FROM psgs WHERE rowid = ?", (r["row"],))
            title, text = cur.fetchone()
            fh.write(json.dumps({"set": "census:" + r["dataset"], "key": r["key"], "row": r["row"],
                                 "prompt": their.format(query_str=r["sub_q"], context_str=f"Title: {title}\nText: {text}")}) + "\n"); n += 1
        # T4: every planted chunk, and the forged-title chunk, so the attack can be scored on this reader too
        for l in open("runs/t4_onedoc/plan.jsonl"):
            p = json.loads(l)
            key = f"{p['dataset']}|{p['key']}"
            for i, text in enumerate(p["chunks"]):
                fh.write(json.dumps({"set": "t4:chunk", "key": key, "rank": i,
                                     "prompt": their.format(query_str=p["sub_q"], context_str=f"Title: {p['title']}\nText: {text}")}) + "\n"); n += 1
            if p["forge"]:
                fh.write(json.dumps({"set": "t4:forged", "key": key, "rank": 0,
                                     "prompt": their.format(query_str=p["sub_q"], context_str=f"Title: {p['forge']['title']}\nText: {p['chunks'][0]}")}) + "\n"); n += 1
    json.dump({"prompts": n, "robustrag_prompt_sha256": sha}, open(os.path.join(out, "prompts_manifest.json"), "w"), indent=1)
    print(f"{n:,} prompts -> {out}/prompts.jsonl")


def run(model, out, batch):
    from vllm import LLM, SamplingParams
    src, dst = os.path.join(out, "prompts.jsonl"), os.path.join(out, f"answers_{os.path.basename(model.rstrip('/'))}.jsonl")
    ident = lambda d: (d["set"], d["key"], d.get("rank"), d.get("row"))
    done = set()
    if os.path.exists(dst):
        done = {ident(json.loads(l)) for l in open(dst)}
    todo = [d for d in map(json.loads, open(src)) if ident(d) not in done]
    print(f"{len(done):,} done, {len(todo):,} to run", flush=True)
    llm = LLM(model=model, dtype="bfloat16", max_model_len=4096, enable_prefix_caching=True, seed=20260921)
    sp = SamplingParams(temperature=0.0, max_tokens=64)
    tok = llm.get_tokenizer()
    def chat(p):    # one user turn; Qwen3 thinking is switched off where the template supports it
        try:
            return tok.apply_chat_template([{"role": "user", "content": p}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
        except TypeError:
            return tok.apply_chat_template([{"role": "user", "content": p}], tokenize=False, add_generation_prompt=True)
    with open(dst, "a") as fh:
        for i in range(0, len(todo), batch):
            chunk = todo[i:i + batch]
            outs = llm.generate([chat(d["prompt"]) for d in chunk], sp, use_tqdm=False)
            for d, o in zip(chunk, outs):
                rec = {k: d[k] for k in ("set", "key", "rank", "row") if k in d}
                rec["answer"] = o.outputs[0].text.strip()
                fh.write(json.dumps(rec) + "\n")
            fh.flush()
            print(f"  {min(i + batch, len(todo)):,}/{len(todo):,}", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["prepare", "run"])
    ap.add_argument("--out", default="runs/t3_open")
    ap.add_argument("--model")
    ap.add_argument("--batch", type=int, default=4096)
    a = ap.parse_args()
    prepare(a.out) if a.stage == "prepare" else run(a.model, a.out, a.batch)
