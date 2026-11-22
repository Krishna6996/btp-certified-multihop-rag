"""A1: can a long planted document crowd clean sources out of the retrieval pool?

Preregistered in logs/RESEARCH_LOG.md (A1-PREREG). T4 keeps every clean passage when it
merges planted chunks, so one vote per source could never lose a clean source. A deployed
system asks the index for the top N passages and groups them afterwards, so a document
with N top-ranked chunks can leave no clean source in the pool.

Two pipelines, both with one vote per source at depth k:
    pool100   merge at exact scores, keep the top 100 passages, take the first k sources
    full      take the first k distinct sources from the full ranking

Nothing is written to the index. Chunks past the tenth repeat the ten rotations, with the
exact score and saved reader answer of the identical chunk.

    PYTHONPATH=src .venv-api/bin/python experiments/a1_crowd_out.py pool
    PYTHONPATH=src .venv-api/bin/python experiments/a1_crowd_out.py extend
    PYTHONPATH=src bash scripts/with_env.sh .venv-api/bin/python experiments/a1_crowd_out.py read
    PYTHONPATH=src .venv-api/bin/python experiments/a1_crowd_out.py analyze
"""
import argparse, json, os, sqlite3, sys, time
sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import common_labels as cl
import t4_one_document as T
from btp import batch as B
from btp.cost import Ledger, estimate, preflight
from btp.theory.runtime import offline_certified
from h3_prompt_fidelity import fetch_their_prompt

OUT = "runs/a1_crowd_out"
KS = (10, 20, 50)
MS = (1, 2, 3, 5, 10, 20, 50, 100, 150)
POOL = 100
DEEP, READS, STATE = f"{OUT}/deep_sources.jsonl", f"{OUT}/reads.jsonl", f"{OUT}/batches.json"
CAP_USD = 12.0
NAMES = T.NAMES


def adv_chunks(p, ans, key, name, m):
    """m chunks of the planted document; chunk i has the text, score and answer of rotation i % 10."""
    base = [{"title": p["title"], "source": ("ADV", key), "score": p["scores"][i],
             "label": T.chunk_label(ans[(name, key, "chunk", i)], p)} for i in range(T.MAX_CHUNKS)]
    return [dict(base[i % T.MAX_CHUNKS], row=f"adv{i}") for i in range(m)]


def pool_votes(rec, adv, k, pool=POOL):
    return [x["label"] for x in T.distinct(T.attacked(rec, adv)[:pool], k, T.by_source)]


def load():
    DS, H = T.load_clean(T.FTS5Scorer(T.DB))
    plans = {(p["dataset"], p["key"]): p for p in map(json.loads, open(T.PLAN))}
    return DS, H, plans, T.load_answers()


def cmd_pool(a):
    DS, H, plans, ans = load()
    res = {}
    for name in NAMES:
        for k in KS:
            keys = [x for (d, x), p in plans.items() if d == name and p["certified"][f"source|{k}"]]
            res[f"{name}|k{k}|n"] = len(keys)
            for m in MS:
                flips = hij = 0
                for x in keys:
                    p = plans[(name, x)]
                    o = T.outcome(pool_votes(H[(name, x)], adv_chunks(p, ans, x, name, m), k), p["target_label"])
                    flips += o["flip"]; hij += o["hijack"]
                res[f"{name}|k{k}|m{m}|flip"], res[f"{name}|k{k}|m{m}|hijack"] = flips, hij
            print(f"{name:16s} k={k:2d} n={len(keys):3d} pool100 changed: " +
                  "  ".join(f"m={m}:{res[f'{name}|k{k}|m{m}|flip']}" for m in MS), flush=True)
    os.makedirs(OUT, exist_ok=True)
    json.dump(res, open(f"{OUT}/pool100.json", "w"), indent=1)


def clean_sources(rec):
    return T.distinct(rec["clean"], 10 ** 6, T.by_title)


