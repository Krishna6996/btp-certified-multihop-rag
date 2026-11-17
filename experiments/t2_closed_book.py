"""T2-2: does certification sit on facts the reader already knows? (about 1,800 API calls)

Preregistered in logs/RESEARCH_LOG.md (T2-PREREG, T2-P4). The same reader
(claude-sonnet-5, low effort) answers every whole question and every hop
sub-question of both datasets with no passage. A question is "known" when the
closed-book whole-question answer matches gold (the loaders' matching, dates
canonicalised for 2Wiki). Certification is then split by known / unknown.

    PYTHONPATH=src bash scripts/with_env.sh .venv-api/bin/python experiments/t2_closed_book.py
    PYTHONPATH=src .venv-api/bin/python experiments/t2_closed_book.py --analyze-only
"""
import argparse, json, os, sys, threading
sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import common_labels as cl
import h2_measure_r as h2ref
from btp.cost import estimate, preflight, Ledger
from btp.theory.runtime import offline_certified

PROMPT = """Answer the question from your own knowledge, as briefly as possible (a name, a date or a short phrase). If you do not know, say "I don't know".
Questions written as "X >> relation" ask for that relation of X; for example "Green >> performer" asks who performed Green.

Question: {q}
Answer:"""

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="runs/t2_closed_book")
ap.add_argument("--workers", type=int, default=16)
ap.add_argument("--cap-usd", type=float, default=5.0)
ap.add_argument("--analyze-only", action="store_true")
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)

rows = {json.loads(l)["key"]: json.loads(l) for l in open("runs/h2_judge_n300/rows.jsonl")}
whole_mu = {json.loads(l)["key"]: json.loads(l) for l in open("runs/n5_undecomposed/rows_top100.jsonl")}
data = {x["_id"]: x for x in json.load(open("data/2wiki/dev.json"))}
DS = {"MuSiQue": cl.musique(), "2WikiMultihopQA": cl.twowiki()}
items = []                                        # (dataset, key, question, golds)
for q in DS["MuSiQue"]["qids"]:
    for key in DS["MuSiQue"]["chain"][q]:
        items.append(("MuSiQue", key, rows[key]["sub_q"], list(rows[key]["gold"])))
    w = whole_mu[DS["MuSiQue"]["whole"][q]]
    items.append(("MuSiQue", w["key"], w["sub_q"], list(w["gold"])))
for q in DS["2WikiMultihopQA"]["qids"]:
    x = data[q]; (s1, r1, o1), (_, r2, o2) = x["evidences"]
    items += [("2WikiMultihopQA", f"{q}|0", f"{s1} >> {r1}", [o1]),
              ("2WikiMultihopQA", f"{q}|1", f"{o1} >> {r2}", [x["answer"], o2]),
              ("2WikiMultihopQA", f"{q}|U", x["question"], [x["answer"], o2])]

ans_p = os.path.join(args.out, "answers.jsonl")
ans = {(json.loads(l)["dataset"], json.loads(l)["key"]): json.loads(l)["answer"] for l in open(ans_p)} if os.path.exists(ans_p) else {}
todo = [it for it in items if (it[0], it[1]) not in ans]
print(f"{len(items):,} questions, {len(todo):,} to ask")
if todo and not args.analyze_only:
    preflight(estimate("claude-sonnet-5", len(todo), 120, 12, batch=False), args.cap_usd)
    import anthropic
    client = anthropic.Anthropic(timeout=120.0, max_retries=5)
    ledger = Ledger(os.path.join(args.out, "spend.jsonl"))
    lock, fh = threading.Lock(), open(ans_p, "a")

    def do(it):
        resp = client.messages.create(model="claude-sonnet-5", max_tokens=64, output_config={"effort": "low"},
                                      messages=[{"role": "user", "content": PROMPT.format(q=it[2])}])
        ledger.record("claude-sonnet-5", resp.usage, tag="t2_closed_book", batch=False)
        text = "" if resp.stop_reason == "refusal" else next((b.text for b in resp.content if b.type == "text"), "").strip()
        with lock:
            fh.write(json.dumps({"dataset": it[0], "key": it[1], "answer": text}) + "\n"); fh.flush()
            ans[(it[0], it[1])] = text
        return {"ok": True}

    errs = [o for o in h2ref.run_concurrent(do, todo, args.workers, "closed book") if not o or "error" in o]
    fh.close(); print(ledger.report()); print(f"failed calls: {len(errs)}" + (f", first: {errs[0]}" if errs else ""))
    if errs:
        sys.exit(1)

# ------------------------------------------------------------------ analysis
golds = {(d, k): g for d, k, _, g in items}
known = lambda d, k: cl._label(ans.get((d, k)), golds[(d, k)], dates=(d == "2WikiMultihopQA")) == "GOLD"
res = {}
for name, ds in DS.items():
    r = res[name] = {}
    K = [q for q in ds["qids"] if known(name, ds["whole"][q])]
    U = [q for q in ds["qids"] if not known(name, ds["whole"][q])]
    r["known_whole"] = len(K) / len(ds["qids"])
    r["known_hops"] = sum(known(name, k) for q in ds["qids"] for k in ds["chain"][q]) / (2 * len(ds["qids"]))
    for k in (10, 100):
        for model in ("I", "M"):
            c = lambda qs: sum(all(offline_certified(cl.labels(ds, key, k), "GOLD", 1, model) for key in ds["chain"][q]) for q in qs) / max(1, len(qs))
            r[f"{model}|k{k}"] = {"known": c(K), "unknown": c(U), "n_known": len(K), "n_unknown": len(U)}
    print(f"{name}: known closed-book {r['known_whole']:.3f} of questions, {r['known_hops']:.3f} of hops")
    for key in ("I|k10", "M|k10", "I|k100", "M|k100"):
        print(f"  {key}: certified known {r[key]['known']:.3f} (n {r[key]['n_known']}), unknown {r[key]['unknown']:.3f} (n {r[key]['n_unknown']})")
json.dump(res, open("results/h2/t2_closed_book.json", "w"), indent=1)
p4 = all(res[n]["I|k10"]["known"] >= 2 * res[n]["I|k10"]["unknown"] for n in res)
print(f"T2-P4 known >= 2x unknown (injection, k = 10), both datasets: {'HOLDS' if p4 else 'FALSIFIED'}")
