"""E7 / H4: does certification-aware retrieval lift judged support at MATCHED k?

WHY THIS IS A DIFFERENT EXPERIMENT FROM H4a. H4a extended ONE query deeper.
This ADDS queries: Weller et al. (EACL 2024) raise retrieved redundancy by
generating augmented queries, retrieving for each, and merging. Those are
different interventions and H4a's result does not predict this one. S19 noted
explicitly that rewording one query is not augmentation.

THE ATTACKER-BUDGET ARGUMENT this tests. The attacker publishes f UNIQUE
documents. Merging several queries and de-duplicating by passage id grows the
benign supporting set while the attacker still holds only f distinct documents,
so benign votes should rise faster than attacker votes. That is the mechanism;
this measures the benign half.

MATCHED-k IS THE WHOLE DESIGN. Comparing a merged pool of 5 x top-20 against a
single top-20 would confound augmentation with depth, which is exactly the
mistake H4a already covers. So both arms are judged on EXACTLY k passages:

  arm SINGLE : top-k of the original sub-question
  arm FUSED  : top-k of the RRF-fused merge of {original + n_aug rewrites}

ARMS DIFFER IN: the query set feeding retrieval. Same index, same k, same judge
model (claude-opus-5, as H2 and H4a), same prompt, same gold strings, same items.

RRF (reciprocal rank fusion) is the standard parameter-free fusion rule:
score(p) = sum over queries of 1/(60 + rank_q(p)). Stated because the choice of
fusion rule is a free parameter and a different one would give different numbers.

Judgments already made in H2 (ranks 0-19) and H4a (ranks 20-99) are REUSED
wherever a fused passage was already judged for that query, so the only new cost
is genuinely new passages.
"""
import argparse, collections, concurrent.futures as cf, json, math, os, sys, threading
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from btp.seed import set_seed, SEED                              # noqa: E402
from btp.cost import estimate, preflight, Ledger                 # noqa: E402
from btp.io import read_jsonl, write_jsonl                       # noqa: E402
from btp.retrieval.dense_index import FTS5Index                  # noqa: E402
from btp.metrics.qa import normalize_answer                      # noqa: E402

