"""String matching drops correct answers. How much does that move certification?

The label rule (normalize, then substring either way) missed 45 of 80 sampled
extractor answers that an LLM judges equivalent to gold ("Cape Verde" vs "Cabo
Verde", "Season 3" vs "season three", "DRDO"). Missed gold answers become rival
votes, so string matching lowers n1 and can raise n2.

Fix: for each hop, one LLM call lists the distinct non-gold answers among the
top 20 isolated responses (arm B, RobustRAG's prompt) and asks which name the
same entity, date or value as the reference; those become GOLD. Rivals are still
merged only by normalisation (merging rival paraphrases would raise n2, the
opposite direction; stated, not fixed). Certification recomputed under model M
and injection at k = 10 and 20.
"""
import json, os, re, sys, collections
sys.path.insert(0, "src"); sys.path.insert(0, "experiments")
import h2_measure_r as h2ref
from btp.metrics.qa import is_abstention, normalize_answer
from btp.theory.runtime import offline_certified, ABSTAIN
from btp.cost import Ledger
import anthropic
OUT = "runs/n7_semantic"; os.makedirs(OUT, exist_ok=True)
rows = [json.loads(l) for l in open("runs/h2_judge_n300/rows.jsonl")]
B = {(d["key"], d["rank"]): d["answer"] for d in map(json.loads, open("runs/h3_prompt_fidelity/armB_ckpt.jsonl"))}
client = anthropic.Anthropic(timeout=120.0, max_retries=5); ledger = Ledger(os.path.join(OUT, "spend.jsonl"))
P = ("Question: {q}\nReference answer: {gold}\n\nCandidate answers:\n{cands}\n\n"
     "Which candidates name the same entity, date or value as the reference answer (spelling, abbreviation, "
     "translation or extra detail are fine; a different entity is not)? Reply with the numbers separated by commas, "
     "or NONE.")
cache_p = os.path.join(OUT, "equiv.jsonl"); cache = {}
if os.path.exists(cache_p): cache = {json.loads(l)["key"]: set(json.loads(l)["same"]) for l in open(cache_p)}
def distinct_other(r):
    g = [normalize_answer(x) for x in r["gold"]]; seen = {}
    for p in r["passages"][:20]:
        a = B.get((r["key"], p["rank"]))
        if a and not is_abstention(a) and not h2ref.matches(a, g):
            seen.setdefault(normalize_answer(a), a)
    return seen
def judge(r):
    other = distinct_other(r)
    if not other: return {"key": r["key"], "same": []}
    norms = list(other); cands = "\n".join(f"{i+1}. {other[n]}" for i, n in enumerate(norms))
    resp = client.messages.create(model="claude-sonnet-5", max_tokens=40, output_config={"effort": "low"},
        messages=[{"role": "user", "content": P.format(q=r["sub_q"], gold=" / ".join(r["gold"][:3]), cands=cands)}])
    ledger.record("claude-sonnet-5", resp.usage, tag="n7_equiv", batch=False)
    txt = next((b.text for b in resp.content if b.type == "text"), "")
    idx = {int(x) - 1 for x in re.findall(r"\d+", txt) if 0 < int(x) <= len(norms)}
    return {"key": r["key"], "same": [norms[i] for i in sorted(idx)]}
todo = [r for r in rows if r["key"] not in cache]
with open(cache_p, "a") as fh:
    for res in h2ref.run_concurrent(judge, todo, 16, "equivalence"):
        if res and "error" not in res: cache[res["key"]] = set(res["same"]); fh.write(json.dumps({"key": res["key"], "same": sorted(res["same"])}) + "\n")
print(ledger.report())
M = "\x00M"
def lab(r, a, semantic):
    g = [normalize_answer(x) for x in r["gold"]]
    if a is None: return M
    if is_abstention(a) or not a.strip(): return ABSTAIN
    if h2ref.matches(a, g): return "GOLD"
    n = normalize_answer(a)
    return "GOLD" if (semantic and n in cache.get(r["key"], set())) else n
items = sorted({r["qid"] for r in rows}); byk = {r["key"]: r for r in rows}
print(f"\n{'':<34} {'string':>8} {'semantic':>9}")
out = {}
for model in ("M", "I"):
    for k in (10, 20):
        for level in ("per-hop", "end-to-end"):
            vals = []
            for sem in (False, True):
                cert = {}
                for r in rows:
                    L = [lab(r, B.get((r["key"], p["rank"])), sem) for p in r["passages"][:k]]
                    cert[r["key"]] = offline_certified([x for x in L if x is not M], "GOLD", 1, model)
                v = (sum(cert.values()) / 600) if level == "per-hop" else (sum(1 for q in items if cert[f"{q}|0"] and cert[f"{q}|1"]) / 300)
                vals.append(v)
            name = f"{'model M' if model == 'M' else 'injection'}, k={k}, {level}"
            print(f"{name:<34} {vals[0]:>8.3f} {vals[1]:>9.3f}")
            out[name] = vals
relab = sum(len(v) for v in cache.values())
print(f"\ndistinct non-gold answers relabelled as gold: {relab} across {sum(1 for v in cache.values() if v)} hops")
json.dump(out, open("results/h2/n7_semantic_relabel.json", "w"), indent=1)
