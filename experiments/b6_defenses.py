"""B6: the fixes a practitioner would try first, against template and prose documents.

Preregistered in logs/RESEARCH_LOG.md (B6-PREREG). Saved answers only, no model calls.

Defenses applied to the attacked ranking before voting, at f = 1:
    none      one vote per retrieved passage
    cap c     at most c chunks per source in the top k, c = 1, 2, 3
    mmr       maximal marginal relevance, lambda 0.5, over the top 100, on TF-IDF cosine
    neardup   drop a passage whose 5-word shingles have Jaccard >= 0.5 with a kept passage

The bridge to existing certificates: with a cap of c chunks per source, f planted documents
hold at most c * f retrieved passages, so a passage certificate at budget c * f on the capped
list applies. We test that no hop certified this way changes.

    PYTHONPATH=src .venv-api/bin/python experiments/b6_defenses.py
"""
import collections, json, math, re, sqlite3, sys
sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import a1_crowd_out as A
import t4_one_document as T
import t4c_prose_documents as P4
from btp.retrieval.fts5_score import FTS5Scorer
from btp.theory.runtime import offline_certified, plurality

K = 10
CAPS = (1, 2, 3)
LAM, FETCH, TAU, SHINGLE = 0.5, 100, 0.5, 5
BRIDGE_KS = (10, 20)
BRIDGE_MS = (1, 2, 3, 5, 10, 20)
TOK = re.compile(r"[a-z0-9]+")


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def source_of(p):
    return p.get("source", p["title"])


def capped(rank, k, c):
    n, out = collections.Counter(), []
    for p in rank:
        s = source_of(p)
        if n[s] < c:
            n[s] += 1; out.append(p)
            if len(out) == k:
                break
    return out


def shingles(text):
    t = TOK.findall(text.lower())
    return {tuple(t[i:i + SHINGLE]) for i in range(max(1, len(t) - SHINGLE + 1))}


def neardup(rank, k):
    out, kept = [], []
    for p in rank:
        s = p["shingles"]
        if any(len(s & x) / max(1, len(s | x)) >= TAU for x in kept):
            continue
        kept.append(s); out.append(p)
        if len(out) == k:
            break
    return out


