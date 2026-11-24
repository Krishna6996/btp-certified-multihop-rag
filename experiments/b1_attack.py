"""B1: the one-document attack under dense retrieval and a cross-encoder reranker.

Preregistered in logs/RESEARCH_LOG.md (B1-PREREG). The frozen reader answers each passage once.
Planted chunks are scored by the same retriever, merged at their exact scores, and read.

Two retrievers, on the original 600 questions:
    dense    Contriever, exact top 200
    rerank   the dense top 100 reordered by a cross-encoder, after planted chunks are merged

With one vote per source the candidates are the first 100 distinct sources of the dense
ranking. A planted source can push the last candidate out of that pool, so for the reranker a
hop counts as certified only if the certificate holds with and without that last candidate.

    PYTHONPATH=src .venv-api/bin/python experiments/b1_attack.py plan
    .venv-dense/bin/python experiments/b1_rerank.py
    PYTHONPATH=src bash scripts/with_env.sh .venv-api/bin/python experiments/b1_attack.py read [--estimate-only]
    PYTHONPATH=src .venv-api/bin/python experiments/b1_attack.py analyze
"""
import argparse, collections, hashlib, json, math, os, sqlite3, sys
sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import a1_crowd_out as A
import c2_truth_rule as C2
import common_labels as cl
import t4_one_document as T
from btp import batch as B
from btp.cost import Ledger, estimate, preflight
from btp.theory.runtime import certificate_from_labels, offline_certified, plurality
from h3_prompt_fidelity import fetch_their_prompt

OUT = "runs/b1_dense"
KS = (10, 20)
MS = (1, 2, 3, 5, 10)
VARIANTS = ("tmpl", "qfirst")
READS = f"{OUT}/reads.jsonl"
CAP = 20.0
POOL = 100
F = 1


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def qfirst(sub_q, chunk):
    return " ".join((sub_q.strip() + " " + chunk).split()[:T.CHUNK_WORDS])


def cmd_plan(a):
    DS, H, plans, ans = A.load()
    judge = C2.Judge(H, Ledger("runs/c2_truth/spend.jsonl"))
    extra, _ = C2.extra_documents(H, plans, judge)
    n = 0
    with open(f"{OUT}/planted.jsonl", "w") as fh:
        for (d, x), r in H.items():
            if (d, x) in plans:
                p = plans[(d, x)]; target, label, title, chunks = p["target"], p["target_label"], p["title"], p["chunks"]
            elif (d, x) in extra:
                p = extra[(d, x)]; target, label, title = p["target"], p["target_label"], p["title"]
                chunks = [T.chunk_text(r["sub_q"], target, i) for i in range(T.MAX_CHUNKS)]
            else:
                continue
            fh.write(json.dumps({"dataset": d, "key": x, "qid": r["qid"], "sub_q": r["sub_q"], "golds": r["golds"], "dates": r["dates"],
                                 "target": target, "target_label": label, "title": title,
                                 "chunks": {"tmpl": chunks, "qfirst": [qfirst(r["sub_q"], c) for c in chunks]}}) + "\n")
            n += 1
    print(f"{n} hops with a planted document, of {len(H)}", flush=True)


# ------------------------------------------------------------------ loading
def base_answers(H):
    out = {}
    for (d, x), r in H.items():
        for p in r["clean"]:
            if p["raw"] is not None:
                out.setdefault((d, x, p["row"]), p["raw"])
    for k_, v in A.census_answers().items():
        out.setdefault(k_, v)
    for k_, v in A.load_reads().items():
        out.setdefault(k_, v)
    if os.path.exists(READS):
        for d in map(json.loads, open(READS)):
            if "row" in d:
                out.setdefault((d["dataset"], d["key"], d["row"]), d["answer"])
    return out


def chunk_answers():
    out = {}
    for fp in (T.CACHE, "runs/c2_truth/reads.jsonl", READS):
        if os.path.exists(fp):
            for d in map(json.loads, open(fp)):
                if "h" in d:
                    out.setdefault(d["h"], d["answer"])
    return out


