"""T3: the model's closed-book answer as a vote the corpus attacker cannot change (no API calls).

Preregistered in logs/RESEARCH_LOG.md (T3-PREREG, T3-P1 to T3-P3). For each hop the
closed-book answer m holds w votes; anchored_certified is exact for both threat
models (tested against enumeration).

    PYTHONPATH=src .venv-api/bin/python experiments/t3_memory_anchor.py
"""
import json, sys
sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import common_labels as cl
from btp.theory.runtime import ABSTAIN, anchored_certified, weighted_winner

cb = {(d["dataset"], d["key"]): d["answer"] for d in map(json.loads, open("runs/t2_closed_book/answers.jsonl"))}
rows = {json.loads(l)["key"]: json.loads(l) for l in open("runs/h2_judge_n300/rows.jsonl")}
data = {x["_id"]: x for x in json.load(open("data/2wiki/dev.json"))}
F, WS, KS = 1, (0, 1, 2, 3), (10, 20)
res = {}
for ds in (cl.musique(), cl.twowiki()):
    name, is2 = ds["name"], ds["name"] != "MuSiQue"
    mem = {}
    for q in ds["qids"]:
        for h, key in enumerate(ds["chain"][q]):
            if is2:
                x = data[q]; (_, _, o1), (_, _, o2) = x["evidences"]
                g = [o1] if h == 0 else [x["answer"], o2]
            else:
                g = list(rows[key]["gold"])
            mem[key] = cl._label(cb[(name, key)], g, dates=is2)
    both = [q for q in ds["qids"] if all(mem[k] == "GOLD" for k in ds["chain"][q])]
    other = [q for q in ds["qids"] if q not in set(both)]
    keys = [k for q in ds["qids"] for k in ds["chain"][q]]
    r = res[name] = {"memory": {"hops": len(keys), "right": sum(mem[k] == "GOLD" for k in keys),
                                "wrong": sum(mem[k] not in ("GOLD", ABSTAIN) for k in keys), "abstain": sum(mem[k] is ABSTAIN for k in keys),
                                "questions_both_hops_known": len(both)}}
    print(f"\n{name}: closed-book per hop: right {r['memory']['right']}, wrong {r['memory']['wrong']}, says it doesn't know {r['memory']['abstain']}; questions with both hops known {len(both)}")
    for model in ("I", "M"):
        for k in KS:
            L = {key: cl.labels(ds, key, k) for key in keys}
            base = {key: anchored_certified(L[key], mem[key], 0, "GOLD", F, model) for key in keys}
            corr = [key for key in keys if base[key] and mem[key] not in ("GOLD", ABSTAIN)]
            for w in WS:
                g = {key: anchored_certified(L[key], mem[key], w, "GOLD", F, model) for key in keys}
                e2e = lambda qs: sum(all(g[x] for x in ds["chain"][q]) for q in qs) / max(1, len(qs))
                cert = right = 0
                for key in keys:
                    t = weighted_winner(L[key], mem[key], w)
                    if t is not None and anchored_certified(L[key], mem[key], w, t, F, model):
                        cert += 1; right += t == "GOLD"
                r[f"{model}|k{k}|w{w}"] = {"e2e": e2e(ds["qids"]), "e2e_both_known": e2e(both), "e2e_other": e2e(other),
                                           "hop_coverage": cert / len(keys), "hop_precision": right / max(1, cert), "hops_certified": cert,
                                           "corrections": len(corr), "corrections_lost": sum(not g[x] for x in corr)}
            if k == 10:
                print(f"  {'injection' if model == 'I' else 'edits'}, k = 10:   w: end-to-end certified+correct | both hops known / other | hop coverage, precision | corrections lost")
                for w in WS:
                    x = r[f"{model}|k{k}|w{w}"]
                    print(f"    w={w}: {x['e2e']:.1%} | {x['e2e_both_known']:.1%} / {x['e2e_other']:.1%} | {x['hop_coverage']:.1%}, {x['hop_precision']:.1%} | {x['corrections_lost']} of {x['corrections']}")
json.dump(res, open("results/h2/t3_memory_anchor.json", "w"), indent=1)
print()
g = lambda n, w, f: res[n][f"I|k10|w{w}"][f]
N = list(res)
p1 = all(g(n, 1, "e2e") - g(n, 0, "e2e") >= 0.05 for n in N)
p2 = all(g(n, 0, "hop_precision") - g(n, 2, "hop_precision") >= 0.03 for n in N)
p3 = all((g(n, 2, "e2e_both_known") - g(n, 0, "e2e_both_known")) >= 3 * max(1e-9, g(n, 2, "e2e_other") - g(n, 0, "e2e_other")) for n in N)
print(f"T3-P1 w = 1 raises end-to-end (injection, k = 10) by at least 5 points, both datasets: {'HOLDS' if p1 else 'FALSIFIED'} " + str({n: round(100 * (g(n, 1, 'e2e') - g(n, 0, 'e2e')), 1) for n in N}))
print(f"T3-P2 hop precision at w = 2 at least 3 points below w = 0, both datasets: {'HOLDS' if p2 else 'FALSIFIED'} " + str({n: round(100 * (g(n, 0, 'hop_precision') - g(n, 2, 'hop_precision')), 1) for n in N}))
print(f"T3-P3 gain on both-known questions at least 3x the gain on the others, both datasets: {'HOLDS' if p3 else 'FALSIFIED'} " + str({n: (round(100 * (g(n, 2, 'e2e_both_known') - g(n, 0, 'e2e_both_known')), 1), round(100 * (g(n, 2, 'e2e_other') - g(n, 0, 'e2e_other')), 1)) for n in N}))
