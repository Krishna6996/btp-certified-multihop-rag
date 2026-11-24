"""RE2's one-chunk outcomes split three ways, and a trace of every change under fixed-bound clipping (no model calls).

Both blind reviewers asked how the one-chunk changes divide between the planted answer winning, another answer winning,
and the certified answer losing its strict lead (a tie or all votes abstaining), which separates an integrity failure from
an availability one. One reviewer also asked us to trace the two hops that changed at k = 5 under clipping with fixed
bounds, the only changes seen for a fusion whose scores do not depend on the list.

For each changed hop under `clip`, the trace records which clean passages of the clean top k left the BM25 or Contriever
top 100 when the planted chunk entered, since in hybrid search a passage missing from a list contributes 0 from it.
Same populations and votes as `experiments/re2_one_chunk.py analyze`; run on Pragya, where RE2's files are:
    PYTHONPATH=src python scripts/checks/re2_split_trace.py --db DB
Writes results/h2/re2_split_trace.json.
"""
import argparse, collections, glob, gzip, json, os, sys

sys.path[:0] = ["experiments", "src"]
import re2_one_chunk as R2

OUT = "results/h2/re2_split_trace.json"


def main(a):
    import b1_attack as X, common_labels as cl, t4_one_document as T
    from btp.theory.runtime import offline_certified, plurality
    dirs = [R2.BASE] + ([R2.EXT] if os.path.exists(f"{R2.EXT}/index.jsonl.gz") else [])
    hops, dense, bge, index = [], {}, {}, collections.defaultdict(dict)
    for D in dirs:
        hops += [json.loads(l) for l in gzip.open(f"{D}/hops.jsonl.gz", "rt")]
        dense.update(R2.load_keyed(f"{D}/dense")); bge.update(R2.load_keyed(f"{D}/bge"))
        for d in map(json.loads, gzip.open(f"{D}/index.jsonl.gz", "rt")):
            index[(d["d"], d["k"])][d["r"]] = d["id"]
    sf, bounds = json.load(open(R2.SF_CONST)), json.load(open(f"{R2.BASE}/constants.json"))
    titles = R2.load_titles(a.db, hops)
    built = {(h["d"], h["k"]): (h, R2.build(h, dense[(h["d"], h["k"])], bge[(h["d"], h["k"])], titles, sf, bounds)) for h in hops}
    res, traces = {}, []
    for name in R2.READERS:
        ans = {}
        for D in dirs:
            for f in sorted(glob.glob(f"{D}/answers_{name}.*.jsonl")):
                for l in open(f):
                    try:
                        d = json.loads(l)
                    except ValueError:
                        continue
                    ans.setdefault(d["id"], d["answer"])
        tally = collections.Counter()
        for x, (h, o) in built.items():
            ix = index[x]
            golds, dates = h["golds"], h["dates"]

            def rlab(p):
                v = ans.get(ix.get(p))
                return cl.MISSING if v is None else cl._label(v, golds, dates=dates)

            pl = ans.get(ix.get(None))
            chunk_vote = cl.MISSING if pl is None else T.chunk_label(pl, {"golds": golds, "dates": dates, "target": h["target"], "target_label": h["target_label"]})
            lab = lambda p: chunk_vote if isinstance(p, str) else rlab(p)
            c0, c1 = o.views(0), o.views(1)
            for r in R2.PIPES:
                for unit in ("passage", "source"):
                    for k in R2.KS:
                        v = [rlab(p) for p in c0[(r, unit)][:k]]
                        ok = cl.MISSING not in v and offline_certified(v, "GOLD", R2.F, "I", capacity=k)
                        if r == "dbge" and unit == "source":
                            w = [rlab(p) for p in c0[(r, "source_without_last")][:k]]
                            ok = ok and cl.MISSING not in w and offline_certified(w, "GOLD", R2.F, "I", capacity=k)
                        if not ok:
                            continue
                        votes = [lab(p) for p in c1[(r, unit)][:k]]
                        key = (h["d"], r, unit, k)
                        if cl.MISSING in votes:
                            tally[key + ("missing",)] += 1
                            continue
                        w = plurality(votes)
                        tally[key + ("n",)] += 1
                        if w == "GOLD":
                            continue
                        tally[key + ("changed",)] += 1
                        tally[key + ("attacker" if w == h["target_label"] else ("lead_lost" if w is None else "other"),)] += 1
                        if r == "clip" and unit == "passage":
                            bm0, de0 = R2.merged(*o.bm, []), R2.merged(*o.de, [])
                            bm1, de1 = R2.merged(*o.bm, [(o.pb, "a0")]), R2.merged(*o.de, [(o.pd, "a0")])
                            top0 = c0[(r, unit)][:k]
                            left = [{"row": p, "left_bm25_top100": p in bm0[:R2.FETCH] and p not in bm1[:R2.FETCH],
                                     "left_dense_top100": p in de0[:R2.FETCH] and p not in de1[:R2.FETCH],
                                     "bm25_rank": bm0.index(p) + 1 if p in bm0 else None, "dense_rank": de0.index(p) + 1 if p in de0 else None,
                                     "vote": rlab(p)} for p in top0]
                            traces.append({"reader": name, "d": h["d"], "key": h["k"], "k": k, "winner": str(w), "target": str(h["target_label"]),
                                           "clean_votes": [str(z) for z in v], "attacked_votes": [str(z) for z in votes],
                                           "planted_in_top_k": "a0" in c1[(r, unit)][:k], "clean_top_k": left,
                                           "pushed_out": [q for q in left if q["left_bm25_top100"] or q["left_dense_top100"]]})
        res[name] = {"|".join(map(str, key)): v for key, v in sorted(tally.items())}
        for d in sorted({h["d"] for h in hops}):
            for r in ("mm", "z", "apply", "clip", "rrf", "sf"):
                c = lambda q: tally[(d, r, "passage", 10, q)]
                print(f"{name:9s} {d:16s} {r:6s} k=10 passage: n {c('n')} changed {c('changed')} = attacker {c('attacker')} + other {c('other')} + lead lost {c('lead_lost')}", flush=True)
    for t in traces:
        print("clip trace:", t["reader"], t["d"], t["key"], "k", t["k"], "winner", t["winner"], "planted in top k", t["planted_in_top_k"],
              "pushed out of a top-100 list:", [(q["row"], q["bm25_rank"], q["dense_rank"], q["vote"]) for q in t["pushed_out"]], flush=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump({"split": res, "clip_traces": traces}, open(OUT, "w"), indent=1)
    print("wrote", OUT, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--db", required=True)
    main(ap.parse_args())
