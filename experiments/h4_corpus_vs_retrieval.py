"""Is the missing support absent from the CORPUS, or present but unretrieved?

"Retrieval is the bottleneck" and "the corpus cannot support a certificate" are
different claims with different remedies. A better retriever fixes the first and
nothing fixes the second. This separates them as far as the evidence soundly
allows, which is not symmetric.

R = number of passages in the 21,015,324-passage corpus whose title+text matches
the gold answer as an FTS5 stemmed phrase, max over gold aliases
(results/h2/oracle_R_fts5.json).

The asymmetry that governs what can be concluded:

  R < 2f+1   SOUND evidence of corpus limitation. A supporting passage must
             contain the answer, so support <= R. If the whole corpus holds
             fewer than 2f+1 passages containing the answer string, no retriever
             can assemble 2f+1 supporting ones. Nothing fixes this item.

  R >= 2f+1  NOT evidence of retrieval limitation. R counts the answer string
             ANYWHERE, and most occurrences are irrelevant to the sub-question:
             "Steve Hillage" matches 193 passages, almost none of which answer
             the hop. H4a measured precision(support | string hit) falling
             0.736 -> 0.401 with depth among RETRIEVED passages, and over the
             whole corpus it would be far lower. So this bucket is INCONCLUSIVE
             and is labelled as such, not as "retrieval's fault".

Only the sound direction is counted. No API calls.
"""
import json, math, statistics as st

def wilson(k, n, z=1.96):
    if n == 0: return (0.0, 0.0)
    p=k/n; d=1+z*z/n; c=(p+z*z/(2*n))/d
    h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return (max(0.,c-h), min(1.,c+h))

R = {(r["qid"], r["hop"]): r["R_fts5_max"]
     for r in json.load(open("results/h2/oracle_R_fts5.json"))["rows"]}

judged = {}
for l in open("runs/h2_judge_n300/rows.jsonl"):
    r = json.loads(l)
    for p in r["passages"]:
        if p["rank"] < 20: judged[(r["key"], p["rank"])] = bool(p["judge"])
deep = set()
for l in open("runs/h4a_depth/judgments.jsonl"):
    j = json.loads(l); judged[(j["key"], j["rank"])] = bool(j["supports"]); deep.add(j["key"])
def rj(q, h, k): return sum(1 for r in range(k) if judged.get((f"{q}|{h}", r), False))

qids = sorted({q for q, _ in R})
print(f"n items {len(qids)}, corpus 21,015,324 passages\n")
print("R distribution (passages containing the gold answer string)")
for hop in (0, 1):
    v = sorted(R[(q, hop)] for q in qids)
    print(f"  hop{hop}: median {st.median(v):.0f}  mean {st.mean(v):.0f}  "
          f"min {v[0]}  p10 {v[len(v)//10]}  max {v[-1]}")

out = {"n": len(qids), "buckets": {}}
for f in (1, 2):
    need = 2*f + 1
    corpus_limited = [q for q in qids if min(R[(q,0)], R[(q,1)]) < need]
    print(f"\nf={f}, need {need} supporting passages per hop")
    n = len(qids); c = len(corpus_limited); lo, hi = wilson(c, n)
    print(f"  SOUNDLY corpus-limited (R < {need} on some hop): "
          f"{c}/{n} = {c/n:.3f} [{lo:.3f}, {hi:.3f}]")
    print(f"  remaining {n-c} items have R >= {need} on both hops, which is "
          f"INCONCLUSIVE, not 'retrieval's fault'")
    # among the k=100-judged slice, how many short items are NOT corpus-limited
    dq = sorted({k.split("|")[0] for k in deep
                 if f"{k.split('|')[0]}|0" in deep and f"{k.split('|')[0]}|1" in deep})
    short = [q for q in dq if not all(rj(q,h,100) >= need for h in (0,1))]
    sc = [q for q in short if min(R[(q,0)], R[(q,1)]) < need]
    print(f"  of the {len(short)}/{len(dq)} items still short at k=100: "
          f"{len(sc)} are soundly corpus-limited, {len(short)-len(sc)} inconclusive")
    out["buckets"][f"f{f}"] = dict(n=n, corpus_limited=c,
                                   short_at_k100=len(short), short_corpus_limited=len(sc),
                                   n_deep=len(dq))

print(f"\n{'='*72}")
print("Reading: a small minority of items are PROVABLY beyond any retriever.")
print("For the large majority the corpus contains enough answer-string matches,")
print("but that is weak evidence: those matches are mostly not supporting")
print("passages. This analysis bounds corpus limitation from below and does NOT")
print("establish that better retrieval would close the rest.")
json.dump(out, open("results/h4a/corpus_vs_retrieval.json","w"), indent=2)
print("-> results/h4a/corpus_vs_retrieval.json")