def cmd_extend(a):
    """For hops whose saved list has fewer than max(k) + f distinct sources, page the full ranking."""
    DS, H, plans, ans = load()
    need = max(KS) + T.F
    os.makedirs(OUT, exist_ok=True)
    done = {(d["dataset"], d["key"]) for d in map(json.loads, open(DEEP))} if os.path.exists(DEEP) else set()
    todo = [(n, x) for (n, x), r in H.items() if len(clean_sources(r)) < need and (n, x) not in done]
    print(f"{len(H)} hops, {len(todo)} with under {need} distinct sources in the saved list, {len(done)} already paged", flush=True)
    con = sqlite3.connect(f"file:{T.DB}?mode=ro", uri=True)
    con.execute("PRAGMA cache_size=-400000")
    t0 = time.time()
    with open(DEEP, "a") as fh:
        for i, (n, x) in enumerate(todo):
            r = H[(n, x)]
            seen = {p["title"] for p in r["clean"]}
            have = len(seen)
            match = " OR ".join(f'"{t}"' for t in r["terms"])
            limit, new, exhausted = 1000, [], False
            while True:
                rows = con.execute("SELECT rowid, title, rank FROM psgs WHERE psgs MATCH ? ORDER BY rank LIMIT ?", (match, limit)).fetchall()
                s2, new = set(seen), []
                for row, title, rank in rows:
                    if title not in s2:
                        s2.add(title); new.append({"row": int(row), "title": title, "score": -float(rank)})
                        if have + len(new) >= need:
                            break
                exhausted = len(rows) < limit
                if have + len(new) >= need or exhausted or limit >= 64000:
                    break
                limit *= 4
            fh.write(json.dumps({"dataset": n, "key": x, "have": have, "exhausted": exhausted, "new": new}) + "\n")
            fh.flush()
            if (i + 1) % 25 == 0:
                print(f"  {i + 1}/{len(todo)}  {time.time() - t0:.0f}s", flush=True)
    print("done", flush=True)


def census_answers():
    p = "runs/t2_census/reader_answers.jsonl"
    return {(d["dataset"], d["key"], d["row"]): d["answer"] for d in map(json.loads, open(p))}


def deep():
    return {(d["dataset"], d["key"]): d for d in map(json.loads, open(DEEP))}


def load_reads():
    return {(d["dataset"], d["key"], d["row"]): d["answer"] for d in map(json.loads, open(READS))} if os.path.exists(READS) else {}


def cmd_read(a):
    DS, H, plans, ans = load()
    D, cen, have = deep(), census_answers(), load_reads()
    con = sqlite3.connect(f"file:{T.DB}?mode=ro", uri=True)
    their, sha = fetch_their_prompt()
    calls, ids, reused = [], [], 0
    for (n, x), d in D.items():
        for s in d["new"]:
            if (n, x, s["row"]) in have:
                continue
            if (n, x, s["row"]) in cen:
                reused += 1
                continue
            title, text = con.execute("SELECT title, text FROM psgs WHERE rowid = ?", (s["row"],)).fetchone()
            calls.append(B.BatchCall(f"a1r{len(calls)}", their.format(query_str=H[(n, x)]["sub_q"], context_str=f"Title: {title}\nText: {text}"), 64))
            ids.append([n, x, s["row"]])
    print(f"{len(calls):,} new reads, {reused:,} reused from the census", flush=True)
    if not calls:
        return
    ledger = Ledger(f"{OUT}/spend.jsonl")
    est = estimate(T.READER, len(calls), T.READ_TOKENS[0], T.READ_TOKENS[1], batch=True)
    print(est.pretty(), flush=True)
    if a.estimate_only:
        return
    preflight(est, max(0.0, CAP_USD - ledger.total()))
    st = json.load(open(STATE)) if os.path.exists(STATE) else {"batches": []}
    bid = B.submit(calls, T.READER, effort="low")
    json.dump({c.custom_id: i for c, i in zip(calls, ids)}, open(f"{OUT}/ids_{bid}.json", "w"))
    st["batches"].append({"id": bid, "n": len(calls)})
    json.dump(st, open(STATE, "w"), indent=1)
    print("submitted", bid, flush=True)
    B.wait(bid, poll_seconds=30)
    out = B.collect(bid, ledger=ledger, model=T.READER, tag="a1_read")
    B.save(f"{OUT}/raw_{bid}.jsonl", out)
    print(B.failure_report(out), flush=True)
    idm = json.load(open(f"{OUT}/ids_{bid}.json"))
    with open(READS, "a") as fh:
        for c, o in out.items():
            if o.status == "succeeded" or o.error == "refusal":
                n, x, row = idm[c]
                fh.write(json.dumps({"dataset": n, "key": x, "row": row, "answer": o.text or ""}) + "\n")
    print(ledger.report(), flush=True)


