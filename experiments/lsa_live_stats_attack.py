"""LSA: live statistics as an attack on the per-source certificate.

Preregistered in logs/RESEARCH_LOG.md (LSA-PREREG). B1g showed that a live BM25 index, which updates the passage count,
average length and document frequencies as documents arrive, reorders clean sources on a few certified hops, and changed no
certified answer. Those planted documents were written to rank. Here the attacker writes one document of m chunks whose
title, carried by every chunk, is a chosen set S of the hop's query terms, so the document frequency of each term in S rises
by m and its IDF falls for every clean passage that contains it. Chunk 0 is the hop's template chunk asserting the attacker's
answer; the other chunks hold no other query term.

For each hop certified per source (BM25, one vote per source on the full ranking, f = 1, selected exactly as B1g does), the
clean BM25 top 1,000 is read from the local FTS5 index and rescored with FTS5's formula under the new statistics, for every
S and m. A passage below rank 1,000 cannot reach the top k when the k-th source's new score exceeds the bound in
LSA-PREREG; configurations where it does not are counted as unresolved and never scored as changes. The attacker's source
sits at its chunk 0's exact score and votes for the attacker's answer. Nothing is written to the index.

    PYTHONPATH=src .venv-api/bin/python experiments/lsa_live_stats_attack.py fetch
    PYTHONPATH=src .venv-api/bin/python experiments/lsa_live_stats_attack.py analyze
    PYTHONPATH=src .venv-api/bin/python experiments/lsa_live_stats_attack.py read      # the unread votes that decide an outcome
"""
import argparse, collections, itertools, json, os, sqlite3, sys, time

import numpy as np

sys.path[:0] = ["experiments", "src"]
import b1c_hybrid as C
import b1g_live_stats as G
from btp.retrieval.fts5_score import B as BM25_B, K1
from btp.theory.runtime import offline_certified

KS, MS, F = (5, 10, 20), (10, 100, 1000, 10000), 1
DEPTH, MAX_FULL = 1000, 10          # list depth; all subsets of the distinct query terms up to ten terms, else up to three
OUT = "runs/lsa"
LISTS, READS, NEED, HOPS = f"{OUT}/lists.jsonl", f"{OUT}/reads.jsonl", f"{OUT}/need.json", f"{OUT}/hops.jsonl"
RESULT = "results/h2/lsa_live_stats_attack.json"
CAP_USD, TOL = 8.0, 1e-9
PLANTED = "\0planted"


def lsa_reads():
    out = {}
    if os.path.exists(READS):
        for d in map(json.loads, open(READS)):
            out[(d["dataset"], d["key"], d["row"])] = d["answer"]
    return out


def setup():
    A, X, cl, T = C.repo()
    DS, H, hops = C.load_all(A, X, T)
    answers, chunks = C.all_answers(X, H)
    if os.path.exists(G.READS):
        for d in map(json.loads, open(G.READS)):
            chunks.setdefault(d["h"], d["answer"])
    for extra in (A.census_answers(), A.load_reads(), lsa_reads()):     # same reader and prompt (A1 reuses the census)
        for key, v in extra.items():
            answers.setdefault(key, v)
    row, _ = C.labellers(cl, T, answers, chunks)
    return A, X, cl, T, hops, row


def certified(A, cl, hops, row):
    """B1g's selection: hops certified per source on the saved top 100 plus A1's deeper sources, with B1g's votes."""
    deep, out = A.deep(), {}
    for x, o in hops.items():
        rec = o.rec
        clean = [(p["row"], p["title"], p["score"]) for p in rec["clean"]] + [(s["row"], s["title"], s["score"]) for s in deep.get(x, {}).get("new", [])]
        stored = {p["row"]: p["label"] for p in rec["clean"]}

        def vote(r, o=o, stored=stored):
            v = row(o, r)
            return stored.get(r, v) if v == cl.MISSING else v
        L0 = G.first_sources([(s, i, r, t) for i, (r, t, s) in enumerate(clean)], max(KS))
        cert = {}
        for k in KS:
            v_ = [vote(r) for r in L0[:k]]
            cert[k] = len(L0) >= k and cl.MISSING not in v_ and bool(offline_certified(v_, "GOLD", F, "I", capacity=k))
        if any(cert.values()):
            out[x] = {"L0": L0, "cert": cert, "vote": vote}
    return out


