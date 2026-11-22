"""T2 census, stage 2: read candidates, judge the correct votes, count independent sources per hop.

Registered in logs/RESEARCH_LOG.md (T2-PREREG, T2-AMEND, T2-AMEND-2). Two counts per hop:

    A_vote      distinct articles with a passage the isolated reader answers correctly
    A_grounded  the same, keeping only passages the independent judge accepts

The first is what a voting certificate consumes and includes votes from the model's
memory. The second is what "the corpus states this fact" means. Together they
bracket the corpus ceiling. Saved top-100 answers are reused, so A_vote can never
fall below what the saved runs measured.

Reader: RobustRAG's prompt (pinned, hash-checked), claude-sonnet-5, low effort, 64
tokens. Judge: the H2 judge unchanged (claude-opus-5, low effort, JSON schema, 32
tokens). Both through the Batch API. Candidates are read one passage per article
first, so a fixed number of reads reaches as many independent articles as possible.
The judge stops at 5 accepted articles for a hop (enough for f = 2).

    PYTHONPATH=src .venv-api/bin/python experiments/t2_census_read.py plan --report
    PYTHONPATH=src .venv-api/bin/python experiments/t2_census_read.py plan --per-hop 30
    PYTHONPATH=src bash scripts/with_env.sh .venv-api/bin/python experiments/t2_census_read.py run
    PYTHONPATH=src .venv-api/bin/python experiments/t2_census_read.py analyze
"""
import argparse, json, math, os, sqlite3, statistics, sys
sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import common_labels as cl
from h2_measure_r import JUDGE_PROMPT, JUDGE_SCHEMA
from h3_prompt_fidelity import fetch_their_prompt
from btp import batch as B
from btp.cost import Ledger, estimate, preflight

OUT = "runs/t2_census"
DB = "data/wiki/psgs_fts5.db"
READER, JUDGE = "claude-sonnet-5", "claude-opus-5"
READ_TOKENS, JUDGE_TOKENS = (384, 7), (532, 10)        # measured per call in W1 and H2
ANS, VERDICTS, STATE = f"{OUT}/reader_answers.jsonl", f"{OUT}/judge_verdicts.jsonl", f"{OUT}/batches.json"
NAMES = ("MuSiQue", "2WikiMultihopQA")


def load():
    recs = [json.loads(l) for l in open(f"{OUT}/candidates_v3.jsonl")]
    DS = {"MuSiQue": cl.musique(), "2WikiMultihopQA": cl.twowiki()}
    saved = {(n, k): {row: (t, lab) for row, t, lab in ds["lists"][k] if lab != cl.MISSING}
             for n, ds in DS.items() for q in ds["qids"] for k in ds["chain"][q]}
    judged = {}
    for l in open("runs/h2_judge_n300/rows.jsonl"):
        r = json.loads(l)
        judged[("MuSiQue", r["key"])] = {int(p["row"]): p["judge"] in (True, "True") for p in r["passages"][:20]}
    return recs, DS, saved, judged


def read_order(cands):
    """One passage per article first (articles in rank order), then second passages, and so on."""
    by, order = {}, []
    for row, t in cands:
        if t not in by:
            by[t] = []; order.append(t)
        by[t].append(row)
    out, depth = [], 0
    while True:
        level = [(by[t][depth], t) for t in order if depth < len(by[t])]
        if not level:
            return out
        out += level; depth += 1


