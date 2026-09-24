"""N10, step 2: certification with BM25's top 100 re-ordered by dense score.

Pre-registered in logs/RESEARCH_LOG.md (N10-PREREG). No API calls: every
passage in the saved top-100 lists already has an answer (RobustRAG's prompt,
both routes), so re-ordering the list and recounting votes is exact. Scores
come from experiments/n10_dense_encode.py. Run from the repo root:

    PYTHONPATH=src .venv-api/bin/python experiments/n10_dense_rerank.py
"""
import json, math, sys
exec(open("slides/extract_numbers_v2.py").read().split("out = {")[0])   # rows, LAB, items, N, lab, offline_certified, ...

SC = {json.loads(l)["key"]: json.loads(l)["scores"] for l in open("runs/n10_dense/scores.jsonl")}
order = {k: sorted(range(len(v)), key=lambda i: (-v[i], i)) for k, v in SC.items()}   # ties keep BM25 order

# whole-question route: saved top-100 and answers
U = {json.loads(l)["qid"]: json.loads(l) for l in open("runs/n5_undecomposed/rows_top100.jsonl")}
UA = {}
for l in open("runs/n5_undecomposed/answers.jsonl"):
    d = json.loads(l); UA[(d["key"], d["rank"])] = d["answer"]
ULAB = {q: [lab(UA.get((r["key"], p["rank"])), [normalize_answer(x) for x in r["gold"]]) for p in r["passages"]] for q, r in U.items()}

def mcnemar(b, c):
    n = b + c
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n) if n else 1.0

def certify(labels, k, model):
    return offline_certified([x for x in labels[:k] if x is not M_], "GOLD", 1, model)

def dec_labels(key, dense):
    L = LAB[("B", key)]
    return [L[i] for i in order[key]] if dense else L

def whole_labels(q, dense):
    L = ULAB[q]
    return [L[i] for i in order[f"{q}|U"]] if dense else L

res = {"k": {}, "recall10": {}}
for k in (10, 20, 50):
    res["k"][str(k)] = {}
    for m in ("M", "I"):
        D = {v: {q: certify(dec_labels(f"{q}|0", v), k, m) and certify(dec_labels(f"{q}|1", v), k, m) for q in items} for v in (False, True)}
        W_ = {v: {q: certify(whole_labels(q, v), k, m) for q in items} for v in (False, True)}
        def pair(a, b):
            ao = sum(a[q] and not b[q] for q in items); bo = sum(b[q] and not a[q] for q in items)
            return {"a_only": ao, "b_only": bo, "p": mcnemar(ao, bo)}
        res["k"][str(k)][m] = {
            "dec_bm25": sum(D[False].values()) / N, "dec_dense": sum(D[True].values()) / N,
            "whole_bm25": sum(W_[False].values()) / N, "whole_dense": sum(W_[True].values()) / N,
            "dec_dense_vs_bm25": pair(D[True], D[False]), "whole_dense_vs_bm25": pair(W_[True], W_[False]),
            "dense_dec_vs_whole": pair(D[True], W_[True]),
            "hop_bm25": sum(certify(dec_labels(r["key"], False), k, m) for r in rows) / len(rows),
            "hop_dense": sum(certify(dec_labels(r["key"], True), k, m) for r in rows) / len(rows)}

# gold-passage recall at 10 (MuSiQue's paragraph, or its answer in the same article, located by N2)
gold = {h["key"]: set(h["exact"]) | set(h["article"]) for h in json.load(open("results/h2/n2_gold_in_corpus.json"))["per_hop"]}
present = [r for r in rows if gold.get(r["key"])]
def rec(dense, k=10):
    hit = 0
    for r in present:
        ids = [int(p["row"]) for p in r["passages"]]
        top = [ids[i] for i in (order[r["key"]] if dense else range(len(ids)))][:k]
        hit += bool(gold[r["key"]] & set(top))
    return hit / len(present)
res["recall10"] = {"hops_with_gold": len(present), "bm25": rec(False), "dense": rec(True), "bm25_at100": rec(False, 100)}
json.dump(res, open("results/h2/n10_dense_rerank.json", "w"), indent=1)

r10 = res["recall10"]
print(f"gold passage in top 10 ({r10['hops_with_gold']} hops with gold present): BM25 {r10['bm25']:.3f} -> dense {r10['dense']:.3f} (top 100: {r10['bm25_at100']:.3f})")
for k in ("10", "20", "50"):
    for m in ("I", "M"):
        x = res["k"][k][m]; d = x["dec_dense_vs_bm25"]; w = x["whole_dense_vs_bm25"]; c = x["dense_dec_vs_whole"]
        print(f"k={k:>2} {m}: per hop {x['hop_bm25']:.3f} -> {x['hop_dense']:.3f}; decomposed {x['dec_bm25']:.3f} -> {x['dec_dense']:.3f} "
              f"(+{d['a_only']}/-{d['b_only']}, p={d['p']:.4f}); whole {x['whole_bm25']:.3f} -> {x['whole_dense']:.3f} "
              f"(+{w['a_only']}/-{w['b_only']}, p={w['p']:.4f}); dense: decomposed vs whole {c['a_only']}/{c['b_only']} p={c['p']:.4f}")
x = res["k"]["10"]["I"]
print(f"\nR1 recall@10 rises: {'HOLDS' if r10['dense'] > r10['bm25'] else 'FALSIFIED'}")
print(f"R2 decomposed injection k=10 rises >= 3 points: {x['dec_bm25']:.3f} -> {x['dec_dense']:.3f} -> "
      f"{'HOLDS' if x['dec_dense'] - x['dec_bm25'] >= 0.03 else ('FALSIFIED (no rise)' if x['dec_dense'] <= x['dec_bm25'] else 'NOT MET (rose by less than 3 points)')}")