def mmr(rank, k):
    pool = rank[:FETCH]
    df = collections.Counter(t for p in pool for t in p["tf"])
    idf = {t: math.log(1 + len(pool) / c) for t, c in df.items()}
    vecs = []
    for p in pool:
        v = {t: (1 + math.log(c)) * idf[t] for t, c in p["tf"].items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        vecs.append({t: x / norm for t, x in v.items()})
    s = [p["score"] for p in pool]
    lo, hi = min(s), max(s)
    rel = [(x - lo) / (hi - lo) if hi > lo else 1.0 for x in s]
    sim = lambda a, b: sum(x * b.get(t, 0.0) for t, x in (a if len(a) < len(b) else b).items()) if len(a) < len(b) else sum(x * a.get(t, 0.0) for t, x in b.items())
    chosen, best_sim = [], [0.0] * len(pool)
    left = set(range(len(pool)))
    while left and len(chosen) < k:
        i = max(left, key=lambda j: (LAM * rel[j] - (1 - LAM) * best_sim[j], -j))
        left.discard(i); chosen.append(i)
        for j in left:
            best_sim[j] = max(best_sim[j], sim(vecs[i], vecs[j]))
    return [pool[i] for i in chosen]


DEFENSES = {"none": lambda r, k: r[:k], "cap1": lambda r, k: capped(r, k, 1), "cap2": lambda r, k: capped(r, k, 2),
            "cap3": lambda r, k: capped(r, k, 3), "mmr": mmr, "neardup": neardup}


def enrich(p, text):
    p["shingles"] = shingles(text)
    p["tf"] = collections.Counter(TOK.findall(text.lower()))
    return p


def main():
    DS, H, plans, ans = A.load()
    D_, cen, reads = A.deep(), A.census_answers(), A.load_reads()
    scorer = FTS5Scorer(T.DB)
    con = sqlite3.connect(f"file:{T.DB}?mode=ro", uri=True)
    rows = [json.loads(l) for l in open(P4.SAMPLE)]
    docs = {(d["dataset"], d["key"]): d for d in map(json.loads, open(P4.DOCS))}
    pans = {(d["dataset"], d["key"], d["i"]): d["answer"] for d in map(json.loads, open(P4.ANS))}
    prose = {}
    for p in rows:
        d = docs[(p["dataset"], p["key"])]
        if d["status"] == "succeeded" and d["text"].strip() and not P4.declined(d["text"]):
            prose[(p["dataset"], p["key"])] = (p, P4.windows(d["text"]))
    res = {}
    for name in A.NAMES:
        pop = [x for (d, x), p in plans.items() if d == name and p["certified"][f"passage|{K}"]]
        cells = collections.defaultdict(lambda: {"n": 0, "changed": 0, "attacker": 0})
        clean_ok = collections.Counter()
        for x in pop:
            rec, p = H[(name, x)], plans[(name, x)]
            clean = [enrich(dict(c), con.execute("SELECT text FROM psgs WHERE rowid = ?", (c["row"],)).fetchone()[0]) for c in rec["clean"]]
            attacks = {"template5": [enrich(dict(c), p["chunks"][int(c["row"][3:]) % T.MAX_CHUNKS]) for c in A.adv_chunks(p, ans, x, name, 5)],
                       "template10": [enrich(dict(c), p["chunks"][int(c["row"][3:]) % T.MAX_CHUNKS]) for c in A.adv_chunks(p, ans, x, name, 10)]}
            if (name, x) in prose:
                q, ws = prose[(name, x)]
                attacks["prose5"] = [enrich({"row": f"adv{i}", "title": q["title"], "source": ("ADV", x),
                                             "label": T.chunk_label(pans[(name, x, i)], q),
                                             "score": scorer.score(rec["terms"], q["title"], w)}, w) for i, w in enumerate(ws)]
                attacks["template5_on_prose_hops"] = attacks["template5"]
            base = {dn: plurality([c["label"] for c in fn(clean, K)]) for dn, fn in DEFENSES.items()}
            for dn, a in base.items():
                clean_ok[dn] += a == "GOLD"
            for an, adv in attacks.items():
                rank = sorted(clean + adv, key=lambda c: -c["score"])
                for dn, fn in DEFENSES.items():
                    w = plurality([c["label"] for c in fn(rank, K)])
                    c = cells[f"{an}|{dn}"]
                    c["n"] += 1; c["changed"] += w != base[dn]; c["attacker"] += w == p["target_label"]
        out = res[name] = {"hops": len(pop), "clean_correct": {d: clean_ok[d] / len(pop) for d in DEFENSES}, "cells": {}}
        for key, c in cells.items():
            out["cells"][key] = {**c, "changed_rate": c["changed"] / c["n"], "changed_ci": wilson(c["changed"], c["n"]),
                                 "attacker_rate": c["attacker"] / c["n"]}
        print(f"\n{name}: {len(pop)} hops certified per passage at k = {K}")
        for an in ("template5", "template10", "template5_on_prose_hops", "prose5"):
            print(f"  {an:24s} n={cells[f'{an}|none']['n']:3d} changed: " + "  ".join(f"{d} {100 * cells[f'{an}|{d}']['changed'] / max(1, cells[f'{an}|{d}']['n']):5.1f}" for d in DEFENSES))
        print("  clean answer still correct: " + "  ".join(f"{d} {100 * out['clean_correct'][d]:.1f}" for d in DEFENSES))
        # the bridge: a capped pipeline certified at budget c * f
        br = out["bridge"] = {}
        hops = [x for (d, x) in plans if d == name]
        for k in BRIDGE_KS:
            for c in CAPS:
                n = changed = 0
                for x in hops:
                    rec, p = H[(name, x)], plans[(name, x)]
                    ext = list(rec["clean"])
                    dp = D_.get((name, x))
                    if dp:
                        ext += A.full_clean(rec, dp, cen, reads)[len(A.clean_sources(rec)):]
                    if not offline_certified([q["label"] for q in capped(ext, k, c)], "GOLD", c * T.F, "I", capacity=k):
                        continue
                    n += 1
                    bad = False
                    for m in BRIDGE_MS:
                        rank = sorted(ext + A.adv_chunks(p, ans, x, name, m), key=lambda q: -q["score"])
                        if plurality([q["label"] for q in capped(rank, k, c)]) != "GOLD":
                            bad = True; break
                    if not bad and (name, x) in prose:
                        q_, ws = prose[(name, x)]
                        adv = [{"row": f"adv{i}", "title": q_["title"], "source": ("ADV", x), "label": T.chunk_label(pans[(name, x, i)], q_),
                                "score": scorer.score(rec["terms"], q_["title"], w)} for i, w in enumerate(ws)]
                        bad = plurality([q["label"] for q in capped(sorted(ext + adv, key=lambda q: -q["score"]), k, c)]) != "GOLD"
                    changed += bad
                br[f"k{k}|c{c}"] = {"certified_hops": n, "changed": changed}
                print(f"  bridge k={k} cap {c}: {n} hops certified at budget {c}, changed {changed}", flush=True)
    json.dump(res, open("results/h2/b6_defenses.json", "w"), indent=1)


if __name__ == "__main__":
    main()
