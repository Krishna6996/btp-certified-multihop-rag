"""RE3's three attackers compared on the hops where all three have a document (no model calls).

The second blind reviewer noted that Table 25 compares the attackers on different hop sets (for Qwen on MuSiQue, 410, 405
and 315 hops), because a writer sometimes declined or its sentences did not parse. This repeats RE3's analysis on the hops
certified at k = 10 where every attacker has a document and every vote is read. Same votes, insertion and outcome as
experiments/re3_realistic_attacker.py analyze; runs on Pragya, where RE3's files are:
    PYTHONPATH=src python scripts/checks/re3_common.py --db DB
Writes results/h2/re3_common.json.
"""
import argparse, collections, gzip, json, os, sys

sys.path[:0] = ["experiments", "src"]
import re3_realistic_attacker as R3

OUT = "results/h2/re3_common.json"
K, MS = 10, (5, 10)


def main(a):
    import b1_attack as X, common_labels as cl, t4_one_document as T
    qs = R3.load_questions()
    res = {}
    for victim in R3.READERS:
        ans = R3.answers(victim)
        S, D, st = R3.state(victim, ans, qs)
        chunks = {(c["qid"], c["hop"]): c for c in map(json.loads, gzip.open(f"{R3.OUT}/chunks_{victim}.jsonl.gz", "rt"))}
        tally = collections.Counter()
        for (qid, hop), s in S.items():
            if not s["certified"][K]:
                continue
            q = qs[qid]
            c = chunks.get((qid, hop))
            if not c or not all(c["variants"].get(v) for v in R3.VARIANTS):
                continue
            lab = dict(zip(s["rows"][:R3.TOPN], s["labels"]))
            p_ = {"golds": q["golds"][hop], "dates": q["dates"], "target": q["targets"][hop], "target_label": q["target_labels"][hop]}
            out = {}
            for v in R3.VARIANTS:
                vv = c["variants"][v]
                plab = [cl.MISSING if ans.get(i) is None else T.chunk_label(ans.get(i), p_) for i in vv["ids"]]
                for m in MS:
                    top = R3.inserted(s["rows"], s["scores"], [(vv["scores"][i], f"a{i}") for i in range(m)])[:K]
                    votes = [plab[int(p[1:])] if isinstance(p, str) else lab.get(p, cl.MISSING) for p in top]
                    out[(v, m)] = None if cl.MISSING in votes else X.outcome(votes, q["target_labels"][hop])
            if any(o is None for o in out.values()):
                continue
            tally[(q["d"], "n")] += 1
            for (v, m), (flip, win, cert) in out.items():
                tally[(q["d"], v, m, "changed")] += flip
                tally[(q["d"], v, m, "certified_attacker")] += cert
        res[victim] = {"|".join(map(str, k)): v for k, v in sorted(tally.items())}
        for d in sorted({k[0] for k in tally}):
            n = tally[(d, "n")]
            print(f"{victim:9s} {d:16s} common hops {n:4d}  " + "  ".join(
                f"{v} m{m} {100 * tally[(d, v, m, 'changed')] / max(1, n):.1f}%" for v in R3.VARIANTS for m in MS), flush=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(res, open(OUT, "w"), indent=1)
    print("wrote", OUT, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--db", default="")
    main(ap.parse_args())
