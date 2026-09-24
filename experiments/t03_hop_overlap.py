"""Tier 0.3: why the product rule broke at k = 50 (no API calls).

Preregistered in logs/RESEARCH_LOG.md (T0-PREREG, predictions D and E). For
adjacent hops of the same question: do their top-k lists share passages or
articles, and are their certification outcomes correlated (phi), overall and
split by whether the lists share an article? Injection, RobustRAG's prompt.

    PYTHONPATH=src .venv-api/bin/python experiments/t03_hop_overlap.py
"""
import json, math, sys
sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import common_labels as cl
from btp.theory.runtime import offline_certified


def phi(pairs):
    n11 = sum(a and b for a, b in pairs); n10 = sum(a and not b for a, b in pairs)
    n01 = sum(b and not a for a, b in pairs); n00 = sum(not a and not b for a, b in pairs)
    den = math.sqrt((n11 + n10) * (n01 + n00) * (n11 + n01) * (n10 + n00))
    return (n11 * n00 - n10 * n01) / den if den else float("nan"), len(pairs)


res = {}
for ds in (cl.chains("4hop1", 4), cl.musique(), cl.twowiki()):
    for k in (10, 50):
        pairs_all, pairs_shared, pairs_apart = [], [], []
        shared_art = shared_row = total = 0
        for q in ds["qids"]:
            keys = ds["chain"][q]
            C = [offline_certified(cl.labels(ds, key, k), "GOLD", 1, "I") for key in keys]
            for i in range(len(keys) - 1):
                a, b = ds["lists"][keys[i]][:k], ds["lists"][keys[i + 1]][:k]
                sa = bool({t for _, t, _ in a} & {t for _, t, _ in b}); sr = bool({r for r, _, _ in a} & {r for r, _, _ in b})
                total += 1; shared_art += sa; shared_row += sr
                pairs_all.append((C[i], C[i + 1])); (pairs_shared if sa else pairs_apart).append((C[i], C[i + 1]))
        r = {"pairs": total, "share_article": shared_art / total, "share_passage": shared_row / total,
             "phi_all": phi(pairs_all), "phi_shared": phi(pairs_shared), "phi_apart": phi(pairs_apart)}
        res[f"{ds['name']}|k{k}"] = r
        print(f"{ds['name']:18s} k={k:2d}: adjacent pairs {total}; share an article {r['share_article']:.2f}, share a passage {r['share_passage']:.2f}; "
              f"phi all {r['phi_all'][0]:+.2f} (n={r['phi_all'][1]}), shared {r['phi_shared'][0]:+.2f} (n={r['phi_shared'][1]}), apart {r['phi_apart'][0]:+.2f} (n={r['phi_apart'][1]})")
json.dump(res, open("results/h2/t03_hop_overlap.json", "w"), indent=1)
c = res["MuSiQue 4hop1|k50"]; c10 = res["MuSiQue 4hop1|k10"]
print(f"\nD (4-hop chains share articles more at k = 50): {c10['share_article']:.2f} -> {c['share_article']:.2f}: {'HOLDS' if c['share_article'] > c10['share_article'] else 'FALSIFIED'}")
print(f"E (k = 50: phi > 0, larger when lists share an article): phi {c['phi_all'][0]:+.2f}, shared {c['phi_shared'][0]:+.2f} vs apart {c['phi_apart'][0]:+.2f}: "
      f"{'HOLDS' if c['phi_all'][0] > 0 and c['phi_shared'][0] > c['phi_apart'][0] else 'FALSIFIED'}")