AUG_PROMPT = """Rewrite this search query in {n} different ways that would find
passages answering the same question. Vary the wording and the entity phrasing.
Keep each rewrite short, like a search query, not a sentence.

Query: {q}

Output one rewrite per line, nothing else."""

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
                if done % 200 == 0 or done == len(jobs):
                    print(f"  {desc}: {done}/{len(jobs)}", flush=True)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", default="runs/h2_judge_n300/rows.jsonl")
    ap.add_argument("--h4a", default="runs/h4a_depth/judgments.jsonl")
    ap.add_argument("--db", default="data/wiki/psgs_fts5.db")
    ap.add_argument("--n-items", type=int, default=50)
    ap.add_argument("--k", type=int, default=20)
    ap.add_argument("--n-aug", type=int, default=5)
    ap.add_argument("--retrieve-k", type=int, default=50, help="per-query depth before fusion")
    ap.add_argument("--aug-model", default="claude-sonnet-5")
    ap.add_argument("--judge-model", default="claude-opus-5")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--cap-usd", type=float, default=20.0)
    ap.add_argument("--i-accept-the-cost", action="store_true")
    ap.add_argument("--out", default="runs/e7_aug")
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()
    set_seed(args.seed)
    os.makedirs(args.out, exist_ok=True)

    rows = read_jsonl(args.rows)
    qids, seen = [], set()
    for r in rows:
        if r["qid"] not in seen: seen.add(r["qid"]); qids.append(r["qid"])
    keep = set(qids[: args.n_items])
    sub = [r for r in rows if r["qid"] in keep]
    print(f"{len(keep)} items -> {len(sub)} queries (same order as H2/H4a)")

    # reuse every judgment already paid for
    known = {}
    for r in sub:
        for p in r["passages"]:
            if p.get("judge") is not None:
                known[(r["key"], str(p["pid"]))] = bool(p["judge"])
    if os.path.exists(args.h4a):
        rank2pid = {(r["key"], p["rank"]): str(p["pid"]) for r in sub for p in r["passages"]}
        for j in read_jsonl(args.h4a):
            pid = rank2pid.get((j["key"], j["rank"]))
            if pid: known[(j["key"], pid)] = bool(j["supports"])
    print(f"{len(known)} judgments reused from H2 + H4a")

    import anthropic
    client = anthropic.Anthropic()
    ledger = Ledger(os.path.join(args.out, "spend.jsonl"))

    # ---- stage 1: augmented queries ----
    print(f"\nstage 1: {len(sub)} augmentation calls ({args.n_aug} rewrites each)")
    def do_aug(r):
        resp = client.messages.create(
            model=args.aug_model, max_tokens=256,
            output_config={"effort": "low"},
            messages=[{"role": "user", "content": AUG_PROMPT.format(n=args.n_aug, q=r["sub_q"])}])
        ledger.record(args.aug_model, resp.usage, tag="e7_aug", batch=False)
        txt = next((b.text for b in resp.content if b.type == "text"), "")
        outs = [l.strip(" -•\t") for l in txt.splitlines() if l.strip()][: args.n_aug]
        return {"key": r["key"], "augs": outs}
    augs = {a["key"]: a["augs"] for a in run_concurrent(do_aug, sub, args.workers, "aug")
            if a and "error" not in a}
    print(f"  got rewrites for {len(augs)}/{len(sub)} queries")

    # ---- stage 2: retrieve + RRF fuse (local, free) ----
    print(f"\nstage 2: retrieval, {1+args.n_aug} queries x {len(sub)} (local FTS5)")
    idx = FTS5Index(args.db)
    fused_pool = {}
    for i, r in enumerate(sub, 1):
        qs = [r["sub_q"]] + augs.get(r["key"], [])
        rrf = collections.defaultdict(float); meta = {}
        for q in qs:
            hits = idx.search([q], args.retrieve_k)[0]
            for rank, h in enumerate(hits):
                rrf[str(h.pid)] += 1.0 / (60 + rank)
                meta[str(h.pid)] = (h.title, h.text)
        top = sorted(rrf.items(), key=lambda kv: (-kv[1], kv[0]))[: args.k]
        fused_pool[r["key"]] = [{"pid": p, "title": meta[p][0], "text": meta[p][1]}
                                for p, _ in top]
        if i % 20 == 0 or i == len(sub): print(f"  {i}/{len(sub)}", flush=True)

    # ---- stage 3: judge only NEW passages ----
    jobs = []
    for r in sub:
        for p in fused_pool[r["key"]]:
            if (r["key"], p["pid"]) in known: continue
            jobs.append({"key": r["key"], "pid": p["pid"],
                         "prompt": JUDGE_PROMPT.format(question=r["sub_q"], answer=r["gold"][0],
                                                       passage=f"Title: {p['title']}\nText: {p['text']}")})
    print(f"\nstage 3: {len(jobs)} NEW judge calls "
          f"({len(sub)*args.k - len(jobs)} of {len(sub)*args.k} fused slots reused)")
    est = estimate(args.judge_model, len(jobs), 320, 10, batch=False)
    preflight(est, args.cap_usd, override=args.i_accept_the_cost)

    def do_judge(j):
        resp = client.messages.create(
            model=args.judge_model, max_tokens=32,
            output_config={"effort": "low",
                           "format": {"type": "json_schema", "schema": JUDGE_SCHEMA}},
            messages=[{"role": "user", "content": j["prompt"]}])
        ledger.record(args.judge_model, resp.usage, tag="e7_judge", batch=False)
        if resp.stop_reason == "refusal":
            return {"key": j["key"], "pid": j["pid"], "supports": False}
        txt = next((b.text for b in resp.content if b.type == "text"), "{}")
        try: v = bool(json.loads(txt).get("supports", False))
        except json.JSONDecodeError: v = False
        return {"key": j["key"], "pid": j["pid"], "supports": v}

    for res in run_concurrent(do_judge, jobs, args.workers, "e7 judge"):
        if res and "error" not in res:
            known[(res["key"], res["pid"])] = res["supports"]
    print(ledger.report())

    # ---- compare at matched k ----
    out = {"config": vars(args), "per_hop": {}}
    print(f"\n=== E7: SINGLE vs FUSED at MATCHED k={args.k} (judge {args.judge_model}) ===")
    print(f"  {'hop':>3} {'arm':<7} {'n':>4} {'median':>7} {'mean':>6} {'frac>=3':>8} {'95% CI':>16}")
    detail = []
    for hop in (0, 1):
        hr = [r for r in sub if r["hop"] == hop]
        res_hop = {}
        for arm in ("single", "fused"):
            vals = []
            for r in hr:
                if arm == "single":
                    c = sum(1 for p in r["passages"][: args.k] if p.get("judge"))
                else:
                    c = sum(1 for p in fused_pool[r["key"]]
                            if known.get((r["key"], p["pid"])))
                vals.append(c)
            n = len(vals); ge = sum(1 for v in vals if v >= 3); sv = sorted(vals)
            lo, hi = wilson(ge, n)
            res_hop[arm] = {"n": n, "median": sv[n//2], "mean": sum(vals)/n,
                            "frac_ge3": ge/n, "ci": [lo, hi], "vals": vals}
            print(f"  {hop:>3} {arm:<7} {n:>4} {sv[n//2]:>7} {sum(vals)/n:>6.2f} "
                  f"{ge/n:>8.3f} [{lo:.3f},{hi:.3f}]")
        # paired sign test on r_judge
        a, b = res_hop["single"]["vals"], res_hop["fused"]["vals"]
        up = sum(1 for x, y in zip(a, b) if y > x); dn = sum(1 for x, y in zip(a, b) if y < x)
        m = up + dn
        from math import comb
        p = min(1.0, 2*sum(comb(m, i) for i in range(min(up, dn)+1))/2**m) if m else float("nan")
        print(f"      paired: fused higher {up}, lower {dn}, tie {len(a)-m}; sign test p={p:.3f}")
        res_hop["sign_test"] = {"up": up, "down": dn, "p": p}
        out["per_hop"][hop] = {k: {kk: vv for kk, vv in v.items() if kk != "vals"}
                               if isinstance(v, dict) else v for k, v in res_hop.items()}
        detail.append({"hop": hop, "single": a, "fused": b})

    write_jsonl(os.path.join(args.out, "paired.jsonl"), detail)
    os.makedirs("results/e7", exist_ok=True)
    json.dump(out, open("results/e7/augmentation.json", "w"), indent=1, default=str)
    print("\n-> results/e7/augmentation.json")
    print("\nMATCHED k, so this isolates augmentation from depth. BM25 only; a dense")
    print("retriever may respond differently to rewrites, which is the HPC arm.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