def cmd_plan(a):
    recs, _, saved, _ = load()
    new = {(r["dataset"], r["key"]): [x for x in read_order(r["candidates"]) if x[0] not in saved[(r["dataset"], r["key"])]] for r in recs}
    if a.report:
        for c in (10, 15, 20, 25, 30, 40, 50, 60, 80, 100, 200):
            n = sum(min(len(v), c) for v in new.values())
            left = sum(len(v) > c for v in new.values())
            print(f"up to {c:3d} new reads per hop: {n:6,} reads, ${n * (READ_TOKENS[0] + 5 * READ_TOKENS[1]) / 1e6:6.2f} at Batch prices; hops with candidates left unread: {left}")
        return
    with open(f"{OUT}/plan.jsonl", "w") as fh:
        n = 0
        for r in recs:
            k = (r["dataset"], r["key"])
            for row, t in new[k][: a.per_hop]:
                fh.write(json.dumps({"dataset": k[0], "key": k[1], "row": row, "title": t, "sub_q": r["sub_q"]}) + "\n"); n += 1
    json.dump({"per_hop": a.per_hop, "reads": n}, open(f"{OUT}/plan_meta.json", "w"))
    print(f"{n:,} reads planned at up to {a.per_hop} per hop -> {OUT}/plan.jsonl")


def cmd_extend(a):
    """T2-AMEND-3: add every remaining candidate of hops below 3 voting articles to the plan."""
    recs, _, saved, _ = load()
    answers = load_answers()
    n = hops = 0
    with open(f"{OUT}/plan.jsonl", "a") as fh:
        for r in recs:
            votes = hop_votes(r, saved, answers)
            gold = {t for _, t, l in votes if l == "GOLD"}
            if len(gold) >= 3:
                continue
            read = {row for row, _, _ in votes}
            rem = [(row, t) for row, t in read_order(r["candidates"]) if row not in read and t not in gold]
            hops += bool(rem)
            for row, t in rem[: a.per_hop]:
                fh.write(json.dumps({"dataset": r["dataset"], "key": r["key"], "row": row, "title": t, "sub_q": r["sub_q"]}) + "\n"); n += 1
    print(f"{n:,} reads added to {OUT}/plan.jsonl for {hops} hops; ${n * (READ_TOKENS[0] + 5 * READ_TOKENS[1]) / 1e6:.2f} at Batch prices")


def state():
    return json.load(open(STATE)) if os.path.exists(STATE) else {"batches": []}


def save_state(s):
    json.dump(s, open(STATE, "w"), indent=1)


def run_batch(kind, calls, ids, model, tag, tokens, ledger, cap, output_format=None):
    """Submit one batch, record its id before waiting, return {id tuple: outcome}."""
    st = state()
    est = estimate(model, len(calls), tokens[0], tokens[1], batch=True)
    preflight(est, max(0.0, cap - ledger.total()))
    bid = B.submit(calls, model, effort="low", output_format=output_format)
    st["batches"].append({"id": bid, "kind": kind, "n": len(calls), "collected": False})
    save_state(st)
    json.dump({c.custom_id: i for c, i in zip(calls, ids)}, open(f"{OUT}/ids_{bid}.json", "w"))
    print(f"submitted {kind} batch {bid}: {len(calls):,} requests", flush=True)
    return collect_batch(bid, model, tag, ledger)


def collect_batch(bid, model, tag, ledger):
    B.wait(bid, poll_seconds=30)
    outcomes = B.collect(bid, ledger=ledger, model=model, tag=tag)
    B.save(f"{OUT}/raw_{bid}.jsonl", outcomes)
    print(B.failure_report(outcomes), flush=True)
    st = state()
    for b in st["batches"]:
        if b["id"] == bid:
            b["collected"] = True
    save_state(st)
    idmap = json.load(open(f"{OUT}/ids_{bid}.json"))
    return {tuple(idmap[c]): o for c, o in outcomes.items()}


def passage(cur, row):
    cur.execute("SELECT title, text FROM psgs WHERE rowid = ?", (row,))
    t, x = cur.fetchone()
    return t, f"Title: {t}\nText: {x}"


def load_answers():
    if not os.path.exists(ANS):
        return {}
    return {(d["dataset"], d["key"], d["row"]): d["answer"] for d in map(json.loads, open(ANS))}


