"""G1, stage 1: how much could nominate-then-corroborate (theory note N5) certify? Saved reads only, no model calls.

Votes are one per source on the BM25 ranking, f = 1. A hop passes when
  (a) the correct answer has at least f + 1 votes in the top k - f sources, and
  (b) for every nominable rival u, H(correct) - H(u) > f,
where u is nominable if it has f + 1 votes in the top k or a vote in the top k - f, and H counts distinct articles
giving that answer. Rival pools have not been searched, so H(u) is undercounted and this is an UPPER ESTIMATE.
It decides whether stage 2, which reads the rival pools, is worth paying for.

    PYTHONPATH=src .venv-api/bin/python experiments/g1_corroboration.py
"""
import collections, json, sqlite3, sys

sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import a1_crowd_out as A, b1_attack as X, b1c_hybrid as C, common_labels as cl, t4_one_document as T
from btp.theory.runtime import offline_certified

F, KS = 1, (10, 20)


def main():
    DS, H, _, _ = A.load()
    deep = A.deep()
    answers, _ = C.all_answers(X, H)
    by_hop = collections.defaultdict(list)
    for (d, x, r), v in answers.items():
        if (d, x) in H:
            by_hop[(d, x)].append((r, v))
    need = sorted({r for v in by_hop.values() for r, _ in v})
    con = sqlite3.connect(f"file:{T.DB}?mode=ro", uri=True)
    titles = {}
    for b in range(0, len(need), 900):
        part = need[b:b + 900]
        for i, t in con.execute(f"SELECT id, c0 FROM psgs_content WHERE id IN ({','.join('?' * len(part))})", part):
            titles[i] = t
    print(f"{len(answers):,} saved reads over {len(need):,} passages", flush=True)
    per = {}
    for (d, x), rec in H.items():
        lab = lambda r: (lambda v: cl.MISSING if v is None else cl._label(v, rec["golds"], dates=rec["dates"]))(answers.get((d, x, r)))
        ranked = [dict(p, label=lab(p["row"])) for p in rec["clean"]]
        L = T.distinct(ranked, 10 ** 6, T.by_title) + [{"row": s["row"], "title": s["title"], "label": lab(s["row"])} for s in deep.get((d, x), {}).get("new", [])]
        v = [p["label"] for p in L]
        support = collections.defaultdict(set)
        for r, a in by_hop[(d, x)]:
            l = cl._label(a, rec["golds"], dates=rec["dates"])
            if l != cl.ABSTAIN:
                support[l].add(titles[r])
        for k in KS:
            top, P = v[:k], v[:k - F]
            ok = len(top) == k and cl.MISSING not in top
            rob = ok and offline_certified(top, "GOLD", F, "I", capacity=k)
            nom = ok and P.count("GOLD") >= F + 1
            rivals = {u for u in set(top) if u not in ("GOLD", cl.ABSTAIN, cl.MISSING) and (top.count(u) >= F + 1 or P.count(u) >= 1)}
            n5 = nom and all(len(support["GOLD"]) - len(support[u]) > F for u in rivals)
            per[(d, x, k)] = (bool(rob), bool(nom), bool(n5), len(rivals) if nom else 0)
    res = {}
    for name in A.NAMES:
        qs = DS[name]["qids"]
        hops = [x for (d, x) in H if d == name]
        for k in KS:
            both = lambda j: sum(all(per[(name, y, k)][j] for y in DS[name]["chain"][q]) for q in qs) / len(qs)
            r = res[f"{name}|k{k}"] = {"questions": len(qs), "hops": len(hops), "robust_q": both(0), "nominated_q": both(1), "n5_upper_q": both(2),
                                       "robust_h": sum(per[(name, y, k)][0] for y in hops), "nominated_h": sum(per[(name, y, k)][1] for y in hops), "n5_upper_h": sum(per[(name, y, k)][2] for y in hops),
                                       "rival_pools_to_read": sum(per[(name, y, k)][3] for y in hops)}
            print(f"{name:16s} k={k:2d}: questions robust {100 * r['robust_q']:.1f}%  nominated {100 * r['nominated_q']:.1f}%  N5 upper estimate {100 * r['n5_upper_q']:.1f}%  ({r['n5_upper_q'] / max(1e-9, r['robust_q']):.2f}x)  | hops {r['robust_h']} / {r['nominated_h']} / {r['n5_upper_h']}  | rival pools {r['rival_pools_to_read']}", flush=True)
    json.dump(res, open("results/h2/g1_stage1.json", "w"), indent=1)


if __name__ == "__main__":
    main()
