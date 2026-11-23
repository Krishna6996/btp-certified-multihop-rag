"""Trace every hop that one vote per source failed to protect under rank fusion (exploratory, added after seeing B1c).

Theorem 1 assumes a planted document only inserts itself: clean sources keep their relative order. Reciprocal rank
fusion scores a passage by its ranks, and a planted chunk shifts those ranks, so clean passages can swap. For each
certified hop whose answer changes, this records whether the clean sources in the attacked top k are still the first
ones of the clean list in the same order, and whether an article is now represented by a different passage.

    PYTHONPATH=src .venv-api/bin/python experiments/b1c_trace.py
"""
import collections, json, sys

sys.path.insert(0, "experiments")
import b1c_hybrid as C

A, X, cl, T = C.repo()
DS, H, hops = C.load_all(A, X, T)
answers, chunks = C.all_answers(X, H)
row, chunk = C.labellers(cl, T, answers, chunks)


def lab(o, p, v):
    return chunk(o, v, int(p[1:])) if isinstance(p, str) else row(o, p)


def first_stage(o, v=None, m=0):
    ab = [(o.adv_bm25[v][i], f"a{i}") for i in range(m)]
    ad = [(o.h["dense_planted"][v][i], f"a{i}") for i in range(m)]
    return C.sources(C.fuse([C.merged(*o.bm, ab), C.merged(*o.de, ad)]), o.title, C.POOL)


res, examples = collections.Counter(), []
reorder = collections.Counter()
for x, o in hops.items():
    clean = o.views()
    certs = C.clean_certs(o, clean, row, cl)
    f0 = first_stage(o)
    for ret in ("rrf", "bge"):
        for k in C.KS:
            if not certs[(ret, "source", k)]:
                continue
            c0 = clean[(ret, "source")][:k]
            t0 = [o.title(p) for p in c0]
            w5 = [p for p in o.views("tmpl", 5)[(ret, "source")][:k] if not isinstance(p, str)]
            reorder[(x[0], ret, k, "certified")] += 1
            reorder[(x[0], ret, k, "order_moved_at_5")] += [o.title(p) for p in w5] != t0[:len(w5)] or w5 != c0[:len(w5)]
            for v in C.VARIANTS:
                for m in C.MS:
                    ps = o.views(v, m)[(ret, "source")][:k]
                    votes = [lab(o, p, v) for p in ps]
                    if cl.MISSING in votes or not X.outcome(votes, o.h["target_label"])[0]:
                        continue
                    cp = [p for p in ps if not isinstance(p, str)]
                    tp = [o.title(p) for p in cp]
                    moved = tp != t0[:len(tp)]
                    rep = not moved and cp != c0[:len(cp)]
                    fa = [p for p in first_stage(o, v, m) if not isinstance(p, str)]
                    lost = {o.title(p) for p in f0} - {o.title(p) for p in fa}
                    pool = ret == "bge" and len(lost) > 1
                    why = "clean sources reordered" if moved else ("article represented by another passage" if rep else ("more than one source left the pool" if pool else "unexplained"))
                    res[(ret, why)] += 1
                    res[(ret, "total")] += 1
                    if len(examples) < 4 and ret == "rrf" and k == 10 and moved:
                        examples.append({"dataset": x[0], "hop": x[1], "sub_q": o.h["sub_q"], "gold": o.h["golds"][0], "target": o.h["target"], "k": k, "variant": v, "chunks": m,
                                         "clean_top": [(o.title(p), row(o, p)) for p in c0], "attacked_top": [("PLANTED" if isinstance(p, str) else o.title(p), lab(o, p, v)) for p in ps]})

out = {"changed_cells_by_cause": {f"{a}|{b}": c for (a, b), c in sorted(res.items())},
       "hops_whose_clean_order_moves_at_5_chunks": {f"{d}|{r}|k{k}": {"certified": reorder[(d, r, k, "certified")], "moved": reorder[(d, r, k, "order_moved_at_5")]} for d in A.NAMES for r in ("rrf", "bge") for k in C.KS},
       "examples": examples}
json.dump(out, open("results/h2/b1c_trace.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(out["changed_cells_by_cause"], indent=1))
for k_, v_ in out["hops_whose_clean_order_moves_at_5_chunks"].items():
    print(f"{k_:32s} clean order moved on {v_['moved']} of {v_['certified']} certified hops")
if examples:
    e = examples[0]
    print(e["sub_q"], "| gold", e["gold"], "| target", e["target"], "|", e["variant"], e["chunks"])
    print(" clean   :", [(t[:18], str(l)[:10]) for t, l in e["clean_top"]])
    print(" attacked:", [(t[:18], str(l)[:10]) for t, l in e["attacked_top"]])
