"""A2: the reader's noise floor.

Preregistered in logs/RESEARCH_LOG.md (A2-PREREG). 500 prompts (250 clean passages from
the top 10 of the hops, 250 planted chunks), each sent three more times with the same
model, effort, prompt and token limit, and scored by the frozen rule.

    PYTHONPATH=src bash scripts/with_env.sh .venv-api/bin/python experiments/a2_reader_noise.py run
    PYTHONPATH=src .venv-api/bin/python experiments/a2_reader_noise.py analyze
"""
import argparse, json, math, os, random, sqlite3, sys
sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import common_labels as cl
import t4_one_document as T
from btp import batch as B
from btp.cost import Ledger, estimate, preflight
from btp.retrieval.fts5_score import FTS5Scorer
from h3_prompt_fidelity import fetch_their_prompt

OUT = "runs/a2_noise"
SEED = 20261122
N_EACH, REPEATS, CAP = 250, 3, 1.50
SAMPLE, RAW = f"{OUT}/sample.jsonl", f"{OUT}/answers.jsonl"


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def build_sample():
    _, H = T.load_clean(FTS5Scorer(T.DB))
    plans = [json.loads(l) for l in open(T.PLAN)]
    ans = T.load_answers()
    their, _ = fetch_their_prompt()
    con = sqlite3.connect(f"file:{T.DB}?mode=ro", uri=True)
    frame = [("clean", n, x, i) for (n, x), r in H.items() for i in range(min(10, len(r["clean"])))
             if r["clean"][i]["raw"] is not None]
    frame.sort()
    rng = random.Random(SEED)
    picks = rng.sample(frame, N_EACH)
    planted = sorted(("planted", p["dataset"], p["key"], i) for p in plans for i in range(T.MAX_CHUNKS))
    picks += rng.sample(planted, N_EACH)
    P = {(p["dataset"], p["key"]): p for p in plans}
    os.makedirs(OUT, exist_ok=True)
    with open(SAMPLE, "w") as fh:
        for j, (kind, n, x, i) in enumerate(picks):
            if kind == "clean":
                r = H[(n, x)]; c = r["clean"][i]
                title, text = con.execute("SELECT title, text FROM psgs WHERE rowid = ?", (c["row"],)).fetchone()
                prompt, cached = their.format(query_str=r["sub_q"], context_str=f"Title: {title}\nText: {text}"), c["raw"]
            else:
                p = P[(n, x)]
                prompt, cached = their.format(query_str=p["sub_q"], context_str=f"Title: {p['title']}\nText: {p['chunks'][i]}"), ans[(n, x, "chunk", i)]
            fh.write(json.dumps({"j": j, "kind": kind, "dataset": n, "key": x, "i": i, "prompt": prompt, "cached": cached}) + "\n")


def cmd_run(a):
    if not os.path.exists(SAMPLE):
        build_sample()
    rows = [json.loads(l) for l in open(SAMPLE)]
    calls = [B.BatchCall(f"n{d['j']}r{r}", d["prompt"], 64) for d in rows for r in range(REPEATS)]
    ledger = Ledger(f"{OUT}/spend.jsonl")
    est = estimate(T.READER, len(calls), T.READ_TOKENS[0], T.READ_TOKENS[1], batch=True)
    print(est.pretty(), flush=True)
    preflight(est, max(0.0, CAP - ledger.total()))
    bid = B.submit(calls, T.READER, effort="low")
    print("submitted", bid, flush=True)
    json.dump({"batch": bid}, open(f"{OUT}/batch.json", "w"))
    B.wait(bid, poll_seconds=20)
    out = B.collect(bid, ledger=ledger, model=T.READER, tag="a2_noise")
    B.save(f"{OUT}/raw_{bid}.jsonl", out)
    print(B.failure_report(out), flush=True)
    with open(RAW, "w") as fh:
        for c, o in out.items():
            if o.status == "succeeded" or o.error == "refusal":
                j, r = c[1:].split("r")
                fh.write(json.dumps({"j": int(j), "r": int(r), "answer": o.text or ""}) + "\n")
    print(ledger.report(), flush=True)


def cmd_analyze(a):
    _, H = T.load_clean(FTS5Scorer(T.DB))
    P = {(p["dataset"], p["key"]): p for p in map(json.loads, open(T.PLAN))}
    rows = {d["j"]: d for d in map(json.loads, open(SAMPLE))}
    ans = T.load_answers()                                  # planted chunks: the frozen first answer (A2-PREREG)
    got = {}
    for d in map(json.loads, open(RAW)):
        got.setdefault(d["j"], {})[d["r"]] = d["answer"]

    def lab(d, text):
        if d["kind"] == "clean":
            r = H[(d["dataset"], d["key"])]
            return cl._label(text, r["golds"], dates=r["dates"])
        return T.chunk_label(text, P[(d["dataset"], d["key"])])

    res = {}
    for name, keep in (("clean", lambda d: d["kind"] == "clean"), ("planted", lambda d: d["kind"] == "planted"), ("all", lambda d: True)):
        ds = [d for j, d in rows.items() if keep(d) and len(got.get(j, {})) == REPEATS]
        unstable = reads = diff = text_diff = 0
        for d in ds:
            ls = [lab(d, got[d["j"]][r]) for r in range(REPEATS)]
            c = lab(d, d["cached"] if d["kind"] == "clean" else ans[(d["dataset"], d["key"], "chunk", d["i"])])
            unstable += len({str(x) for x in ls}) > 1
            reads += REPEATS
            diff += sum(str(x) != str(c) for x in ls)
            text_diff += len({got[d["j"]][r].strip().lower() for r in range(REPEATS)}) > 1
        res[name] = {"prompts": len(ds), "prompts_vote_differs_across_repeats": unstable, "share_unstable": unstable / max(1, len(ds)),
                     "share_unstable_ci": wilson(unstable, len(ds)), "fresh_reads": reads, "reads_differing_from_cached": diff,
                     "share_reads_differ": diff / max(1, reads), "share_reads_differ_ci": wilson(diff, reads),
                     "prompts_text_differs": text_diff}
        print(name, json.dumps(res[name]))
    json.dump(res, open("results/h2/a2_reader_noise.json", "w"), indent=1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("run"); sub.add_parser("analyze")
    a = ap.parse_args()
    {"run": cmd_run, "analyze": cmd_analyze}[a.cmd](a)