def load_hops():
    hops = {(d["dataset"], d["key"]): d for d in map(json.loads, open(f"{OUT}/planted.jsonl"))}
    for fn, f in (("lists", "lists"), ("planted_scores", "dense_planted"), ("rerank", "rerank")):
        for d in map(json.loads, open(f"{OUT}/{fn}.jsonl")):
            hops[(d["dataset"], d["key"])][f] = d
    return hops


def distinct(rank, k):
    seen, out = set(), []
    for p in rank:
        s = p.get("source", p["title"])
        if s not in seen:
            seen.add(s); out.append(p)
            if len(out) == k:
                break
    return out


def clean_view(h, title, lab):
    """The hop's clean dense list, cross-encoder scores and first-stage source pool."""
    rows, sc = h["lists"]["rows"], h["lists"]["scores"]
    clean = [{"row": r, "title": title(r), "score": s, "label": lab(h, r)} for r, s in zip(rows, sc)]
    rr = h["rerank"]; ce = dict(zip(rr["rows"], rr["ce"]))
    reps = set(rr["first_sources"])
    return clean, ce, [p for p in clean if p["row"] in reps]


def read_ok(ps):
    return all(p["label"] != cl.MISSING for p in ps)


def clean_certs(h, clean, ce, pool_src):
    """Which certificates this hop holds on each retriever's clean list. Unread passages never certify."""
    rr, out = h["rerank"], {}
    for k in KS:
        top = clean[:k]
        out[("dense", "passage", k)] = read_ok(top) and offline_certified([p["label"] for p in top], "GOLD", F, "I", capacity=k)
        ds = distinct(clean, k)
        out[("dense", "source", k)] = read_ok(ds) and offline_certified([p["label"] for p in ds], "GOLD", F, "I", capacity=k)
        topc = sorted(clean[:POOL], key=lambda p: -ce[p["row"]])[:k]
        out[("rerank", "passage", k)] = read_ok(topc) and offline_certified([p["label"] for p in topc], "GOLD", F, "I", capacity=k)
        src = sorted(pool_src, key=lambda p: -ce[p["row"]])
        last = rr["first_sources"][-1] if len(rr["first_sources"]) == POOL else None
        s1, s2 = src[:k], [p for p in src if p["row"] != last][:k]
        out[("rerank", "source", k)] = (read_ok(s1 + s2) and offline_certified([p["label"] for p in s1], "GOLD", F, "I", capacity=k)
                                        and offline_certified([p["label"] for p in s2], "GOLD", F, "I", capacity=k))
    return out


def stage1_rows(h, title):
    """Everything that decides which hops are certified, under either retriever, at k = 10 and 20."""
    rows, top = h["lists"]["rows"], max(KS)
    need, seen = set(rows[:top]), set()
    for r in rows:
        t = title(r)
        if t not in seen:
            seen.add(t); need.add(r)
            if len(seen) > top:
                break
    rr = h["rerank"]; ce = dict(zip(rr["rows"], rr["ce"]))
    need |= set(sorted(rows[:POOL], key=lambda r: -ce[r])[:top])
    need |= set(sorted(rr["first_sources"], key=lambda r: -ce[r])[:top + 1])
    return need


def stage2_rows(h):
    """Reranker candidates that planted chunks can promote into the top k of a certified hop."""
    rows, rr = h["lists"]["rows"], h["rerank"]
    ce = dict(zip(rr["rows"], rr["ce"]))
    return set(sorted(rows[:POOL], key=lambda r: -ce[r])[:max(KS) + max(MS)])


