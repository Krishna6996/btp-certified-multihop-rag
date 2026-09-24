"""Tier 0.7: one set of saved votes, many certified numbers (no API calls).

The same per-passage answers give very different "certified end to end"
figures depending on choices papers rarely state together: threat model and its
budget unit, prompt, answer matching, aggregation, and offline vs runtime.
Everything here is read from results already on disk; cells that were never
run are marked as such rather than estimated.

    PYTHONPATH=src .venv-api/bin/python experiments/t07_config_spread.py
"""
import json

D = json.load(open("slides/deck_v2.json")); T01 = json.load(open("results/h2/t01_budget_sweep.json"))
T04 = json.load(open("results/h2/t04_runtime_rates.json")); W1 = json.load(open("results/h2/w1_twowiki.json"))
KW2 = json.load(open("results/h2/w1_keyword_paired.json"))
ks = D["ks"]; ix = {k: ks.index(k) for k in (10, 20)}
rows = []
def add(ds, config, k10, k20):
    rows.append({"dataset": ds, "config": config, "k10": k10, "k20": k20})
# MuSiQue, decomposed route
add("MuSiQue", "model M, passages, our prompt, string match, majority", D["e2e"]["A_M"][0], D["e2e"]["A_M"][1])
add("MuSiQue", "model M, articles, our prompt, string match, majority", D["article"]["A"][0][1], D["article"]["A"][1][1])
add("MuSiQue", "model M, passages, RobustRAG prompt, string match, majority", D["e2e"]["B_M"][0], D["e2e"]["B_M"][1])
add("MuSiQue", "model M, passages, RobustRAG prompt, semantic match, majority", D["semantic"]["M"][0], D["semantic"]["M"][1])
add("MuSiQue", "model M, articles, RobustRAG prompt, string match, majority", D["article"]["B"][0][1], D["article"]["B"][1][1])
add("MuSiQue", "runtime check W - U > 2f (deployable), RobustRAG prompt", T04["MuSiQue"]["10"]["dec_runtime_correct"], T04["MuSiQue"]["20"]["dec_runtime_correct"])
add("MuSiQue", "injection, our prompt, string match, majority", D["e2e"]["A_I"][0], D["e2e"]["A_I"][1])
add("MuSiQue", "injection, RobustRAG prompt, string match, majority", D["e2e"]["B_I"][0], D["e2e"]["B_I"][1])
add("MuSiQue", "injection, RobustRAG prompt, semantic match, majority", D["semantic"]["I"][0], D["semantic"]["I"][1])
add("MuSiQue", "injection, RobustRAG prompt, RobustRAG keyword certificate", D["keyword"]["10"], D["keyword"]["20"])
# 2Wiki, decomposed route
add("2Wiki", "model M, passages, RobustRAG prompt, string+date match, majority", W1["k"]["10"]["M"]["e2e"], W1["k"]["20"]["M"]["e2e"])
add("2Wiki", "model M, articles, RobustRAG prompt, majority", T01["2WikiMultihopQA"]["M_article|f1|k10"]["dec"], T01["2WikiMultihopQA"]["M_article|f1|k20"]["dec"])
add("2Wiki", "runtime check W - U > 2f (deployable), RobustRAG prompt", T04["2WikiMultihopQA"]["10"]["dec_runtime_correct"], T04["2WikiMultihopQA"]["20"]["dec_runtime_correct"])
add("2Wiki", "injection, RobustRAG prompt, string+date match, majority", W1["k"]["10"]["I"]["e2e"], W1["k"]["20"]["I"]["e2e"])
add("2Wiki", "injection, RobustRAG prompt, RobustRAG keyword certificate", KW2["10"]["dec"], KW2["20"]["dec"])
json.dump(rows, open("results/h2/t07_config_spread.json", "w"), indent=1)
for ds in ("MuSiQue", "2Wiki"):
    sub = [r for r in rows if r["dataset"] == ds]
    print(f"\n{ds}: decomposed end to end, f = 1 (not run: semantic matching on 2Wiki, our prompt on 2Wiki)")
    for r in sub:
        print(f"  {r['config']:68s} k=10 {100 * r['k10']:5.1f}%   k=20 {100 * r['k20']:5.1f}%")
    lo, hi = min(r["k10"] for r in sub), max(r["k10"] for r in sub)
    print(f"  spread at k = 10: {100 * lo:.1f}% to {100 * hi:.1f}% on the same saved answers")
