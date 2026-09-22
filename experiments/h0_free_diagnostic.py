"""Is H0's predictor usable as a FREE pre-certification screen?

H0 is CONFIRMED: retrieved redundancy predicts certification, AUROC 0.916 for
r_judge. But r_judge costs an LLM call per passage, so as stated it is a
scientific finding, not a tool: you would not pay for a judge to decide whether
to pay for a certifier.

r_string scored AUROC 0.875 and is FREE. It is a substring count of the gold
answer in title+text over the retrieved passages... which needs the gold
answer, so it is not deployable either. Two candidates that need NO gold answer
and NO LLM are tested here alongside it:

  n_distinct  number of distinct non-abstain answers among the top k isolated
              extractions. Needs the extractor but not the judge or the gold.
  n1_plurality  the plurality count itself (size of the largest answer block),
              which the certifier already computes.

The real question for a deployment is not AUROC, it is the operating point:
at a threshold t, how many queries get screened out, and how many CERTIFIABLE
ones are thrown away doing it? AUROC hides that. This prints the full table.

Scored at the ITEM level (both hops) as well as per hop, because end-to-end is
what H3 measures and a screen that works per hop can still be useless on the
conjunction.

No API calls.
"""
import json, collections, math

def wilson(k, n, z=1.96):
    if n == 0: return (0.0, 0.0)
    p = k/n; d = 1 + z*z/n
    c = (p + z*z/(2*n))/d
    h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return (max(0.,c-h), min(1.,c+h))

def auroc(scores, labels):
    pairs = sorted(zip(scores, labels))
    ranks = {}; i = 0
    while i < len(pairs):
        j = i
        while j+1 < len(pairs) and pairs[j+1][0] == pairs[i][0]: j += 1
        r = (i+j)/2 + 1
        for t in range(i, j+1): ranks[t] = r
        i = j+1
    pos = sum(l for _, l in pairs); neg = len(pairs) - pos
    if pos == 0 or neg == 0: return None
    rsum = sum(ranks[t] for t, (_, l) in enumerate(pairs) if l)
    return (rsum - pos*(pos+1)/2) / (pos*neg)

K = 20; F = 1
rows = [json.loads(l) for l in open("runs/h2_judge_n300/rows.jsonl")]
summ = {(r["qid"], r["hop"]): r for r in
        (json.loads(l) for l in open("runs/h2_judge_n300/summary_rows.jsonl"))}

# free, gold-free features from the saved extractions
feat = {}
for r in rows:
    labs = [p["extract_label"] for p in r["passages"][:K]]
    nonabs = [l for l in labs if l is not None]
    c = collections.Counter(nonabs)
    feat[(r["qid"], r["hop"])] = {
        "n_answers": len(nonabs),
        "n_distinct": len(c),
        "plurality": max(c.values(), default=0),
        "margin": (lambda v: (v[0]-v[1]) if len(v) > 1 else (v[0] if v else 0))(
                   sorted(c.values(), reverse=True)),
    }

qids = sorted({q for q, _ in summ})
print(f"n items {len(qids)}, k={K}, f={F}\n")

# ---------- AUROC, per hop and at item level ----------
print("AUROC for predicting the offline certificate at f=1, k=20")
print(f"{'feature':<22} {'needs gold?':>12} {'needs LLM?':>11} {'hop0':>7} {'hop1':>7} {'item (both)':>12}")
print("-"*76)
FEATS = [("r_string@20",  "yes", "no",    lambda q,h: summ[(q,h)]["r_string@20"]),
         ("r_judge@20",   "yes", "judge", lambda q,h: summ[(q,h)]["r_judge@20"]),
         ("plurality",    "no",  "extractor", lambda q,h: feat[(q,h)]["plurality"]),
         ("margin",       "no",  "extractor", lambda q,h: feat[(q,h)]["margin"]),
         ("n_answers",    "no",  "extractor", lambda q,h: feat[(q,h)]["n_answers"]),
         ("n_distinct",   "no",  "extractor", lambda q,h: -feat[(q,h)]["n_distinct"])]
cert = {(q,h): bool(summ[(q,h)][f"offline_cert_gold_f{F}@{K}"]) for q in qids for h in (0,1)}
item_cert = {q: cert[(q,0)] and cert[(q,1)] for q in qids}
out = {"k": K, "f": F, "n_items": len(qids), "auroc": {}, "operating_points": {}}
for name, gold, llm, fn in FEATS:
    a0 = auroc([fn(q,0) for q in qids], [cert[(q,0)] for q in qids])
    a1 = auroc([fn(q,1) for q in qids], [cert[(q,1)] for q in qids])
    ai = auroc([min(fn(q,0), fn(q,1)) for q in qids], [item_cert[q] for q in qids])
    print(f"{name:<22} {gold:>12} {llm:>11} {a0:>7.3f} {a1:>7.3f} {ai:>12.3f}")
    out["auroc"][name] = {"hop0": a0, "hop1": a1, "item_min": ai}

# ---------- operating points, item level ----------
base = sum(item_cert.values())
print(f"\nitem-level base rate: {base}/{len(qids)} = {base/len(qids):.3f}\n")
print("SCREEN: keep items with min(feature over both hops) >= t. What does the screen cost?")
for name, gold, llm, fn in [f for f in FEATS if f[0] in ("plurality", "r_string@20")]:
    print(f"\n  feature = {name}  (needs gold: {gold}, needs LLM: {llm})")
    print(f"  {'t':>3} {'kept':>12} {'certifiable kept':>18} {'RECALL':>8} {'PRECISION':>10} {'certifiable LOST':>17}")
    pts = []
    for t in range(0, 7):
        kept = [q for q in qids if min(fn(q,0), fn(q,1)) >= t]
        kc = sum(item_cert[q] for q in kept)
        rec = kc/base if base else 0.0
        pre = kc/len(kept) if kept else 0.0
        lost = base - kc
        lo, hi = wilson(kc, len(kept)) if kept else (0,0)
        print(f"  {t:>3} {len(kept):>5}/{len(qids):<6} {kc:>18} {rec:>8.3f} "
              f"{pre:>10.3f} [{lo:.2f},{hi:.2f}] {lost:>10}")
        pts.append(dict(t=t, kept=len(kept), kept_cert=kc, recall=rec, precision=pre, lost=lost))
    out["operating_points"][name] = pts

json.dump(out, open("results/h2/h0_free_diagnostic.json","w"), indent=2)
print("\n-> results/h2/h0_free_diagnostic.json")
