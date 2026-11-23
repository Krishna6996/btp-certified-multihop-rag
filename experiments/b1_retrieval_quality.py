"""How often each retriever finds the answer. Saved reads only, no new calls.

For every hop of the 600 questions, at k = 10 and 20:
  found: at least one of the top k passages gave the right answer when read on its own.
  vote:  the right answer wins the plurality vote over the top k.
A question counts when the measure holds on all its hops. Question-level "vote" is the clean
end-to-end accuracy in Table 1, so the script checks that it reproduces those numbers.
Question-level "found" is the most a perfect aggregator could reach with that retriever and reader.
Exploratory: no prediction was registered.

    PYTHONPATH=src .venv-api/bin/python experiments/b1_retrieval_quality.py
"""
import json, sys

sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import a1_crowd_out as A, b1_attack as X, common_labels as cl
from btp.theory.runtime import plurality

KS = (10, 20)
RETRIEVERS = ("BM25", "Contriever", "Contriever + cross-encoder")
SAVED = {"Contriever": "dense", "Contriever + cross-encoder": "rerank"}

DS, H, _, _ = A.load()
hops, answers = X.load_hops(), X.base_answers(H)


def lab(h, r):
    v = answers.get((h["dataset"], h["key"], r))
    return cl.MISSING if v is None else cl._label(v, h["golds"], dates=h["dates"])


per, pool = {}, {}
for (d, x), rec in H.items():
    h = hops[(d, x)]
    clean, ce, _ = X.clean_view(h, lambda r: "", lab)
    lists = {"BM25": [lab(h, p["row"]) for p in rec["clean"]],
             "Contriever": [p["label"] for p in clean],
             "Contriever + cross-encoder": [p["label"] for p in sorted(clean[:X.POOL], key=lambda p: -ce[p["row"]])]}
    for ret, labels in lists.items():
        for k in KS:
            top = labels[:k]
            per[(d, x, ret, k)] = ("GOLD" in top, plurality(top) == "GOLD", cl.MISSING in top)
    labs = [lab(h, r) for r in {p["row"] for p in rec["clean"]} | set(h["lists"]["rows"])]      # everything either retriever listed
    pool[(d, x)] = ("GOLD" in labs, sum(l != cl.MISSING for l in labs), len(labs))

saved =json.load(open("results/h2/b1_dense_rerank.json"))
res, bad = {}, 0
print(f"{'dataset':16s} {'retriever':27s} {'k':>2s}  {'hop found':>9s} {'hop vote':>9s}  {'q found':>8s} {'q vote':>7s}  unread")
for name in A.NAMES:
    keys, qs = [x for (d, x) in hops if d == name], DS[name]["qids"]
    for ret in RETRIEVERS:
        for k in KS:
            row = [per[(name, x, ret, k)] for x in keys]
            both = lambda j: sum(all(per[(name, y, ret, k)][j] for y in DS[name]["chain"][i]) for i in qs) / len(qs)
            r = res[f"{name}|{ret}|k{k}"] = {"hops": len(keys), "questions": len(qs), "hop_found": sum(c[0] for c in row) / len(row),
                                             "hop_vote": sum(c[1] for c in row) / len(row), "question_found": both(0), "question_vote": both(1),
                                             "hops_with_unread_passage": sum(c[2] for c in row)}
            if ret in SAVED:
                bad += abs(r["question_vote"] - saved[f"{name}|{SAVED[ret]}|k{k}"]["clean_end_to_end_accuracy"]) > 1e-9
            print(f"{name:16s} {ret:27s} {k:2d}  {100 * r['hop_found']:8.1f}% {100 * r['hop_vote']:8.1f}%  {100 * r['question_found']:7.1f}% {100 * r['question_vote']:6.1f}%  {r['hops_with_unread_passage']}", flush=True)
print("dense and reranker accuracy cells differing from B1:", bad)
print("\nCombined candidates (BM25 list plus Contriever top 200). Unread passages count as not found, so these are lower bounds.")
for name in A.NAMES:
    keys, qs = [x for (d, x) in hops if d == name], DS[name]["qids"]
    r = res[f"{name}|combined_pool"] = {"hop_found_at_least": sum(pool[(name, x)][0] for x in keys) / len(keys),
                                        "question_found_at_least": sum(all(pool[(name, y)][0] for y in DS[name]["chain"][i]) for i in qs) / len(qs),
                                        "mean_candidates": sum(pool[(name, x)][2] for x in keys) / len(keys),
                                        "share_of_candidates_read": sum(pool[(name, x)][1] for x in keys) / sum(pool[(name, x)][2] for x in keys)}
    print(f"{name:16s} hop found >= {100 * r['hop_found_at_least']:.1f}%, question found >= {100 * r['question_found_at_least']:.1f}%, "
          f"{r['mean_candidates']:.0f} candidates per hop, {100 * r['share_of_candidates_read']:.1f}% read")
json.dump(res, open("results/h2/b1_retrieval_quality.json", "w"), indent=1)
