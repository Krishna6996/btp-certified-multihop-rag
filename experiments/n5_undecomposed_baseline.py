"""The baseline H3's confirmation rule requires: RobustRAG on the UNDECOMPOSED question.

H3 reads "CONFIRMED >= 20%, against < 5% for RobustRAG on the undecomposed
question". The comparison half was never run. Here RobustRAG answers the whole
two-hop question from each retrieved passage in isolation, over the same
21M-passage BM25 index, with its own released prompt, and is certified two ways:
exact-answer majority (models M and injection) and, via n3, RobustRAG's actual
keyword certificate. Gold = the final answer plus MuSiQue's aliases.
"""
import json, os, sys
sys.path.insert(0, "src"); sys.path.insert(0, "experiments")
import h2_measure_r as h2ref
from h3_prompt_fidelity import fetch_their_prompt
from btp.data import musique
from btp.decompose.canonical import is_comparison_question
from btp.retrieval.dense_index import FTS5Index
from btp.metrics.qa import is_abstention, normalize_answer
from btp.theory.runtime import offline_certified, ABSTAIN
from btp.cost import Ledger, estimate, preflight
import anthropic

import argparse
_ap = argparse.ArgumentParser(); _ap.add_argument("--k", type=int, default=10)
_ap.add_argument("--retrieve", type=int, default=20, help="passages retrieved per question")
_args = _ap.parse_args(); K = _args.k; R = max(_args.retrieve, K)
OUT = "runs/n5_undecomposed"; os.makedirs(OUT, exist_ok=True)
items = [it for it in musique.load("data/musique_ans_v1.0_dev.jsonl", n_hops=2, limit=None)
         if not is_comparison_question(it.question) and it.supporting_paragraph(0) and it.supporting_paragraph(1)][:300]
rows_p = os.path.join(OUT, "rows.jsonl" if R == 20 else f"rows_top{R}.jsonl")   # top-20 file kept as the k<=20 source
def _search(chunk):
    # each worker opens its own read-only connection; identical search to the main runs
    idx = FTS5Index("data/wiki/psgs_fts5.db"); res = []
    for qid, q in chunk:
        res.append((qid, [(h.row, h.title, h.text) for h in idx.search([q], R)[0]]))
    return res
if not os.path.exists(rows_p):
    import multiprocessing as mp
    work = [(it.qid, it.question) for it in items]
    chunks = [work[i::8] for i in range(8)]
    with mp.get_context("fork").Pool(8) as pool:   # fork: workers run only _search
        got = dict(x for part in pool.map(_search, chunks) for x in part)
    out = []
    for it in items:
        out.append({"key": f"{it.qid}|U", "qid": it.qid, "hop": 0, "sub_q": it.question,
                    "gold": [it.hops[1].answer] + list(it.aliases),
                    "passages": [{"rank": r, "row": row, "title": t, "text": tx, "extract_answer": None, "judge": None}
                                 for r, (row, t, tx) in enumerate(got[it.qid])]})
    with open(rows_p, "w") as fh:
        for r in out: fh.write(json.dumps(r) + "\n")
    print(f"retrieved {len(out)} questions", flush=True)
rows = [json.loads(l) for l in open(rows_p)]
if R != 20:
    # answers are keyed by rank, so reuse from the top-20 run is valid only if the prefix is identical
    old20 = {json.loads(l)["key"]: [p["row"] for p in json.loads(l)["passages"]] for l in open(os.path.join(OUT, "rows.jsonl"))}
    bad = [r["key"] for r in rows if [p["row"] for p in r["passages"][:20]] != old20[r["key"]]]
    if bad:
        raise SystemExit(f"top-20 prefix differs for {len(bad)} questions, e.g. {bad[:3]}; not reusing answers")
    print("top-20 prefix identical for all questions", flush=True)
their, _ = fetch_their_prompt()
client = anthropic.Anthropic(timeout=120.0, max_retries=5); ledger = Ledger(os.path.join(OUT, "spend.jsonl"))
ans_p = os.path.join(OUT, "answers.jsonl"); ans = {}
if os.path.exists(ans_p): ans = {(json.loads(l)["key"], json.loads(l)["rank"]): json.loads(l)["answer"] for l in open(ans_p)}
jobs = [{"key": r["key"], "rank": p["rank"], "prompt": their.format(query_str=r["sub_q"], context_str=f"Title: {p['title']}\nText: {p['text']}")}
        for r in rows for p in r["passages"][:K] if (r["key"], p["rank"]) not in ans]
preflight(estimate("claude-sonnet-5", len(jobs), 340, 12, batch=False), 6.0 * K / 10)
def do(j):
    resp = client.messages.create(model="claude-sonnet-5", max_tokens=64, output_config={"effort": "low"},
                                  messages=[{"role": "user", "content": j["prompt"]}])
    ledger.record("claude-sonnet-5", resp.usage, tag="n5_undecomposed", batch=False)
    return {"key": j["key"], "rank": j["rank"], "answer": "" if resp.stop_reason == "refusal" else next((b.text for b in resp.content if b.type == "text"), "").strip()}
with open(ans_p, "a") as fh:
    for r in h2ref.run_concurrent(do, jobs, 16, "undecomposed extract"):
        if r and "error" not in r: ans[(r["key"], r["rank"])] = r["answer"]; fh.write(json.dumps(r) + "\n")
print(ledger.report())
M = "\x00M"
def lab(a, g):
    if a is None: return M
    return ABSTAIN if (is_abstention(a) or not a.strip()) else ("GOLD" if h2ref.matches(a, g) else normalize_answer(a))
live = gold = 0; res = {}
for model in ("M", "I"):
    c = 0
    for r in rows:
        g = [normalize_answer(x) for x in r["gold"]]
        L = [lab(ans.get((r["key"], p["rank"])), g) for p in r["passages"][:K]]
        if model == "M": live += sum(1 for x in L if x not in (ABSTAIN, M)); gold += L.count("GOLD")
        c += offline_certified([x for x in L if x is not M], "GOLD", 1, model)
    res[model] = c
print(f"UNDECOMPOSED RobustRAG, k={K}, f=1: majority certified model M {res['M']}/300, injection {res['I']}/300")
print(f"   non-abstaining answers per question {live/300:.2f}, gold votes per question {gold/300:.2f}")
json.dump({"k": K, "majority_M": res["M"], "majority_I": res["I"], "live_per_q": live/300, "gold_per_q": gold/300},
          open("results/h2/n5_undecomposed_majority.json" if K == 10 else f"results/h2/n5_undecomposed_majority_k{K}.json", "w"), indent=1)