def load_verdicts():
    if not os.path.exists(VERDICTS):
        return {}
    return {(d["dataset"], d["key"], d["row"]): d["supports"] for d in map(json.loads, open(VERDICTS))}


def store_answers(res):
    with open(ANS, "a") as fh:
        for (d, k, row), o in res.items():
            if o.status == "succeeded" or o.error == "refusal":       # a refusal is an abstention, as in the saved runs
                fh.write(json.dumps({"dataset": d, "key": k, "row": row, "answer": o.text or ""}) + "\n")


def store_verdicts(res):
    with open(VERDICTS, "a") as fh:
        for (d, k, row), o in res.items():
            if o.status == "succeeded" or o.error == "refusal":
                try:
                    val = bool(json.loads(o.text or "{}").get("supports", False))
                except json.JSONDecodeError:
                    val = False                                       # as in the H2 judge
                fh.write(json.dumps({"dataset": d, "key": k, "row": row, "supports": val}) + "\n")


def hop_votes(rec, saved, answers):
    """(row, title, label) for everything read on this hop: saved ranks first, then census reads."""
    name, key = rec["dataset"], rec["key"]
    out = [(row, t, lab) for row, (t, lab) in saved[(name, key)].items()]
    seen = {x[0] for x in out}
    for row, t in read_order(rec["candidates"]):
        if row in seen or (name, key, row) not in answers:
            continue
        out.append((row, t, cl._label(answers[(name, key, row)], rec["golds"], dates=name == "2WikiMultihopQA")))
    return out