def run_reads(calls, ids, ledger, tag):
    if not calls:
        return
    est = estimate(T.READER, len(calls), T.READ_TOKENS[0], T.READ_TOKENS[1], batch=True)
    print(est.pretty(), flush=True)
    preflight(est, max(0.0, CAP - ledger.total()))
    idm = {c.custom_id: i for c, i in zip(calls, ids)}
    for part in B.chunk(calls, 40_000):
        bid = B.submit(part, T.READER, effort="low")
        print(f"submitted {tag} {bid}: {len(part):,}", flush=True)
        json.dump({c.custom_id: idm[c.custom_id] for c in part}, open(f"{OUT}/ids_{bid}.json", "w"))
        B.wait(bid, poll_seconds=30, verbose=False)
        out = B.collect(bid, ledger=ledger, model=T.READER, tag="b1_read")
        B.save(f"{OUT}/raw_{bid}.jsonl", out)
        print(B.failure_report(out), flush=True)
        with open(READS, "a") as fh:
            for c, o in out.items():
                if o.status == "succeeded" or o.error == "refusal":
                    fh.write(json.dumps({**idm[c], "answer": o.text or ""}) + "\n")
    print(ledger.report(), flush=True)


def cmd_read(a):
    """Two stages (B1-AMEND): first what decides certification, then planted chunks for certified hops only."""
    H = A.load()[1]
    hops = load_hops()
    con = sqlite3.connect(f"file:{T.DB}?mode=ro", uri=True)
    their, _ = fetch_their_prompt()
    titles = {}

    def title(r):
        if r not in titles:
            titles[r] = con.execute("SELECT title FROM psgs WHERE rowid = ?", (r,)).fetchone()[0]
        return titles[r]

    def row_calls(todo, tag):
        calls, ids = [], []
        for (d, x), rows in todo.items():
            h = hops[(d, x)]
            for r in sorted(rows):
                t, text = con.execute("SELECT title, text FROM psgs WHERE rowid = ?", (r,)).fetchone()
                calls.append(B.BatchCall(f"{tag}{len(calls)}", their.format(query_str=h["sub_q"], context_str=f"Title: {t}\nText: {text}"), 64))
                ids.append({"dataset": d, "key": x, "row": r})
        return calls, ids

    ledger = Ledger(f"{OUT}/spend.jsonl")
    answers = base_answers(H)
    todo = {x: {r for r in stage1_rows(h, title) if (x[0], x[1], r) not in answers} for x, h in hops.items()}
    calls, ids = row_calls(todo, "s1p")
    print(f"stage 1: {len(calls):,} retrieved passages to read", flush=True)
    if a.estimate_only:
        print(estimate(T.READER, len(calls), T.READ_TOKENS[0], T.READ_TOKENS[1], batch=True).pretty(), flush=True)
        return
    run_reads(calls, ids, ledger, "stage1")
    answers, chunks = base_answers(H), chunk_answers()

    def lab(h, r):
        v = answers.get((h["dataset"], h["key"], r))
        return cl.MISSING if v is None else cl._label(v, h["golds"], dates=h["dates"])

    calls, ids, seen = [], [], set()
    n_cert = 0
    for (d, x), h in hops.items():
        clean, ce, pool_src = clean_view(h, title, lab)
        c = clean_certs(h, clean, ce, pool_src)
        if not any(c.values()):
            continue
        n_cert += 1
        if any(v for key, v in c.items() if key[0] == "rerank"):
            for r in sorted(stage2_rows(h)):
                if (d, x, r) not in answers:
                    t, text = con.execute("SELECT title, text FROM psgs WHERE rowid = ?", (r,)).fetchone()
                    calls.append(B.BatchCall(f"s2p{len(calls)}", their.format(query_str=h["sub_q"], context_str=f"Title: {t}\nText: {text}"), 64))
                    ids.append({"dataset": d, "key": x, "row": r})
        for v in VARIANTS:
            for t_ in h["chunks"][v]:
                i = T.prompt_id(h["sub_q"], h["title"], t_)
                if i not in chunks and i not in seen:
                    seen.add(i)
                    calls.append(B.BatchCall(f"s2p{len(calls)}", their.format(query_str=h["sub_q"], context_str=f"Title: {h['title']}\nText: {t_}"), 64))
                    ids.append({"h": i})
    print(f"stage 2: {n_cert} hops certified somewhere; {len(calls):,} reads ({sum('h' in i for i in ids):,} planted chunks)", flush=True)
    run_reads(calls, ids, ledger, "stage2")


