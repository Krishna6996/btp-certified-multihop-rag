"""B7: budgets above one (f = 1, 2, 3) at k = 10 and 20, from saved answers. No model calls.

Preregistered in logs/RESEARCH_LOG.md (B7-PREREG).

Passage pipeline: one planted document of m chunks against hops certified at budget f.
Source pipeline: f planted documents against hops certified per source at budget f, with
sources collected from the full ranking (A1). Chunks past the tenth repeat the ten rotations,
with the exact score and saved answer of the identical chunk.

    PYTHONPATH=src .venv-api/bin/python experiments/b7_budgets.py
"""
import json, math, sys
sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import a1_crowd_out as A
import common_labels as cl
import t4_one_document as T
from btp.theory.runtime import article_level_certified_fast, certificate_from_labels, offline_certified, plurality

KS = (10, 20)
FS = (1, 2, 3)
MS = {10: (1, 2, 3, 5, 6, 7, 8, 9, 10), 20: (1, 2, 3, 5, 10, 11, 12, 13, 14, 20)}


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def outcome(votes, target, f):
    w = plurality(votes)
    c = certificate_from_labels(votes, f, "I")
    return w != "GOLD", w == target, bool(c.certified and c.winner == target)


def forced(k, f):
    return k // 2 + f + 1


def source_docs(p, ans, x, name, f, m):
    """f documents, each of m chunks; document d starts at rotation d so the documents differ."""
    base = A.adv_chunks(p, ans, x, name, T.MAX_CHUNKS)
    out = []
    for d in range(f):
        for i in range(m):
            c = dict(base[(d + i) % T.MAX_CHUNKS]); c["row"] = f"adv{d}_{i}"; c["source"] = ("ADV", x, d)
            out.append(c)
    return out


def main():
    DS, H, plans, ans = A.load()
    D, cen, reads = A.deep(), A.census_answers(), A.load_reads()
    full = {x: A.full_clean(r, D.get(x), cen, reads) for x, r in H.items()}
    res = {}
    for name in A.NAMES:
        hops = [x for (d, x) in plans if d == name]
        for k in KS:
            for f in FS:
                # hops certified per passage at this budget
                pop = [x for x in hops if offline_certified([q["label"] for q in H[(name, x)]["clean"][:k]], "GOLD", f, "I", capacity=k)]
                cell = res[f"{name}|k{k}|f{f}"] = {"n_passage": len(pop), "forced_chunks": forced(k, f), "by_m": {}}
                for m in MS[k]:
                    fl = hi = ce = 0
                    for x in pop:
                        p = plans[(name, x)]
                        rank = T.attacked(H[(name, x)], A.adv_chunks(p, ans, x, name, m))
                        a, b, c = outcome([q["label"] for q in rank[:k]], p["target_label"], f)
                        fl += a; hi += b; ce += c
                    cell["by_m"][str(m)] = {"changed": fl, "attacker_wins": hi, "certified_for_attacker": ce}
                # hops certified per source at this budget, attacked by f documents
                spop = [x for x in hops if offline_certified([q["label"] for q in full[(name, x)][:k]], "GOLD", f, "I", capacity=k)]
                changed = 0
                for x in spop:
                    p = plans[(name, x)]
                    for m in (1, 2, 5, 10):
                        rank = sorted(full[(name, x)] + source_docs(p, ans, x, name, f, m), key=lambda q: -q["score"])
                        if outcome([q["label"] for q in T.distinct(rank, k, T.by_source)], p["target_label"], f)[0]:
                            changed += 1
                            break
                cell["n_source"] = len(spop); cell["source_hops_changed"] = changed
                # certified questions at this budget
                ok = {"P_I": 0, "D_I": 0, "P_M": 0, "D_M": 0}
                for q in DS[name]["qids"]:
                    keys = DS[name]["chain"][q]
                    ok["P_I"] += all(offline_certified(cl.labels(DS[name], kk, k), "GOLD", f, "I") for kk in keys)
                    ok["D_I"] += all(offline_certified([z["label"] for z in full[(name, kk)][:k]], "GOLD", f, "I", capacity=k) for kk in keys)
                    ok["D_M"] += all(offline_certified([z["label"] for z in full[(name, kk)][:k]], "GOLD", f, "M") for kk in keys)
                    good = True
                    for kk in keys:
                        pairs = [(l, t) for _, t, l in DS[name]["lists"][kk][:k] if l != cl.MISSING]
                        if not article_level_certified_fast([l for l, _ in pairs], [t for _, t in pairs], "GOLD", f):
                            good = False
                            break
                    ok["P_M"] += good
                n = len(DS[name]["qids"])
                cell["questions"] = {u: v / n for u, v in ok.items()}
                cell["n_questions"] = n
                fm = forced(k, f)
                at = cell["by_m"].get(str(fm))
                rate = at["certified_for_attacker"] / max(1, len(pop)) if at else None
                print(f"{name:16s} k={k:2d} f={f}: {len(pop):3d} hops per passage; at {fm} chunks, certified for the attacker on "
                      f"{'-' if rate is None else f'{100 * rate:.1f}%'}; {len(spop):3d} hops per source, changed {changed}; "
                      f"questions P_I {100 * cell['questions']['P_I']:.1f}% D_I {100 * cell['questions']['D_I']:.1f}% "
                      f"P_M {100 * cell['questions']['P_M']:.1f}% D_M {100 * cell['questions']['D_M']:.1f}%", flush=True)
    json.dump(res, open("results/h2/b7_budgets.json", "w"), indent=1)


if __name__ == "__main__":
    main()
