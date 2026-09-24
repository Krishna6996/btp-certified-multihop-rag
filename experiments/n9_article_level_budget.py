"""N9: model M when the attacker edits whole ARTICLES, not single passages.

DPR splits each Wikipedia article into 100-word passages, and a retrieved top-k
often holds several passages of one article. Under model M (the attacker
modifies existing documents) someone who edits one article controls every
retrieved passage of it. This re-checks each passage-level model M certificate
against that attacker exactly: for every choice of f articles and every target
label u (each existing label, or a fresh one), flip all their retrieved
passages to u and require the gold label to stay the strict winner.
Injection is unaffected (planted passages are new documents). No API calls.
"""
import json, sys
sys.path.insert(0, "src"); sys.path.insert(0, "experiments")
exec(open("slides/extract_numbers_v2.py").read().split("out = {")[0])

from btp.theory.runtime import article_level_certified

res = {}
for arm in ("A", "B"):
    for k in (10, 20, 50, 100):
        ph = {}; ah = {}
        for r in rows:
            L = LAB[(arm, r["key"])][:k]; T_ = [p["title"] for p in r["passages"][:k]]
            ph[r["key"]] = offline_certified([x for x in L if x is not M_], "GOLD", 1, "M")
            ah[r["key"]] = ph[r["key"]] and article_level_certified([x for x, _ in zip(L, T_) if x is not M_], [t for x, t in zip(L, T_) if x is not M_], "GOLD", 1)
        pe = sum(ph[f"{q}|0"] and ph[f"{q}|1"] for q in items); ae = sum(ah[f"{q}|0"] and ah[f"{q}|1"] for q in items)
        res[f"{arm}_k{k}"] = {"passage_level_hops": sum(ph.values()), "article_level_hops": sum(ah.values()),
                              "passage_level_e2e": pe, "article_level_e2e": ae, "n": N}
        print(f"arm {arm} k={k:3d}: model M hops certified {sum(ph.values())} -> {sum(ah.values())} under a 1-article attacker; "
              f"end-to-end {pe}/{N} ({pe/N:.1%}) -> {ae}/{N} ({ae/N:.1%})")
json.dump(res, open("results/h2/n9_article_level_budget.json", "w"), indent=1)
