"""Arm B (RobustRAG's released prompt) at depth: the headline's last open question.

H3-deep measured the certificate at k<=75 on all 300 items under MY prompt:
0.110 [0.079, 0.150] end-to-end at f=1, k=75. The fidelity arm then showed my
prompt UNDERSTATES certification (their prompt: 0.292 vs my 0.235 per-hop at
f=1 k=20; conjunction 0.097 vs 0.070). So arm A's depth curve is a lower bound
and the honest question is whether the faithful prompt clears the pre-registered
0.20 line at the best depth. Predicting it is not good enough: the directional
prediction about this very prompt pair was already violated once today.

Arm B ranks 0-19 are reused from runs/h3_prompt_fidelity; arm A ranks 0-74 come
from runs/h3_deep. Only arm B ranks 20-74 are new.

Same label rule, same offline_certified(model M), same items, same passages.
"""
import argparse, collections, json, os, sys, math
sys.path.insert(0, "src"); sys.path.insert(0, "experiments")
import h2_measure_r as h2ref
from btp.metrics.qa import is_abstention, normalize_answer
from btp.theory.runtime import offline_certified, ABSTAIN
from btp.cost import estimate, preflight, Ledger
from btp.seed import set_seed, SEED
from h3_prompt_fidelity import fetch_their_prompt, RRAG_SYMBOL
matches = h2ref.matches; run_concurrent = h2ref.run_concurrent
MISSING = "\x00MISSING"

def wilson(k,n,z=1.96):
    if n==0: return (0.,0.)
    p=k/n; d=1+z*z/n; c=(p+z*z/(2*n))/d
    h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return (max(0.,c-h), min(1.,c+h))
def fmt(k,n):
    lo,hi=wilson(k,n); return f"{k:>3}/{n} = {k/n:.3f} [{lo:.3f}, {hi:.3f}]"
def label_of(a,g):
    if a is None: return MISSING
    return ABSTAIN if (is_abstention(a) or not a.strip()) else ("GOLD" if matches(a,g) else normalize_answer(a))

ap = argparse.ArgumentParser()
ap.add_argument("--k-max", type=int, default=75)
ap.add_argument("--ks", default="10,20,30,50,75")
ap.add_argument("--model", default="claude-sonnet-5")
ap.add_argument("--effort", default="low")
ap.add_argument("--workers", type=int, default=12)
ap.add_argument("--cap-usd", type=float, default=30.0)
ap.add_argument("--i-accept-the-cost", action="store_true")
ap.add_argument("--out", default="runs/h3_armB_deep")
ap.add_argument("--seed", type=int, default=SEED)
args = ap.parse_args()
set_seed(args.seed); os.makedirs(args.out, exist_ok=True)
ks = [int(x) for x in args.ks.split(",") if int(x) <= args.k_max]

their, sha = fetch_their_prompt()
print(f"RobustRAG {RRAG_SYMBOL}, sha256 {sha[:12]}")
rows = [json.loads(l) for l in open("runs/h2_judge_n300/rows.jsonl")]

# arm A: ranks 0-19 from rows, 20+ from the deep checkpoint
A_deep = {(d["key"], d["rank"]): d["answer"]
          for d in map(json.loads, open("runs/h3_deep/extract_ckpt.jsonl"))}
# arm B: ranks 0-19 already paid for
B = {(d["key"], d["rank"]): d["answer"]
     for d in map(json.loads, open("runs/h3_prompt_fidelity/armB_ckpt.jsonl"))}
ck = os.path.join(args.out, "armB_deep_ckpt.jsonl")
if os.path.exists(ck):
    for l in open(ck):
        d = json.loads(l); B[(d["key"], d["rank"])] = d["answer"]
print(f"arm B answers already held: {len(B):,}")

jobs = [{"key": r["key"], "rank": p["rank"],
         "prompt": their.format(query_str=r["sub_q"],
                                context_str=f"Title: {p['title']}\nText: {p['text']}")}
        for r in rows for p in r["passages"][:args.k_max]
        if (r["key"], p["rank"]) not in B]
print(f"new arm B calls: {len(jobs):,} (ranks 20..{args.k_max-1})")

if jobs:
    import anthropic
    # timeout/max_retries: a laptop sleep kills in-flight sockets and the
    # default client then blocks a worker thread forever (observed
    # 2026-09-22: run hung 2h at 0% CPU after a maintenance sleep).
    client = anthropic.Anthropic(timeout=120.0, max_retries=5); ledger = Ledger(os.path.join(args.out, "spend.jsonl"))
    extra = {} if "haiku" in args.model else {"output_config": {"effort": args.effort}}
    est = estimate(args.model, len(jobs), 340, 10, batch=False)
    print(est.pretty()); preflight(est, args.cap_usd, override=args.i_accept_the_cost)
    fh = open(ck, "a")
    def do(j):
        resp = client.messages.create(model=args.model, max_tokens=64, **extra,
                                      messages=[{"role":"user","content":j["prompt"]}])
        ledger.record(args.model, resp.usage, tag="h3_armB_deep", batch=False)
        txt = "" if resp.stop_reason=="refusal" else next((b.text for b in resp.content if b.type=="text"), "")
        rec = {"key": j["key"], "rank": j["rank"], "answer": txt.strip()}
        fh.write(json.dumps(rec)+"\n"); fh.flush(); return rec
    for r in run_concurrent(do, jobs, args.workers, "arm B deep"):
        if r and "error" not in r: B[(r["key"], r["rank"])] = r["answer"]
    fh.close(); print(ledger.report())

labsA, labsB = {}, {}
for r in rows:
    g = [normalize_answer(x) for x in r["gold"]]
    la, lb = [], []
    for p in r["passages"][:args.k_max]:
        a = p["extract_answer"] if p["extract_answer"] is not None else A_deep.get((r["key"], p["rank"]))
        la.append(label_of(a, g)); lb.append(label_of(B.get((r["key"], p["rank"])), g))
    labsA[r["key"]] = la; labsB[r["key"]] = lb

items = sorted({r["qid"] for r in rows}); n = len(items)
print(f"\n{'='*78}\nH3 end-to-end, BOTH prompts, n={n}. Frozen: CONFIRMED >=0.20, FALSIFIED <0.10\n{'='*78}")
out = {}
for f in (1, 2):
    print(f"\nf={f}")
    print(f"{'k':>4} | {'A (mine)':>26} | {'B (RobustRAG)':>26} | verdict on B")
    for k in ks:
        def conj(L):
            return sum(1 for q in items if all(offline_certified(
                [x for x in L[f"{q}|{h}"][:k] if x is not MISSING], "GOLD", f, "M") for h in (0,1)))
        a, b = conj(labsA), conj(labsB)
        v = ("CONFIRMED" if b/n >= 0.20 else "FALSIFIED" if b/n < 0.10 else "inconclusive")
        print(f"{k:>4} | {fmt(a,n):>26} | {fmt(b,n):>26} | {v}")
        out[f"f{f}_k{k}"] = dict(n=n, A=a, B=b, verdict_B=v)
json.dump(out, open("results/h2/h3_armB_deep.json","w"), indent=2)
print("\n-> results/h2/h3_armB_deep.json")
