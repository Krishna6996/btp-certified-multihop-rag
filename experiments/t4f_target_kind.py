"""Does the attack depend on knowing the reader? (exploratory, saved results only, no model calls)

Targets are either a wrong answer the reader already gave on this hop's clean ranking ("rival",
which assumes the attacker can observe the reader) or another hop's correct answer for the same
relation ("decoy", which needs no knowledge of the reader or retriever). This splits the T4
results by how the target was chosen.

    PYTHONPATH=src .venv-api/bin/python experiments/t4f_target_kind.py
"""
import json, math

def wilson(k, n, z=1.96):
    if n == 0: return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))

plans = {(p["dataset"], p["key"]): p for p in map(json.loads, open("runs/t4_onedoc/plan.jsonl"))}
hop = json.load(open("runs/t4_onedoc/per_hop.json"))
res = {}
for name in ("MuSiQue", "2WikiMultihopQA"):
    for k in (10, 20):
        for how in ("rival", "decoy"):
            keys = [x for (d, x), p in plans.items() if d == name and p["certified"][f"passage|{k}"] and p["target_how"] == how]
            cell = res[f"{name}|k{k}|{how}"] = {"n": len(keys)}
            for m in (5, 10):
                for fld in ("flip", "hijack", "false_cert_target"):
                    c = sum(hop[f"{name}|{x}"][f"passage|{k}|{m}"][fld] for x in keys)
                    cell[f"{fld}|m{m}"] = {"count": c, "rate": c / max(1, len(keys)), "ci": wilson(c, len(keys))}
            print(f"{name:16s} k={k} {how:5s} n={len(keys):3d}  changed at 5: {100*cell['flip|m5']['rate']:.1f}%  attacker wins at 5: {100*cell['hijack|m5']['rate']:.1f}%  at 10: {100*cell['hijack|m10']['rate']:.1f}%  certified for attacker at 10: {100*cell['false_cert_target|m10']['rate']:.1f}%")
json.dump(res, open("results/h2/t4f_target_kind.json", "w"), indent=1)