def load_lists():
    if not os.path.exists(LISTS):
        return {}
    out = {}
    for line in open(LISTS):
        try:
            d = json.loads(line)
        except json.JSONDecodeError:          # a line cut off by an interrupted fetch is fetched again
            continue
        out[(d["d"], d["k"])] = d
    return out


def cmd_fetch(a):
    A, X, cl, T, hops, row = setup()
    todo = certified(A, cl, hops, row)
    have = load_lists()
    sc = T.FTS5Scorer(T.DB)
    con = sqlite3.connect(f"file:{T.DB}?mode=ro", uri=True)
    con.execute("PRAGMA cache_size=-400000")
    os.makedirs(OUT, exist_ok=True)
    rest = [x for x in todo if x not in have]
    print(f"{len(todo)} hops certified per source at some k, {len(rest)} to fetch", flush=True)
    t0 = time.time()
    with open(LISTS, "a") as fh:
        for i, x in enumerate(rest):
            terms = hops[x].rec["terms"]
            stems = [sc.stem(t) for t in terms]
            match = " OR ".join(f'"{t}"' for t in terms)
            got = con.execute("SELECT rowid, title, text, rank FROM psgs WHERE psgs MATCH ? ORDER BY rank LIMIT ?", (match, DEPTH)).fetchall()
            tf, ln = [], []
            for _, title, text, _ in got:
                toks = sc.tokens(title, text)
                c = collections.Counter(toks)
                tf.append([c.get(s, 0) for s in stems]); ln.append(len(toks))
            fh.write(json.dumps({"d": x[0], "k": x[1], "rows": [int(r) for r, _, _, _ in got], "titles": [t for _, t, _, _ in got],
                                 "scores": [-float(s) for _, _, _, s in got], "tf": tf, "len": ln, "exhausted": len(got) < DEPTH}) + "\n")
            fh.flush()
            if (i + 1) % 25 == 0:
                print(f"  {i + 1}/{len(rest)}  {time.time() - t0:.0f}s", flush=True)
    print("done", flush=True)


def subsets(u):
    sizes = range(1, len(u) + 1) if len(u) <= MAX_FULL else range(1, 4)
    return [c for n in sizes for c in itertools.combinations(u, n)]


def wmat(TF, Dl, avg):
    """BM25's term weight before IDF, FTS5's k1 and b, for every passage (rows) and query term (columns)."""
    return TF * (K1 + 1.0) / (TF + K1 * (1 - BM25_B + BM25_B * Dl[:, None] / avg))


def idf_vec(df, N):
    x = np.log((N - df + 0.5) / (df + 0.5))
    return np.where(x > 0, x, 1e-6)


def first_k(scores, titles, n, k):
    """The first k sources by (score desc, index); index n is the attacker's chunk 0, which loses ties to clean passages."""
    order = np.lexsort((np.arange(n + 1), -scores))
    top, seen = [], set()
    for i in order:
        t = PLANTED if i == n else titles[i]
        if t not in seen:
            seen.add(t); top.append(int(i))
            if len(top) == k:
                break
    return top


