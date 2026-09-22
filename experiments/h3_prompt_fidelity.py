"""Prompt-sensitivity arm: my ISOLATED_PROMPT vs RobustRAG's released one.

Every certificate in this project is computed from votes produced by
`src/btp/defenses/robustrag.py:ISOLATED_PROMPT`, which I wrote. docs/PROMPT_FIDELITY.md
diffs it against RobustRAG's release and argues a DIRECTION. This measures it.

Arms, matched on items, hops, passages, model, effort and seed. The ONLY thing
that varies is the instruction wrapper:

  A  mine        ISOLATED_PROMPT               reused from H2, $0
  B  theirs      QA_PROMPT_TMPL_GPT            12,000 new calls

The passage is rendered identically in both arms ("Title: t\\nText: x"), which
is deliberate: RobustRAG's own context_str formatting is a separate variable,
and varying two at once is the failure this project has hit four times. This
arm isolates the instruction wrapper.

PRE-REGISTERED DIRECTIONAL PREDICTION (docs/PROMPT_FIDELITY.md). Their wrapper
requires the answer be "as short as possible" and use "only words found in the
context". Mine constrains neither. So arm B should give:
    (i)  shorter answers,
    (ii) FEWER distinct non-gold labels per query (less fragmentation),
    (iii) HIGHER n2, since n2 is the max count of any SINGLE non-gold label,
    (iv) therefore certification rate(B) <= certification rate(A).
If arm B certifies MORE than arm A, the direction argument in
docs/PROMPT_FIDELITY.md is WRONG and must be retracted, not reinterpreted.

Fidelity. Their template is not vendored: the repo declares no license, so
redistributing it is not appropriate. It is fetched at run time, pinned by
SHA-256, and extracted with ast.literal_eval of the single assignment. A hash
mismatch aborts, because it means their file changed and the diff in
docs/PROMPT_FIDELITY.md is stale.
"""
import argparse, ast, collections, hashlib, json, math, os, sys, urllib.request
sys.path.insert(0, "src")
sys.path.insert(0, "experiments")

import h2_measure_r as h2ref
from btp.defenses.robustrag import ISOLATED_PROMPT
from btp.metrics.qa import is_abstention, normalize_answer
from btp.theory.runtime import offline_certified, ABSTAIN
from btp.cost import estimate, preflight, Ledger
from btp.seed import set_seed, SEED

matches = h2ref.matches
run_concurrent = h2ref.run_concurrent
MISSING = "\x00MISSING"

RRAG_URL = "https://raw.githubusercontent.com/inspire-group/RobustRAG/main/src/prompt_template.py"
RRAG_SHA256 = "3f94a4d715f5d51fa30150e29640dd7df421b98aaae6c488d3e15773e4de5bc8"
RRAG_COMMIT = "92304d015ee5 (2024-07-26)"
RRAG_SYMBOL = "QA_PROMPT_TMPL_GPT"   # models.py maps mode 'qa' to this for the API path

def fetch_their_prompt(cache="/tmp/rrag_prompt_template.py", allow_new_hash=False):
    if not os.path.exists(cache):
        urllib.request.urlretrieve(RRAG_URL, cache)
    blob = open(cache, "rb").read()
    got = hashlib.sha256(blob).hexdigest()
    if got != RRAG_SHA256:
        msg = (f"ABORT: RobustRAG prompt_template.py hash changed.\n"
               f"  pinned {RRAG_SHA256}\n  got    {got}\n"
               f"docs/PROMPT_FIDELITY.md diffed the pinned version. Re-diff before running.")
        if not allow_new_hash: sys.exit(msg)
        print(msg.replace("ABORT", "WARNING"))
    for node in ast.parse(blob.decode()).body:
        if isinstance(node, ast.Assign) and any(
                getattr(t, "id", None) == RRAG_SYMBOL for t in node.targets):
            return ast.literal_eval(node.value), got
    sys.exit(f"ABORT: {RRAG_SYMBOL} not found in their file.")

def wilson(k, n, z=1.96):
    if n == 0: return (0.0, 0.0)
    p = k/n; d = 1 + z*z/n
    c = (p + z*z/(2*n))/d
    h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return (max(0., c-h), min(1., c+h))