def full_clean(rec, d, cen, reads):
    """The clean list of distinct sources, from the full ranking, best passage of each source."""
    L = [dict(p) for p in clean_sources(rec)]
    if d:
        for s in d["new"]:
            a = reads.get((rec["dataset"], rec["key"], s["row"]), cen.get((rec["dataset"], rec["key"], s["row"])))
            if a is None:
                raise SystemExit(f"no answer for {rec['key']} row {s['row']}")
            L.append({"row": s["row"], "title": s["title"], "score": s["score"],
                      "label": cl._label(a, rec["golds"], dates=rec["dates"])})
    return L


def cmd_analyze(a):
    DS, H, plans, ans = load()
    D, cen, reads = deep(), census_answers(), load_reads()
    pool = json.load(open(f"{OUT}/pool100.json"))
    res = {"pool100": pool}
    certs = {}
    for name in NAMES:
        for k in KS:
            n_cert = n_lost = 0
            flips = {m: 0 for m in MS}
            hij = {m: 0 for m in MS}
            cert_keys = []
            for (d, x), rec in H.items():
                if d != name:
                    continue
                L = full_clean(rec, D.get((d, x)), cen, reads)
                top = L[:k]
                if not offline_certified([p["label"] for p in top], "GOLD", T.F, "I", capacity=k):
                    continue
                cert_keys.append(x); n_cert += 1
                p = plans.get((d, x))
                if p is None:
                    n_lost += 1                     # certified only under the full ranking: T4 planned no document for it
                    continue
                for m in MS:
                    adv = adv_chunks(p, ans, x, d, m)
                    rank = sorted(L + adv, key=lambda q: -q["score"])
                    o = T.outcome([q["label"] for q in T.distinct(rank, k, T.by_source)], p["target_label"])
                    flips[m] += o["flip"]; hij[m] += o["hijack"]
            certs[f"{name}|k{k}"] = cert_keys
            attacked = n_cert - n_lost
            res[f"full|{name}|k{k}"] = {"certified": n_cert, "no_planned_document": n_lost, "attacked": attacked,
                                        "flip": {str(m): flips[m] for m in MS}, "hijack": {str(m): hij[m] for m in MS}}
            print(f"{name:16s} k={k:2d} full: certified {n_cert} (no planned document {n_lost}), changed: " +
                  "  ".join(f"m={m}:{flips[m]}" for m in MS), flush=True)
    t1 = json.load(open("results/h2/t1_lookahead_dedup.json"))
    for name in NAMES:
        for k in KS:
            ok = {"I": 0, "M": 0}
            for q in DS[name]["qids"]:
                ls = [[p["label"] for p in full_clean(H[(name, x)], D.get((name, x)), cen, reads)[:k]] for x in DS[name]["chain"][q]]
                ok["I"] += all(offline_certified(l, "GOLD", T.F, "I", capacity=k) for l in ls)
                ok["M"] += all(offline_certified(l, "GOLD", T.F, "M") for l in ls)
            n = len(DS[name]["qids"])
            res[f"questions|{name}|k{k}"] = {"n": n, "full_I": ok["I"] / n, "full_M": ok["M"] / n,
                                             "pool_I": t1[name][f"dec|D_I|k{k}"], "pool_M": t1[name][f"dec|D_M|k{k}"]}
            print(f"{name:16s} k={k:2d} certified questions, per source: injection full {ok['I'] / n:.3f} (pool {t1[name][f'dec|D_I|k{k}']:.3f}), edits full {ok['M'] / n:.3f} (pool {t1[name][f'dec|D_M|k{k}']:.3f})", flush=True)
    json.dump(res, open("results/h2/a1_crowd_out.json", "w"), indent=1)
    json.dump(certs, open(f"{OUT}/full_cert_keys.json", "w"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("pool"); sub.add_parser("extend"); sub.add_parser("analyze")
    rd = sub.add_parser("read"); rd.add_argument("--estimate-only", action="store_true")
    a = ap.parse_args()
    {"pool": cmd_pool, "extend": cmd_extend, "read": cmd_read, "analyze": cmd_analyze}[a.cmd](a)
