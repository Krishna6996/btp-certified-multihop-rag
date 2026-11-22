"""A3: RobustRAG's keyword certificate on 2WikiMultihopQA at k = 50, the row Table 2 lacks.

Preregistered in logs/RESEARCH_LOG.md (A3-KW-PREREG). Same reimplementation and rules as
n3b_keyword_recertify.py: each hop enumerates its own word lists, each exact prompt has one
answer (the first saved), and a hop stops at its first incorrect answer.

    PYTHONPATH=src .venv-api/bin/python experiments/a3_keyword_k50.py --dry
    PYTHONPATH=src bash scripts/with_env.sh .venv-api/bin/python experiments/a3_keyword_k50.py
"""
import argparse, itertools, json, sys
sys.path.insert(0, "src"); sys.path.insert(0, "experiments")
import n3b_keyword_recertify as N
from btp import batch as B
from btp.cost import Ledger, estimate, preflight

K = 50
ROWS, ANS = "runs/w1_twowiki/rows.jsonl", "runs/w1_twowiki/answers_by_key.jsonl"
OUTFILE = "results/h2/n3_keyword_cert_k50_2wiki.json"
SPEND = "runs/n3b_keyword/spend_a3.jsonl"


def ask(prompts, cache, ledger, tag, cap):
    items = [p for p in dict.fromkeys(prompts) if p not in cache]
    if not items:
        return
    calls = [B.BatchCall(f"a{tag}r{i}", N.HINT_T.format(query_str=q, hints=h), 48) for i, (q, h) in enumerate(items)]
    preflight(estimate(N.MODEL, len(calls), N.TOKENS[0], N.TOKENS[1], batch=True), max(0.0, cap - ledger.total()))
    bid = B.submit(calls, N.MODEL, effort="low")
    json.dump({c.custom_id: list(i) for c, i in zip(calls, items)}, open(f"{N.OUT}/ids_{bid}.json", "w"))
    print(f"submitted {bid}: {len(calls):,}", flush=True)
    B.wait(bid, poll_seconds=30)
    out = B.collect(bid, ledger=ledger, model=N.MODEL, tag="a3_keyword_k50")
    B.save(f"{N.OUT}/raw_{bid}.jsonl", out)
    print(B.failure_report(out), flush=True)
    idm = json.load(open(f"{N.OUT}/ids_{bid}.json"))
    with open(f"{N.OUT}/answers.jsonl", "a") as fh:
        for cid, o in out.items():
            if o.status == "succeeded" or o.error == "refusal":
                q, h = idm[cid]
                cache.setdefault((q, h), o.text or "")
                fh.write(json.dumps({"q": q, "hints": h, "answer": o.text or ""}) + "\n")
    miss = [p for p in items if p not in cache]
    if miss:
        sys.exit(f"{len(miss)} prompts did not return an answer; rerun to resume")


def main(a):
    ans = {(d["key"], d["rank"]): d["answer"] for d in map(json.loads, open(ANS))}
    P = [N.plan_row(r, ans, K) for r in map(json.loads, open(ROWS))]
    cache = N.load_cache()
    first = [(p["q"], p["clean_hints"]) for p in P if p["live"] >= 1]
    new_clean = len({x for x in first if x not in cache})
    print(f"{len(P)} hops; clean word lists not yet answered: {new_clean}", flush=True)
    if a.dry:
        worst = sum(2 ** len(p["added"]) for p in P if p["gate"] and len(p["added"]) <= 14)
        print(f"worst case {worst:,} word lists before stopping at the first wrong answer", flush=True)
        print(estimate(N.MODEL, new_clean + worst, N.TOKENS[0], N.TOKENS[1], batch=True).pretty())
        return
    ledger = Ledger(SPEND)
    ask(first, cache, ledger, "c", a.cap)
    state = {}
    for p in P:
        if p["live"] >= 1 and N.correct(cache[(p["q"], p["clean_hints"])], p["gold"]) and p["gate"] and len(p["added"]) <= 14:
            state[p["key"]] = {"p": p, "gen": N.subsets(list(p["added"])), "ok": True, "done": False}
    print(f"{len(state)} hops to certify", flush=True)
    for rnd, size in enumerate(N.ROUNDS):
        wanted = {}
        for key, s in state.items():
            if s["done"] or not s["ok"]:
                continue
            chunk = list(itertools.islice(s["gen"], size))
            if not chunk:
                s["done"] = True
                continue
            wanted[key] = [(s["p"]["q"], N.join_hints(s["p"]["base"] + x)) for x in chunk]
        print(f"round {rnd + 1} (up to {size} lists per hop): {len(wanted)} hops", flush=True)
        if not wanted:
            break
        ask([x for v in wanted.values() for x in v], cache, ledger, str(rnd), a.cap)
        for key, prs in wanted.items():
            if any(not N.correct(cache[x], state[key]["p"]["gold"]) for x in prs):
                state[key]["ok"] = False
    print(ledger.report(), flush=True)
    cert = {p["key"]: bool(p["key"] in state and state[p["key"]]["ok"]) for p in P}
    clean_ok = {p["key"]: N.correct(cache[(p["q"], p["clean_hints"])], p["gold"]) for p in P if p["live"] >= 1}
    items = sorted({p["qid"] for p in P})
    e2e = sum(1 for q in items if cert[f"{q}|0"] and cert[f"{q}|1"])
    json.dump({"k": K, "f": N.F, "e2e": e2e, "n": len(items), "cert": cert, "clean_ok": clean_ok}, open(OUTFILE, "w"), indent=1)
    print(f"2WikiMultihopQA keyword k=50: certified hops {sum(cert.values())}, end to end {e2e}/{len(items)} = {e2e / len(items):.3f}", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--cap", type=float, default=6.0)
    main(ap.parse_args())