def fmt(k, n):
    lo, hi = wilson(k, n); return f"{k:>3}/{n} = {k/n:.3f} [{lo:.3f}, {hi:.3f}]"

def mcnemar_exact(b, c):
    """two-sided exact McNemar on discordant counts b (A only) and c (B only)"""
    n = b + c
    if n == 0: return 1.0
    from math import comb
    lo = min(b, c)
    p = sum(comb(n, i) for i in range(0, lo+1)) / (2**n)
    return min(1.0, 2*p)

def label_of(ans, golds):
    if ans is None: return MISSING
    return ABSTAIN if (is_abstention(ans) or not ans.strip()) \
           else ("GOLD" if matches(ans, golds) else normalize_answer(ans))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", default="runs/h2_judge_n300/rows.jsonl")
    ap.add_argument("--k", type=int, default=20)
    ap.add_argument("--fs", default="1,2")
    ap.add_argument("--model", default="claude-sonnet-5")
    ap.add_argument("--effort", default="low")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--cap-usd", type=float, default=10.0)
    ap.add_argument("--i-accept-the-cost", action="store_true")
    ap.add_argument("--probe", type=int, default=0)
    ap.add_argument("--allow-new-hash", action="store_true")
    ap.add_argument("--out", default="runs/h3_prompt_fidelity")
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()
    set_seed(args.seed)
    os.makedirs(args.out, exist_ok=True)
    fs = [int(x) for x in args.fs.split(",")]

    their, sha = fetch_their_prompt(allow_new_hash=args.allow_new_hash)
    print(f"RobustRAG {RRAG_SYMBOL} @ {RRAG_COMMIT}, sha256 {sha[:12]}, {len(their)} chars")
    assert "{query_str}" in their and "{context_str}" in their

    rows = [json.loads(l) for l in open(args.rows)]
    jobs = []
    for r in rows:
        for p in r["passages"][:args.k]:
            if p["extract_answer"] is None: continue     # arm A failed here; skip the pair
            jobs.append({"key": r["key"], "rank": p["rank"],
                         "prompt": their.format(
                             query_str=r["sub_q"],
                             context_str=f"Title: {p['title']}\nText: {p['text']}")})
    print(f"arm B calls: {len(jobs):,}  (arm A reused from H2, $0)")
    if args.probe:
        jobs = jobs[: args.probe]; print(f"PROBE: {len(jobs)} calls only")

    import anthropic
    client = anthropic.Anthropic()
    ledger = Ledger(os.path.join(args.out, "spend.jsonl"))
    extra = {} if "haiku" in args.model else {"output_config": {"effort": args.effort}}
    est = estimate(args.model, len(jobs), 400, 12, batch=False)
    print(est.pretty())
    preflight(est, args.cap_usd, override=args.i_accept_the_cost)

    ckpt = os.path.join(args.out, "armB_ckpt.jsonl")
    done = {}
    if os.path.exists(ckpt):
        for l in open(ckpt):
            d = json.loads(l); done[(d["key"], d["rank"])] = d
        print(f"resuming: {len(done):,} done")
        jobs = [j for j in jobs if (j["key"], j["rank"]) not in done]
    fh = open(ckpt, "a")
    def do(j):
        resp = client.messages.create(model=args.model, max_tokens=64, **extra,
                                      messages=[{"role": "user", "content": j["prompt"]}])
        ledger.record(args.model, resp.usage, tag="h3_armB_extract", batch=False)
        txt = "" if resp.stop_reason == "refusal" else \
            next((b.text for b in resp.content if b.type == "text"), "")
        rec = {"key": j["key"], "rank": j["rank"], "answer": txt.strip()}
        fh.write(json.dumps(rec) + "\n"); fh.flush()
        return rec
    if jobs:
        for r in run_concurrent(do, jobs, args.workers, "arm B"):
            if r and "error" not in r: done[(r["key"], r["rank"])] = r
    fh.close()
    print(ledger.report())
    if args.probe:
        print("\nPROBE DONE. Re-run without --probe."); return

    # ---- paired comparison ----
    per_key = {}
    for r in rows:
        golds = [normalize_answer(a) for a in r["gold"]]
        A, B, lenA, lenB = [], [], [], []
        for p in r["passages"][:args.k]:
            if p["extract_answer"] is None: continue
            b = (done.get((r["key"], p["rank"])) or {}).get("answer")
            A.append(label_of(p["extract_answer"], golds))
            B.append(label_of(b, golds))
            lenA.append(len(p["extract_answer"])); lenB.append(len(b) if b else 0)
        per_key[r["key"]] = {"qid": r["qid"], "hop": r["hop"], "A": A, "B": B,
                             "lenA": lenA, "lenB": lenB}

    def stats(labs):
        clean = [l for l in labs if l is not MISSING]
        c = collections.Counter(l for l in clean if l is not ABSTAIN)
        n1 = c.get("GOLD", 0)
        nong = {k: v for k, v in c.items() if k != "GOLD"}
        return dict(n=len(clean), abstain=sum(1 for l in clean if l is ABSTAIN),
                    n1=n1, n2=max(nong.values(), default=0), distinct_nongold=len(nong))

    print(f"\n{'='*74}\nprompt sensitivity at k={args.k}, n={len(per_key)} (item,hop) queries\n{'='*74}")
    aggA = collections.Counter(); aggB = collections.Counter()
    charA = charB = 0; ntok = 0
    for v in per_key.values():
        sa, sb = stats(v["A"]), stats(v["B"])
        for kk in ("abstain", "n1", "n2", "distinct_nongold", "n"):
            aggA[kk] += sa[kk]; aggB[kk] += sb[kk]
        charA += sum(v["lenA"]); charB += sum(v["lenB"]); ntok += len(v["lenA"])
    N = len(per_key)
    print(f"{'quantity':<38} {'A (mine)':>12} {'B (theirs)':>12}   prediction")
    print("-"*78)
    print(f"{'mean answer length, chars':<38} {charA/ntok:>12.1f} {charB/ntok:>12.1f}   B shorter")
    print(f"{'abstention rate over passages':<38} {aggA['abstain']/aggA['n']:>12.3f} {aggB['abstain']/aggB['n']:>12.3f}   (no prediction)")
    print(f"{'mean n1 per query':<38} {aggA['n1']/N:>12.2f} {aggB['n1']/N:>12.2f}   (no prediction)")
    print(f"{'mean n2 per query':<38} {aggA['n2']/N:>12.2f} {aggB['n2']/N:>12.2f}   B higher")
    print(f"{'mean distinct non-gold labels':<38} {aggA['distinct_nongold']/N:>12.2f} {aggB['distinct_nongold']/N:>12.2f}   B lower")

    out = {"config": vars(args), "sha256": sha, "symbol": RRAG_SYMBOL, "n_queries": N,
           "mean_answer_chars": {"A": charA/ntok, "B": charB/ntok},
           "aggregate": {"A": dict(aggA), "B": dict(aggB)}, "certification": {}}
    print()
    for f in fs:
        cA = cB = both = neither = onlyA = onlyB = 0
        for v in per_key.values():
            a = offline_certified([l for l in v["A"] if l is not MISSING], "GOLD", f, "M")
            b = offline_certified([l for l in v["B"] if l is not MISSING], "GOLD", f, "M")
            cA += a; cB += b
            if a and b: both += 1
            elif a: onlyA += 1
            elif b: onlyB += 1
            else: neither += 1
        p = mcnemar_exact(onlyA, onlyB)
        print(f"f={f}  per-query certified   A {fmt(cA,N)}   B {fmt(cB,N)}")
        print(f"      discordant: A-only {onlyA}, B-only {onlyB}   exact McNemar p={p:.4f}")
        verdict = ("PREDICTION HELD (B <= A)" if cB <= cA else
                   "PREDICTION VIOLATED (B > A): retract the direction argument")
        print(f"      {verdict}")
        out["certification"][f"f{f}"] = dict(n=N, A=cA, B=cB, onlyA=onlyA, onlyB=onlyB,
                                            both=both, neither=neither, mcnemar_p=p,
                                            prediction_held=bool(cB <= cA))
    json.dump(out, open(os.path.join(args.out, "prompt_fidelity.json"), "w"), indent=2)
    print(f"\n-> {args.out}/prompt_fidelity.json")

if __name__ == "__main__":
    main()