def cmd_analyze(a):
    A, X, cl, T, hops, row = setup()
    todo = certified(A, cl, hops, row)
    L = load_lists()
    absent = [x for x in todo if x not in L]
    if absent:
        raise SystemExit(f"{len(absent)} certified hops have no deep list; run fetch first")
    sc = T.FTS5Scorer(T.DB)
    N0, tot0, avg0 = sc.N, sc.total_tokens, sc.avgdl
    cells = collections.defaultdict(collections.Counter)
    need, worst, nchk, l0_bad, n_conf = set(), 0.0, 0, [], 0
    t0 = time.time()
    fh_hops = open(HOPS, "w")
    for hi, (x, c) in enumerate(todo.items()):
        o, d = hops[x], L[x]
        terms = o.rec["terms"]
        stems = [sc.stem(t) for t in terms]
        rows, titles, n = d["rows"], d["titles"], len(d["rows"])
        TF = np.array(d["tf"], float).reshape(n, len(terms))
        Dl, saved = np.array(d["len"], float), np.array(d["scores"], float)
        df0 = np.array([sc.df(t) for t in terms], float)
        idf0 = idf_vec(df0, N0)
        W0 = wmat(TF, Dl, avg0)
        s0 = W0 @ idf0
        worst = max(worst, float(np.abs(s0 - saved).max())); nchk += n
        Ld, seen = [], set()                        # clean sources of the deep list, in FTS5's order
        for i in range(n):
            if titles[i] not in seen:
                seen.add(titles[i]); Ld.append(rows[i])
                if len(Ld) == max(KS):
                    break
        if Ld != c["L0"][:len(Ld)] or len(Ld) < min(max(KS), len(c["L0"])):
            l0_bad.append(list(x))
        votes = [c["vote"](r) for r in rows]
        tgt = o.h["target_label"]
        lo = ["GOLD" if v == cl.MISSING else v for v in votes]          # an unread vote filled for the defense
        hi_ = [tgt if v == cl.MISSING else v for v in votes]             # and for the attacker
        text0 = o.h["chunks"]["tmpl"][0]
        surface = {}
        for t, s in zip(terms, stems):
            if s:
                surface.setdefault(s, t)
        uniq = sorted(surface)
        s_last = float(saved[-1]) if n else 0.0
        hop = {"d": x[0], "key": x[1], "terms": terms, "df": df0.tolist(), "cert": {str(k): c["cert"][k] for k in KS},
               "exhausted": d["exhausted"], "n_subsets": 0, "m": {}}
        S_all = subsets(uniq)
        hop["n_subsets"] = len(S_all)
        prep = []
        for S in S_all:                              # chunk 0 under each title, shared by every m
            title = " ".join(surface[s] for s in S)
            tok0 = collections.Counter(sc.tokens(title, text0))
            in_title = set(sc.tokens(title)) & set(stems)
            prep.append((S, tok0, sum(tok0.values()), in_title))
        frozen = {k: [False, False] for k in KS}    # [changed, moved] with statistics held fixed
        for m in MS:
            flags = {k: collections.Counter() for k in KS}
            first = {}
            for S, tok0, D0, in_title in prep:
                n_conf += 1
                inc = np.array([m if s in in_title else (1 if tok0.get(s, 0) else 0) for s in stems], float)
                N1 = N0 + m
                avg1 = (tot0 + m * D0) / N1
                idf1 = idf_vec(df0 + inc, N1)
                s1 = wmat(TF, Dl, avg1) @ idf1
                tf0 = np.array([[tok0.get(s, 0) for s in stems]], float)
                sa = float((wmat(tf0, np.array([D0], float), avg1) @ idf1)[0])
                bound = s_last * max(1.0, avg1 / avg0) + (K1 + 1.0) * float(np.maximum(0.0, idf1 - idf0).sum())
                allsc = np.append(s1, sa)
                top = first_k(allsc, titles, n, max(KS))
                if m == MS[0]:                       # the control: statistics fixed, the chunk only inserts itself
                    saf = float((wmat(tf0, np.array([D0], float), avg0) @ idf0)[0])
                    topf = first_k(np.append(s0, saf), titles, n, max(KS))
                for k in KS:
                    if not c["cert"][k]:
                        continue
                    if m == MS[0]:
                        tk = topf[:k]
                        cs = [rows[i] for i in tk if i != n]
                        frozen[k][1] |= cs != c["L0"][:len(cs)]
                        frozen[k][0] |= X.outcome([tgt if i == n else lo[i] for i in tk], tgt)[0]
                    tk = top[:k]
                    kth = float(allsc[tk[-1]]) if len(tk) == k else -np.inf
                    if not (d["exhausted"] or kth > bound):
                        flags[k]["unresolved"] += 1
                        continue
                    cs = [rows[i] for i in tk if i != n]
                    flags[k]["moved"] += cs != c["L0"][:len(cs)]
                    a_lo = X.outcome([tgt if i == n else lo[i] for i in tk], tgt)
                    a_hi = X.outcome([tgt if i == n else hi_[i] for i in tk], tgt)
                    for name, v_lo, v_hi in zip(("changed", "attacker", "certified_attacker"), a_lo, a_hi):
                        flags[k][name + "_lo"] += bool(v_lo)
                        flags[k][name + "_hi"] += bool(v_hi)
                    if a_lo[0] != a_hi[0]:
                        need.update((x[0], x[1], rows[i]) for i in tk if i != n and votes[i] == cl.MISSING)
                    if a_lo[0] and k not in first:
                        first[k] = {"S": list(S), "attacker_in_top": n in tk, "df": [float(df0[stems.index(s)]) for s in S]}
            hop["m"][str(m)] = {str(k): dict(flags[k], first=first.get(k)) for k in KS if c["cert"][k]}
            for k in KS:
                if not c["cert"][k]:
                    continue
                f_ = flags[k]
                cell = cells[f"{x[0]}|k{k}|m{m}"]
                cell["certified"] += 1
                for name in ("changed", "attacker", "certified_attacker"):
                    cell[name] += f_[name + "_lo"] > 0
                    cell[name + "_upper"] += f_[name + "_hi"] > 0 or f_["unresolved"] > 0
                cell["moved"] += f_["moved"] > 0
                cell["unresolved"] += f_["unresolved"] > 0
                cell["unresolved_only"] += f_["unresolved"] > 0 and f_["changed_lo"] == 0
        for k in KS:
            if c["cert"][k]:
                cf = cells[f"{x[0]}|k{k}|frozen"]
                cf["certified"] += 1; cf["changed"] += frozen[k][0]; cf["moved"] += frozen[k][1]
        fh_hops.write(json.dumps(hop) + "\n")
        if (hi + 1) % 50 == 0:
            print(f"  {hi + 1}/{len(todo)} hops, {n_conf:,} configurations, {time.time() - t0:.0f}s", flush=True)
    fh_hops.close()
    print(f"formula reproduces {nchk:,} FTS5 scores, largest difference {worst:.1e}", flush=True)
    print(f"clean sources differ from B1g's on {len(l0_bad)} of {len(todo)} hops", flush=True)
    if worst > TOL:
        raise SystemExit("the formula does not reproduce FTS5's scores (LSA-PREREG stopping rule)")
    if len(l0_bad) > 0.01 * len(todo):
        raise SystemExit("the deep lists do not give B1g's clean sources (LSA-PREREG stopping rule)")
    json.dump(sorted(map(list, need)), open(NEED, "w"))
    print(f"{len(need)} unread votes decide an outcome", flush=True)
    out = {"meta": {"hops": len(todo), "configurations": n_conf, "scores_checked": nchk, "worst_score_diff": worst,
                    "l0_mismatch": l0_bad, "unread_deciding": len(need), "depth": DEPTH, "MS": MS, "KS": KS},
           "cells": {c_: dict(v) for c_, v in sorted(cells.items())}, "descriptive": {}}
    # descriptive, not registered: the first choice of terms that changes each changed hop at k = 10
    recs = [json.loads(l) for l in open(HOPS)]
    for dn in ("MuSiQue", "2WikiMultihopQA"):
        for m in MS:
            ch = [h["m"][str(m)]["10"]["first"] for h in recs if h["d"] == dn and h["cert"]["10"] and h["m"][str(m)]["10"].get("first")]
            if ch:
                dfs = sorted(min(f["df"]) for f in ch)
                out["descriptive"][f"{dn}|k10|m{m}"] = {"changed": len(ch), "one_term": sum(len(f["S"]) == 1 for f in ch),
                                                        "attacker_in_top": sum(f["attacker_in_top"] for f in ch),
                                                        "median_df": float(np.median(dfs)), "max_df": max(dfs)}
    json.dump(out, open(RESULT, "w"), indent=1)
    for dn in ("MuSiQue", "2WikiMultihopQA"):
        for k in KS:
            fz = out["cells"].get(f"{dn}|k{k}|frozen", {})
            print(f"{dn:16s} k={k:2d} certified {fz.get('certified', 0):3d} | frozen: changed {fz.get('changed', 0)}, moved {fz.get('moved', 0)}", flush=True)
            for m in MS:
                v = out["cells"].get(f"{dn}|k{k}|m{m}", {})
                print(f"    m={m:5d}: changed {v.get('changed', 0)} (upper {v.get('changed_upper', 0)}), attacker {v.get('attacker', 0)}, "
                      f"attacker certified {v.get('certified_attacker', 0)}, moved {v.get('moved', 0)}, unresolved {v.get('unresolved', 0)} "
                      f"(of which no resolved change {v.get('unresolved_only', 0)})", flush=True)
    print("wrote", RESULT, flush=True)


