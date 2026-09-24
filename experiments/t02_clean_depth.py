"""Tier 0.2: depth within the same chains (no API calls).

Preregistered in logs/RESEARCH_LOG.md (T0-PREREG, prediction C). N8 compared
3-hop and 4-hop questions, which are different items, so depth was confounded
with difficulty. Here the 244 `4hop1` chains are cut to their first 2, 3 and 4
hops: the same questions at increasing depth. End to end can only fall as hops
are added (it is a conjunction over the same chain); the test is whether the
product of the per-hop rates predicts it.

    PYTHONPATH=src .venv-api/bin/python experiments/t02_clean_depth.py
"""
import json, math, sys
sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import common_labels as cl
from btp.theory.runtime import offline_certified


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [max(0, c - h), min(1, c + h)]


ds = cl.chains("4hop1", 4); n = len(ds["qids"]); res = {}
for k in (10, 50):
    for m in ("I", "M"):
        C = {q: [offline_certified(cl.labels(ds, key, k), "GOLD", 1, m) for key in ds["chain"][q]] for q in ds["qids"]}
        rates = [sum(C[q][i] for q in ds["qids"]) / n for i in range(4)]
        for h in (2, 3, 4):
            e = sum(all(C[q][:h]) for q in ds["qids"]); ci = wilson(e, n); prod = math.prod(rates[:h])
            res[f"k{k}|{m}|{h}"] = {"e2e": e / n, "e2e_n": e, "ci": ci, "product": prod, "inside": ci[0] <= prod <= ci[1], "rates": rates[:h]}
            print(f"k={k:2d} {m} first {h} hops: end to end {e}/{n} = {e / n:.3f} [{ci[0]:.3f}, {ci[1]:.3f}], product {prod:.4f}, inside {ci[0] <= prod <= ci[1]}")
json.dump(res, open("results/h2/t02_clean_depth.json", "w"), indent=1)
c10 = all(res[f"k10|{m}|{h}"]["inside"] for m in ("I", "M") for h in (2, 3, 4))
c50 = any(not res[f"k50|I|{h}"]["inside"] for h in (2, 3, 4))
print(f"\nC: inside at k = 10 for all prefixes and both models: {c10}; outside for some prefix at k = 50 under injection: {c50} -> {'HOLDS' if c10 and c50 else 'FALSIFIED'}")