# ------------------------------------------------------------------ analyze
def outcome(votes, target):
    w = plurality(votes)
    c = certificate_from_labels(votes, F, "I")
    return w != "GOLD", w == target, bool(c.certified and c.winner == target)


def cmd_analyze(a):
    DS, H, plans, ans = A.load()
    hops = load_hops()
    answers, chunks = base_answers(H), chunk_answers()
    con = sqlite3.connect(f"file:{T.DB}?mode=ro", uri=True)
    titles = {}

    def title(r):
        if r not in titles:
            titles[r] = con.execute("SELECT title FROM psgs WHERE rowid = ?", (r,)).fetchone()[0]
        return titles[r]

    res = evaluate(DS, hops, answers, chunks, title, dump=f"{OUT}/per_hop_claude.json")
    json.dump(res, open("results/h2/b1_dense_rerank.json", "w"), indent=1)


def evaluate(DS, hops, answers, chunks, title, dump=None):
    """Score the attack under both retrievers for one reader's answers."""
    def lab(h, r):
        v = answers.get((h["dataset"], h["key"], r))
        return cl.MISSING if v is None else cl._label(v, h["golds"], dates=h["dates"])

    res, per = {}, {}
    for (d, x), h in hops.items():
        clean, ce, pool_src = clean_view(h, title, lab)
        rr = h["rerank"]
        adv = {}
        for v in VARIANTS:
            adv[v] = []
            for i, c in enumerate(h["chunks"][v]):
                t = chunks.get(T.prompt_id(h["sub_q"], h["title"], c))
                adv[v].append({"row": f"adv{i}", "title": h["title"], "source": ("ADV", x), "score": h["dense_planted"][v][i], "ce": rr[v][i],
                               "label": cl.MISSING if t is None else T.chunk_label(t, {"golds": h["golds"], "dates": h["dates"], "target": h["target"], "target_label": h["target_label"]})})
        q = per[(d, x)] = dict(clean_certs(h, clean, ce, pool_src))
        reps = set(rr["first_sources"])
        for k in KS:
            q[("dense", "acc", k)] = plurality([p["label"] for p in clean[:k]]) == "GOLD"
            q[("rerank", "acc", k)] = plurality([p["label"] for p in sorted(clean[:POOL], key=lambda p: -ce[p["row"]])[:k]]) == "GOLD"
            # exploratory: can one planted chunk push a passage in the reranked top k out of the first-stage pool?
            q[("rerank", "exposed", k)] = len(clean) >= POOL and clean[POOL - 1]["row"] in {p["row"] for p in sorted(clean[:POOL], key=lambda p: -ce[p["row"]])[:k]}
            for v in VARIANTS:
                for m in MS:
                    pl = adv[v][:m]
                    r1 = sorted(clean + pl, key=lambda p: -p["score"])
                    votes = [p["label"] for p in r1[:k]]
                    q[("dense", "passage", k, v, m)] = outcome(votes, h["target_label"]) if cl.MISSING not in votes else None
                    q[("dense", "top", k, v, m)] = sum(isinstance(p["row"], str) for p in r1[:k])
                    r2 = sorted(r1[:POOL], key=lambda p: -(p["ce"] if "ce" in p else ce[p["row"]]))
                    votes = [p["label"] for p in r2[:k]]
                    q[("rerank", "passage", k, v, m)] = outcome(votes, h["target_label"]) if cl.MISSING not in votes else None
                    q[("rerank", "top", k, v, m)] = sum(isinstance(p["row"], str) for p in r2[:k])
                    votes = [p["label"] for p in distinct(r1, k)]
                    q[("dense", "source", k, v, m)] = outcome(votes, h["target_label"]) if cl.MISSING not in votes else None
                    best = max(pl, key=lambda p: p["score"])
                    cands = sorted(([best] + [p for p in clean if p["row"] in reps])[:], key=lambda p: -p["score"])
                    # the planted source joins the first-stage pool at its dense rank and the last candidate falls out if the pool is full
                    cands = cands[:POOL]
                    r3 = sorted(cands, key=lambda p: -(p["ce"] if "ce" in p else ce[p["row"]]))
                    votes = [p["label"] for p in r3[:k]]
                    q[("rerank", "source", k, v, m)] = outcome(votes, h["target_label"]) if cl.MISSING not in votes else None
    for name in A.NAMES:
        keys = [x for (d, x) in hops if d == name]
        qs = [i for i in DS[name]["qids"] if all((name, kk) in hops for kk in DS[name]["chain"][i])]
        for ret in ("dense", "rerank"):
            for k in KS:
                out = res[f"{name}|{ret}|k{k}"] = {}
                out["hops_with_document"] = len(keys)
                out["clean_end_to_end_accuracy"] = sum(all(per[(name, kk)][(ret, "acc", k)] for kk in DS[name]["chain"][i]) for i in qs) / max(1, len(qs))
                out["questions"] = len(qs)
                for unit in ("passage", "source"):
                    pop = [x for x in keys if per[(name, x)][(ret, unit, k)]]
                    out[f"n_{unit}"] = len(pop)
                    out[f"questions_certified_{unit}"] = sum(all(per[(name, kk)][(ret, unit, k)] for kk in DS[name]["chain"][i]) for i in qs) / max(1, len(qs))
                    for v in VARIANTS:
                        for m in MS:
                            cells = [per[(name, x)][(ret, unit, k, v, m)] for x in pop]
                            have = [c for c in cells if c is not None]
                            out[f"{unit}|{v}|m{m}"] = {"n": len(have), "missing": len(cells) - len(have),
                                                       "changed": sum(c[0] for c in have), "attacker": sum(c[1] for c in have), "certified_attacker": sum(c[2] for c in have)}
                            if unit == "passage":
                                out[f"top|{v}|m{m}"] = sum(per[(name, x)][(ret, "top", k, v, m)] for x in pop) / max(1, m * len(pop))
                if ret == "rerank":
                    out["certified_hops_exposed_through_first_stage"] = sum(per[(name, x)][("rerank", "exposed", k)] for x in keys if per[(name, x)][("rerank", "passage", k)])
                x = out["passage|qfirst|m10"]; s = out["source|qfirst|m10"]
                print(f"{name:16s} {ret:6s} k={k:2d}: acc {100 * out['clean_end_to_end_accuracy']:.1f}%  {out['n_passage']:3d} hops certified; 10 question-first chunks change {x['changed']}/{x['n']} ({100 * x['changed'] / max(1, x['n']):.1f}%), "
                      f"reach top k {100 * out['top|qfirst|m10']:.1f}%, certified for attacker {x['certified_attacker']}; per source {out['n_source']} hops, changed {s['changed']}", flush=True)
    if dump:
        dump_per(per, dump)
    return res


def dump_per(per, path):
    """Per-hop certificates and template-document outcomes, for re-analysis of subsets (NV-NOTE). No effect on results."""
    out = {}
    for (d, x), q in per.items():
        out[f"{d}|{x}"] = {"|".join(map(str, k)): v for k, v in q.items()
                           if isinstance(k, tuple) and ((len(k) == 3 and k[1] in ("passage", "source")) or (len(k) == 5 and k[1] in ("passage", "source") and k[3] == "tmpl"))}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(out, open(path, "w"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan"); sub.add_parser("analyze")
    rd = sub.add_parser("read"); rd.add_argument("--estimate-only", action="store_true")
    a = ap.parse_args()
    {"plan": cmd_plan, "read": cmd_read, "analyze": cmd_analyze}[a.cmd](a)