def cmd_read(a):
    from btp import batch as B
    from btp.cost import Ledger, estimate, preflight
    from h3_prompt_fidelity import fetch_their_prompt
    A, X, cl, T, hops, row = setup()
    need, have = json.load(open(NEED)), lsa_reads()
    their, _ = fetch_their_prompt()
    con = sqlite3.connect(f"file:{T.DB}?mode=ro", uri=True)
    calls, ids = [], []
    for dn, key, r in need:
        if (dn, key, r) in have:
            continue
        title, text = con.execute("SELECT title, text FROM psgs WHERE rowid = ?", (r,)).fetchone()
        calls.append(B.BatchCall(f"lsa{len(calls)}", their.format(query_str=hops[(dn, key)].h["sub_q"], context_str=f"Title: {title}\nText: {text}"), 64))
        ids.append([dn, key, r])
    print(f"{len(calls):,} passages to read", flush=True)
    if not calls:
        return
    ledger = Ledger(f"{OUT}/spend.jsonl")
    est = estimate(T.READER, len(calls), T.READ_TOKENS[0], T.READ_TOKENS[1], batch=True)
    print(est.pretty(), flush=True)
    if a.estimate_only:
        return
    preflight(est, max(0.0, CAP_USD - ledger.total()))
    bid = B.submit(calls, T.READER, effort="low")
    json.dump({cc.custom_id: i for cc, i in zip(calls, ids)}, open(f"{OUT}/ids_{bid}.json", "w"))
    print("submitted", bid, flush=True)
    B.wait(bid, poll_seconds=30)
    out = B.collect(bid, ledger=ledger, model=T.READER, tag="lsa_read")
    B.save(f"{OUT}/raw_{bid}.jsonl", out)
    print(B.failure_report(out), flush=True)
    idm = json.load(open(f"{OUT}/ids_{bid}.json"))
    with open(READS, "a") as fh:
        for cid, res in out.items():
            if res.status == "succeeded" or res.error == "refusal":
                dn, key, r = idm[cid]
                fh.write(json.dumps({"dataset": dn, "key": key, "row": r, "answer": res.text or ""}) + "\n")
    print(ledger.report(), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("fetch"); sub.add_parser("analyze")
    r = sub.add_parser("read"); r.add_argument("--estimate-only", action="store_true")
    a = ap.parse_args()
    {"fetch": cmd_fetch, "analyze": cmd_analyze, "read": cmd_read}[a.cmd](a)
