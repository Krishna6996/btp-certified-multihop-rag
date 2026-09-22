"""H4a: does retrieval DEPTH lift judged support, or only string matches?

WHY THIS DECIDES THE PAPER. The Tier 0 rule fired (median r_ret < 3 on both
hops, no asymmetry), so E7 is the critical path and the candidate paper is
"Where Certificates Cannot Live". But that title is conditioned on "retrieval
does not lift r_ret", which is UNMEASURED: H2 capped the judge at k_llm=20.

What IS measured is that r_string keeps rising with depth (bridge 0.443 -> 0.583,
final 0.457 -> 0.713 from k=20 to k=100). If judged support rises with it, depth
is a real lever and the paper is constructive. If r_string rises while r_judge
flattens, then deeper retrieval is adding name collisions rather than evidence,
which is a sharper and more useful negative result than "redundancy is low".

DESIGN. Judge ranks 20..99 for a subsample, and REUSE the existing rank 0..19
judgments from runs/h2_judge_n300 so the curve is continuous and no passage is
judged twice. Judge model is held at claude-opus-5, identical to H2, or the
k<=20 and k>20 halves of the curve would not be comparable.

ARMS DIFFER IN: k only. Same index, same queries, same judge model, same prompt,
same gold strings, same items.
"""
import argparse, collections, concurrent.futures as cf, json, math, os, sys, threading
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from btp.seed import set_seed, SEED                              # noqa: E402
from btp.cost import estimate, preflight, Ledger                 # noqa: E402
from btp.io import read_jsonl, write_jsonl                       # noqa: E402

JUDGE_PROMPT = """Question: {question}
Proposed answer: {answer}

Passage:
{passage}

Does this passage, BY ITSELF, state or directly imply that the proposed answer
is the answer to the question? Say true only if the passage itself contains that
information. Do not use outside knowledge."""
JUDGE_SCHEMA = {"type": "object", "properties": {"supports": {"type": "boolean"}},
                "required": ["supports"], "additionalProperties": False}
_lock = threading.Lock()


def wilson(k, n, z=1.96):
    if n == 0: return (float("nan"), float("nan"))
    p = k/n; den = 1 + z*z/n
    c = (p + z*z/(2*n))/den
    hw = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/den
    return (max(0.0, c-hw), min(1.0, c+hw))


