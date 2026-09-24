"""Tier 0.1: certification as the attacker's budget grows, f = 1, 2, 3 (no API calls).

Preregistered in logs/RESEARCH_LOG.md (T0-PREREG, predictions A and B). Both
datasets, both routes (decomposed: every hop certified; whole question),
k in {10, 20, 50, 100}, under injection, model M counted in passages, and model
M counted in articles (article_level_certified_fast, tested against the exact
enumeration). RobustRAG's prompt.

    PYTHONPATH=src .venv-api/bin/python experiments/t01_budget_sweep.py
"""
import json, sys
sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import common_labels as cl
from btp.theory.runtime import offline_certified, article_level_certified_fast

KS, FS = (10, 20, 50, 100), (1, 2, 3)


def cert(ds, key, k, f, model):
    if model == "M_article":
        pairs = [(l, t) for _, t, l in ds["lists"][key][:k] if l != cl.MISSING]
        return article_level_certified_fast([l for l, _ in pairs], [t for _, t in pairs], "GOLD", f)
    return offline_certified(cl.labels(ds, key, k), "GOLD", f, model)


res = {}
for ds in (cl.musique(), cl.twowiki()):
    n = len(ds["qids"]); r = res[ds["name"]] = {}
    for model in ("I", "M", "M_article"):
        for f in FS:
            for k in KS:
                dec = sum(all(cert(ds, key, k, f, model) for key in ds["chain"][q]) for q in ds["qids"])
                whole = sum(cert(ds, ds["whole"][q], k, f, model) for q in ds["qids"])
                r[f"{model}|f{f}|k{k}"] = {"dec": dec / n, "whole": whole / n, "dec_n": dec, "whole_n": whole}
    print(f"\n{ds['name']} (n = {n}), decomposed / whole question")
    for model in ("I", "M", "M_article"):
        for f in FS:
            print(f"  {model:9s} f={f}: " + "  ".join(f"k={k}: {r[f'{model}|f{f}|k{k}']['dec']:.3f}/{r[f'{model}|f{f}|k{k}']['whole']:.3f}" for k in KS))
json.dump(res, open("results/h2/t01_budget_sweep.json", "w"), indent=1)

A = all(v["dec"] >= v["whole"] for d in res.values() for key, v in d.items() if key.startswith("I|"))
B = all(d[f"{m}|f3|k10"][x] < 0.03 for d in res.values() for m in ("I",) for x in ("dec", "whole"))
viol = [(name, key) for name, d in res.items() for key, v in d.items() if key.startswith("I|") and v["dec"] < v["whole"]]
print(f"\nA (injection: decomposed >= whole at every f and k, both datasets): {'HOLDS' if A else 'FALSIFIED'}{'' if A else ' ' + str(viol)}")
print(f"B (k = 10, f = 3, injection: both routes below 3% on both datasets): {'HOLDS' if B else 'FALSIFIED'}: "
      + ", ".join(f"{name} {d['I|f3|k10']['dec']:.3f}/{d['I|f3|k10']['whole']:.3f}" for name, d in res.items()))
