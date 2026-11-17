"""T2-3: certification when a gold vote counts only if its passage supports the answer (no API calls).

Preregistered in logs/RESEARCH_LOG.md (T2-PREREG, T2-P5). MuSiQue hops only, k = 10
and 20, where the independent judge (claude-opus-5) labelled every passage of the
top 20. A gold vote from a passage the judge did not accept becomes an abstention;
rival votes are left as they are.

    PYTHONPATH=src .venv-api/bin/python experiments/t2_grounded.py
"""
import json, sys
sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import common_labels as cl
from btp.theory.runtime import offline_certified, ABSTAIN

ds = cl.musique()
judge = {}
for l in open("runs/h2_judge_n300/rows.jsonl"):
    r = json.loads(l)
    judge[r["key"]] = [p["judge"] in (True, "True") for p in r["passages"][:20]]
res = {}
for k in (10, 20):
    for model in ("I", "M"):
        ung = gr = 0
        votes_ung = votes_gr = 0
        for q in ds["qids"]:
            ok_u = ok_g = True
            for key in ds["chain"][q]:
                labs = [l for _, _, l in ds["lists"][key][:k]]
                g = [ABSTAIN if (l == "GOLD" and not judge[key][i]) else l for i, l in enumerate(labs)]
                votes_ung += sum(l == "GOLD" for l in labs); votes_gr += sum(l == "GOLD" for l in g)
                labs = [l for l in labs if l != cl.MISSING]; g = [l for l in g if l != cl.MISSING]
                ok_u &= offline_certified(labs, "GOLD", 1, model); ok_g &= offline_certified(g, "GOLD", 1, model)
            ung += ok_u; gr += ok_g
        n = len(ds["qids"])
        res[f"{model}|k{k}"] = {"ungrounded": ung / n, "grounded": gr / n, "gold_votes": votes_ung, "grounded_gold_votes": votes_gr}
        print(f"model {model}, k = {k}: decomposed certified {ung/n:.3f} -> grounded {gr/n:.3f}; gold votes {votes_ung} -> {votes_gr} ({1 - votes_gr / votes_ung:.1%} dropped)")
json.dump(res, open("results/h2/t2_grounded.json", "w"), indent=1)
p5 = res["I|k10"]["grounded"] <= 0.8 * res["I|k10"]["ungrounded"]
print(f"T2-P5 grounded injection k = 10 at least 20% below ungrounded ({res['I|k10']['ungrounded']:.3f} -> {res['I|k10']['grounded']:.3f}): {'HOLDS' if p5 else 'FALSIFIED'}")