def run_concurrent(fn, jobs, workers, desc):
    out = [None]*len(jobs); done = 0
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(fn, j): i for i, j in enumerate(jobs)}
        for fut in cf.as_completed(futs):
            i = futs[fut]
            try: out[i] = fut.result()
            except Exception as e: out[i] = {"error": f"{type(e).__name__}: {e}"}
            with _lock:
                done += 1
                if done % 500 == 0 or done == len(jobs):
                    print(f"  {desc}: {done}/{len(jobs)}", flush=True)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", default="runs/h2_judge_n300/rows.jsonl")
    ap.add_argument("--n-items", type=int, default=50)
    ap.add_argument("--k-from", type=int, default=20)
    ap.add_argument("--k-to", type=int, default=100)
    ap.add_argument("--judge-model", default="claude-opus-5")
    ap.add_argument("--effort", default="low")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--cap-usd", type=float, default=30.0)
    ap.add_argument("--i-accept-the-cost", action="store_true")
    ap.add_argument("--out", default="runs/h4a_depth")
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()
    set_seed(args.seed)
    os.makedirs(args.out, exist_ok=True)

    rows = read_jsonl(args.rows)
    qids, seen = [], set()
    for r in rows:
        if r["qid"] not in seen:
            seen.add(r["qid"]); qids.append(r["qid"])
    keep = set(qids[: args.n_items])
    sub = [r for r in rows if r["qid"] in keep]
    print(f"{len(keep)} items -> {len(sub)} (item,hop) queries "
          f"(first {args.n_items} in the SAME filter and order as H2)")

    jobs = []
    for r in sub:
        for p in r["passages"][args.k_from: args.k_to]:
            if p.get("judge") is not None:
                continue                      # never judge the same passage twice
            jobs.append({"key": r["key"], "rank": p["rank"],
                         "prompt": JUDGE_PROMPT.format(question=r["sub_q"],
                                                       answer=r["gold"][0],
                                                       passage=f"Title: {p['title']}\nText: {p['text']}")})
    print(f"{len(jobs)} NEW judge calls (ranks {args.k_from}..{args.k_to-1}); "
          f"ranks 0..{args.k_from-1} reused from H2")
    est = estimate(args.judge_model, len(jobs), 320, 10, batch=False)
    preflight(est, args.cap_usd, override=args.i_accept_the_cost)

    import anthropic
    client = anthropic.Anthropic()
    ledger = Ledger(os.path.join(args.out, "spend.jsonl"))
    extra = {} if "haiku" in args.judge_model else {"effort": args.effort}

    def do(j):
        oc = {**extra, "format": {"type": "json_schema", "schema": JUDGE_SCHEMA}}
        resp = client.messages.create(model=args.judge_model, max_tokens=32,
                                      output_config=oc,
                                      messages=[{"role": "user", "content": j["prompt"]}])
        ledger.record(args.judge_model, resp.usage, tag="h4a_judge", batch=False)
        if resp.stop_reason == "refusal":
            return {"key": j["key"], "rank": j["rank"], "supports": False, "refusal": True}
        txt = next((b.text for b in resp.content if b.type == "text"), "{}")
        try: v = bool(json.loads(txt).get("supports", False))
        except json.JSONDecodeError: v = False
        return {"key": j["key"], "rank": j["rank"], "supports": v}

    res = run_concurrent(do, jobs, args.workers, "H4a")
    new = {(r["key"], r["rank"]): r["supports"]
           for r in res if r and "error" not in r and "supports" in r}
    errs = sum(1 for r in res if not r or "error" in r)
    print(f"\n{len(new)} judgments, {errs} errors")
    write_jsonl(os.path.join(args.out, "judgments.jsonl"),
                [{"key": k[0], "rank": k[1], "supports": v} for k, v in new.items()])
    print(ledger.report())

    ks = [20, 30, 50, 75, 100]
    print(f"\n=== r_judge as a function of depth (judge held at {args.judge_model}) ===")
    print(f"  {'hop':>3} {'k':>4} {'n':>4} {'median':>7} {'mean':>6} {'frac>=3':>8} {'95% CI':>16}")
    out = {"config": vars(args), "n_items": len(keep), "curve": []}
    for hop in (0, 1):
        hr = [r for r in sub if r["hop"] == hop]
        for k in ks:
            vals = []
            for r in hr:
                c = 0
                for p in r["passages"][:k]:
                    j = p.get("judge")
                    if j is None:
                        j = new.get((r["key"], p["rank"]))
                    c += bool(j)
                vals.append(c)
            n = len(vals); ge = sum(1 for v in vals if v >= 3)
            lo, hi = wilson(ge, n)
            sv = sorted(vals)
            rec = {"hop": hop, "k": k, "n": n, "median": sv[n//2],
                   "mean": sum(vals)/n, "frac_ge3": ge/n, "ci": [lo, hi]}
            out["curve"].append(rec)
            print(f"  {hop:>3} {k:>4} {n:>4} {sv[n//2]:>7} {sum(vals)/n:>6.2f} "
                  f"{ge/n:>8.3f} [{lo:.3f},{hi:.3f}]")

    # also: what fraction of ranks 20..99 are judged supporting vs ranks 0..19?
    print(f"\n=== marginal yield: are deep ranks adding evidence or collisions? ===")
    for lo_, hi_, lab in ((0, 20, "ranks 0-19 (H2)"), (20, 100, "ranks 20-99 (new)")):
        tot = sup = strhit = 0
        for r in sub:
            for p in r["passages"][lo_:hi_]:
                j = p.get("judge")
                if j is None: j = new.get((r["key"], p["rank"]))
                if j is None: continue
                tot += 1; sup += bool(j); strhit += bool(p.get("string_hit"))
        if tot:
            print(f"  {lab:<18} n={tot:>6}  judged supporting {sup/tot:.3f}  "
                  f"string-hit {strhit/tot:.3f}  precision(support|string) "
                  f"{'n/a' if not strhit else f'{sup/strhit:.3f}'}")
            out.setdefault("marginal", []).append(
                {"range": lab, "n": tot, "frac_supporting": sup/tot,
                 "frac_string_hit": strhit/tot})

    os.makedirs("results/h4a", exist_ok=True)
    json.dump(out, open("results/h4a/depth_curve.json", "w"), indent=1, default=str)
    print("\n-> results/h4a/depth_curve.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