def cmd_run(a):
    recs, _, saved, judged = load()
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True); cur = con.cursor()
    ledger = Ledger(f"{OUT}/spend.jsonl")
    for b in state()["batches"]:                                      # finish anything a previous process left running
        if not b["collected"]:
            print(f"resuming {b['kind']} batch {b['id']}", flush=True)
            res = collect_batch(b["id"], READER if b["kind"] == "read" else JUDGE,
                                "t2_census_read" if b["kind"] == "read" else "t2_census_judge", ledger)
            (store_answers if b["kind"] == "read" else store_verdicts)(res)
    their, sha = fetch_their_prompt()
    plan = [json.loads(l) for l in open(f"{OUT}/plan.jsonl")]
    if a.probe:
        plan = plan[: a.probe]
    for attempt in range(3):
        answers = load_answers()
        todo = [p for p in plan if (p["dataset"], p["key"], p["row"]) not in answers]
        if not todo:
            break
        calls, ids = [], []
        for i, p in enumerate(todo):
            _, ctx = passage(cur, p["row"])
            calls.append(B.BatchCall(f"a{attempt}r{i}", their.format(query_str=p["sub_q"], context_str=ctx), 64))
            ids.append([p["dataset"], p["key"], p["row"]])
        store_answers(run_batch("read", calls, ids, READER, "t2_census_read", READ_TOKENS, ledger, a.cap_read))
    answers = load_answers()
    print(f"reader answers: {len(answers):,} of {len(plan):,}; spent ${ledger.total():.2f}", flush=True)
    if a.probe:
        for p in plan[:8]:
            print(" ", p["sub_q"][:50], "|", p["title"][:30], "|", repr(answers.get((p["dataset"], p["key"], p["row"])))[:50])
        return
    by = {(r["dataset"], r["key"]): r for r in recs}
    for rnd in range(a.judge_rounds):
        verdicts = load_verdicts()
        calls, ids = [], []
        for k, rec in by.items():
            known = dict(judged.get(k, {}))
            votes = [x for x in hop_votes(rec, saved, answers) if x[2] == "GOLD"]
            known.update({row: verdicts[(k[0], k[1], row)] for row, _, _ in votes if (k[0], k[1], row) in verdicts})
            accepted = {t for row, t, _ in votes if known.get(row)}
            need = 5 - len(accepted)
            if need <= 0:
                continue
            picked, arts = [], set()
            for row, t, _ in votes:
                if row in known or t in accepted or t in arts:
                    continue
                picked.append((row, t)); arts.add(t)
                if len(picked) == need:
                    break
            for row, _ in picked:
                _, ctx = passage(cur, row)
                calls.append(B.BatchCall(f"j{rnd}c{len(calls)}", JUDGE_PROMPT.format(question=rec["sub_q"], answer=rec["golds"][0], passage=ctx), 32))
                ids.append([k[0], k[1], row])
        if not calls:
            print(f"judge finished after {rnd} rounds", flush=True)
            break
        print(f"judge round {rnd + 1}: {len(calls):,} passages", flush=True)
        store_verdicts(run_batch("judge", calls, ids, JUDGE, "t2_census_judge", JUDGE_TOKENS, ledger, a.cap_total,
                                 output_format={"type": "json_schema", "schema": JUDGE_SCHEMA}))
    print(ledger.report())


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def cmd_analyze(a):
    recs, DS, saved, judged = load()
    answers, verdicts = load_answers(), load_verdicts()
    if a.firstpass:                                                   # the reads registered in T2-AMEND-2, before the bracket was closed
        first = {(d["dataset"], d["key"], d["row"]) for d in map(json.loads, open(f"{OUT}/plan_firstpass.jsonl"))}
        answers = {k: v for k, v in answers.items() if k in first}
    planned = {}
    for p in map(json.loads, open(f"{OUT}/plan.jsonl")):
        planned.setdefault((p["dataset"], p["key"]), set()).add(p["row"])
    hop = {}
    for rec in recs:
        k = (rec["dataset"], rec["key"])
        votes = hop_votes(rec, saved, answers)
        known = dict(judged.get(k, {}))
        known.update({row: verdicts[(k[0], k[1], row)] for row, _, _ in votes if (k[0], k[1], row) in verdicts})
        gold = [(row, t) for row, t, lab in votes if lab == "GOLD"]
        top10 = {t for row, t, lab in DS[k[0]]["lists"][k[1]][:10] if lab == "GOLD" and known.get(row)}
        top100 = {t for row, t, lab in DS[k[0]]["lists"][k[1]][:100] if lab == "GOLD" and known.get(row)}
        grounded = {t for row, t in gold if known.get(row)}
        read = {row for row, _, _ in votes}
        gold_arts = {t for _, t in gold}                              # a further passage of these articles adds no article
        unread = sum(1 for row, t in rec["candidates"] if row not in read and t not in gold_arts) + max(0, rec["n_candidates"] - len(rec["candidates"]))
        hop[k] = {"N_vote": len(gold), "A_vote": len({t for _, t in gold}), "A_grounded": len(grounded),
                  "A_grounded_top10": len(top10), "A_grounded_top100": len(top100),
                  "unjudged_gold": sum(row not in known for row, _ in gold), "unread_candidates": unread}
    t1 = json.load(open("results/h2/t1_lookahead_dedup.json"))
    res = {"hops": {f"{n}|{k}": v for (n, k), v in hop.items()}, "summary": {}}
    for name in NAMES:
        ds = DS[name]; qs = ds["qids"]; n = len(qs)
        keys = [k for q in qs for k in ds["chain"][q]]
        H = [hop[(name, k)] for k in keys]
        chain = lambda f: sum(all(f(hop[(name, k)]) for k in ds["chain"][q]) for q in qs)
        s = {"hops": len(H), "questions": n}
        for lab, fld in (("vote", "A_vote"), ("grounded", "A_grounded")):
            s[f"{lab}_dist"] = {str(i): sum(h[fld] == i for h in H) for i in range(5)} | {">=5": sum(h[fld] >= 5 for h in H)}
            s[f"{lab}_median"] = statistics.median(h[fld] for h in H)
            s[f"{lab}_hop_le2"] = sum(h[fld] <= 2 for h in H) / len(H)
            for t in (2, 3, 5):
                c = chain(lambda h: h[fld] >= t)
                s[f"{lab}_chain_ge{t}"] = c / n; s[f"{lab}_chain_ge{t}_ci"] = wilson(c, n)
        s["unresolved_hops_vote_lt3"] = sum(h["A_vote"] < 3 and h["unread_candidates"] > 0 for h in H)
        s["upper_chain_ge3"] = chain(lambda h: h["A_vote"] >= 3 or h["unread_candidates"] > 0) / n
        s["grounded_chain_ge3_in_top10"] = chain(lambda h: h["A_grounded_top10"] >= 3) / n
        s["grounded_chain_ge3_in_top100"] = chain(lambda h: h["A_grounded_top100"] >= 3) / n
        s["achieved_one_vote_modelM_k50"] = t1[name]["dec|D_M|k50"]
        res["summary"][name] = s
        print(f"\n{name}: {len(H)} hops, {n} questions")
        for lab in ("vote", "grounded"):
            print(f"  {lab:8s} articles per hop {s[lab + '_dist']}, median {s[lab + '_median']}; hops with <= 2: {s[lab + '_hop_le2']:.3f}")
            print(f"           both hops >= 2: {s[lab + '_chain_ge2']:.3f}; >= 3: {s[lab + '_chain_ge3']:.3f} {tuple(round(x, 3) for x in s[lab + '_chain_ge3_ci'])}; >= 5: {s[lab + '_chain_ge5']:.3f}")
        print(f"  hops under 3 voting articles with candidates left unread: {s['unresolved_hops_vote_lt3']}; chain share if all of those reached 3: {s['upper_chain_ge3']:.3f}")
        print(f"  both hops >= 3 grounded articles inside BM25's top 10: {s['grounded_chain_ge3_in_top10']:.3f}; top 100: {s['grounded_chain_ge3_in_top100']:.3f}; achieved (one vote per article, model M, k = 50): {s['achieved_one_vote_modelM_k50']:.3f}")
    json.dump(res, open("results/h2/t2_census_firstpass.json" if a.firstpass else "results/h2/t2_census.json", "w"), indent=1)
    mu, tw = res["summary"]["MuSiQue"], res["summary"]["2WikiMultihopQA"]
    p = {"T2-P1 vote chain ceiling at most 42.3% (MuSiQue) and 17.3% (2Wiki)": mu["vote_chain_ge3"] <= 0.423 and tw["vote_chain_ge3"] <= 0.173,
         "T2-P2 MuSiQue vote chain ceiling at least 23.4%": mu["vote_chain_ge3"] >= 2 * mu["achieved_one_vote_modelM_k50"],
         "T2-P3 2Wiki share of hops with <= 2 voting articles at least 15 points above MuSiQue": tw["vote_hop_le2"] >= mu["vote_hop_le2"] + 0.15,
         "T2-P6 grounded chain ceiling at most 75% of the vote ceiling, both datasets": all(x["grounded_chain_ge3"] <= 0.75 * x["vote_chain_ge3"] for x in (mu, tw))}
    print()
    for k, v in p.items():
        print(f"{k}: {'HOLDS' if v else 'FALSIFIED'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    pl = sub.add_parser("plan"); pl.add_argument("--report", action="store_true"); pl.add_argument("--per-hop", type=int, default=30)
    ru = sub.add_parser("run"); ru.add_argument("--cap-read", type=float, default=14.5); ru.add_argument("--probe", type=int, default=0)
    ru.add_argument("--cap-total", type=float, default=25.0); ru.add_argument("--judge-rounds", type=int, default=6)
    ex = sub.add_parser("extend"); ex.add_argument("--per-hop", type=int, default=200)
    an = sub.add_parser("analyze"); an.add_argument("--firstpass", action="store_true")
    a = ap.parse_args()
    {"plan": cmd_plan, "run": cmd_run, "extend": cmd_extend, "analyze": cmd_analyze}[a.cmd](a)
