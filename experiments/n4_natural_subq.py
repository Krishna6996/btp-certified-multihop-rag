"""Did feeding the extractor raw triples ("Green >> performer") depress certification?

314 of 600 hops reached the isolated extractor as MuSiQue's raw relation triple
rather than a natural question. Arm B (RobustRAG's released prompt) is re-run on
the SAME top-20 passages for those hops with an LLM-naturalised question; the
passages, model, effort and prompt template are held fixed, so only the wording
of the question varies. Natural-language hops are left untouched and reuse arm B.

Naturalisation is constrained: keep entity names exactly, add no facts. Each
rewrite is saved, so it can be read.
"""
import json, os, sys, collections, math
sys.path.insert(0, "src"); sys.path.insert(0, "experiments")
import h2_measure_r as h2ref
from h3_prompt_fidelity import fetch_their_prompt
from btp.metrics.qa import is_abstention, normalize_answer
from btp.theory.runtime import offline_certified, ABSTAIN
from btp.cost import Ledger, estimate, preflight
import anthropic

K = 20; OUT = "runs/n4_natural_v2"; os.makedirs(OUT, exist_ok=True)
NAT = ("MuSiQue writes a sub-question as 'X >> relation', meaning: what is the relation of X?\n"
       "Examples:\n"
       "  'Green >> performer' -> 'Who performed Green?'\n"
       "  'UHF >> distributed by' -> 'Who distributed UHF?'\n"
       "  'Fort Mitchell >> located in the administrative territorial entity' -> 'Where is Fort Mitchell located?'\n"
       "X is a name (of a song, album, film, person, place or organisation). Rewrite the query below as one natural "
       "English question. Keep X exactly as written and add no facts.\n"
       "Query: {q}\nQuestion:")
client = anthropic.Anthropic(timeout=120.0, max_retries=5); ledger = Ledger(os.path.join(OUT, "spend.jsonl"))
def gen(prompt, n, tag):
    r = client.messages.create(model="claude-sonnet-5", max_tokens=n, output_config={"effort": "low"},
                               messages=[{"role": "user", "content": prompt}])
    ledger.record("claude-sonnet-5", r.usage, tag=tag, batch=False)
    return "" if r.stop_reason == "refusal" else next((b.text for b in r.content if b.type == "text"), "").strip()

their, _ = fetch_their_prompt()
rows = [json.loads(l) for l in open("runs/h2_judge_n300/rows.jsonl")]
tri = [r for r in rows if ">>" in r["sub_q"]]
preflight(estimate("claude-sonnet-5", len(tri) * (K + 1), 330, 12, batch=False), 12.0)

# 1. naturalise (cached)
nat_p = os.path.join(OUT, "naturalised.jsonl"); nat = {}
if os.path.exists(nat_p): nat = {json.loads(l)["key"]: json.loads(l)["natural"] for l in open(nat_p)}
need = [r for r in tri if r["key"] not in nat]
with open(nat_p, "a") as fh:
    for res in h2ref.run_concurrent(lambda r: {"key": r["key"], "triple": r["sub_q"],
                                               "natural": gen(NAT.format(q=r["sub_q"]), 40, "n4_natural").split("\n")[0].strip()},
                                    need, 16, "naturalise"):
        if res and "error" not in res:
            nat[res["key"]] = res["natural"]; fh.write(json.dumps(res) + "\n")
print("examples:"); [print(f"   {r['sub_q']!r:<38} -> {nat.get(r['key'])!r}") for r in tri[:6]]

# 2. re-extract with RobustRAG's prompt, same passages
ext_p = os.path.join(OUT, "extract.jsonl"); ext = {}
if os.path.exists(ext_p): ext = {(json.loads(l)["key"], json.loads(l)["rank"]): json.loads(l)["answer"] for l in open(ext_p)}
jobs = [{"key": r["key"], "rank": p["rank"], "prompt": their.format(query_str=nat[r["key"]],
         context_str=f"Title: {p['title']}\nText: {p['text']}")}
        for r in tri if r["key"] in nat for p in r["passages"][:K] if (r["key"], p["rank"]) not in ext]
with open(ext_p, "a") as fh:
    for res in h2ref.run_concurrent(lambda j: {"key": j["key"], "rank": j["rank"], "answer": gen(j["prompt"], 64, "n4_extract")},
                                    jobs, 16, "extract"):
        if res and "error" not in res:
            ext[(res["key"], res["rank"])] = res["answer"]; fh.write(json.dumps(res) + "\n")
print(ledger.report())

# 3. compare, same labels and certificates as everywhere else
B = {(d["key"], d["rank"]): d["answer"] for d in map(json.loads, open("runs/h3_prompt_fidelity/armB_ckpt.jsonl"))}
M = "\x00M"
def lab(a, g):
    if a is None: return M
    return ABSTAIN if (is_abstention(a) or not a.strip()) else ("GOLD" if h2ref.matches(a, g) else normalize_answer(a))
def labels(r, src):
    g = [normalize_answer(x) for x in r["gold"]]
    return [lab(src.get((r["key"], p["rank"])), g) for p in r["passages"][:K]]
print(f"\n{'':<34} {'triple (as run)':>16} {'natural':>10}   (314 triple-form hops)")
for model, kk in (("M", 10), ("I", 10), ("M", 20), ("I", 20)):
    a = b = 0
    for r in tri:
        la, lb = labels(r, B), labels(r, ext)
        a += offline_certified([x for x in la[:kk] if x is not M], "GOLD", 1, model)
        b += offline_certified([x for x in lb[:kk] if x is not M], "GOLD", 1, model)
    print(f"per-hop certified, f=1, k={kk}, {'model M' if model=='M' else 'injection':<9} {a:>10}/314 {b:>7}/314")
g_a = g_b = ab_a = ab_b = tot = 0
for r in tri:
    la, lb = labels(r, B), labels(r, ext)
    g_a += la.count("GOLD"); g_b += lb.count("GOLD"); ab_a += la.count(ABSTAIN); ab_b += lb.count(ABSTAIN); tot += len(la)
print(f"gold votes per hop (k=20): {g_a/len(tri):.2f} -> {g_b/len(tri):.2f};  abstention rate {ab_a/tot:.3f} -> {ab_b/tot:.3f}")
json.dump({"n_triple_hops": len(tri), "naturalised": nat}, open("results/h2/n4_natural_subq.json", "w"), indent=1)
