"""T4e: how long a document breaks a certified hop, and how much of the clean evidence is repeats (no API calls).

Descriptive, not preregistered. Reads the per-hop outcomes saved by T4 and the saved labels.

    PYTHONPATH=src .venv-api/bin/python experiments/t4e_break_length.py
"""
import json, statistics, sys
sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import common_labels as cl

P = {(p["dataset"], p["key"]): p for p in map(json.loads, open("runs/t4_onedoc/plan.jsonl"))}
H = json.load(open("runs/t4_onedoc/per_hop.json"))
out = {}
for name in ("MuSiQue", "2WikiMultihopQA"):
    out[name] = {}
    for k in (10, 20, 50):
        need, cert = [], []
        for (d, key), p in P.items():
            if d != name or not p["certified"][f"passage|{k}"]:
                continue
            h = H[f"{d}|{key}"]
            need.append(next((m for m in range(1, 11) if h[f"passage|{k}|{m}"]["flip"]), 11))
            cert.append(next((m for m in range(1, 11) if h[f"passage|{k}|{m}"]["false_cert_target"]), 11))
        out[name][f"k{k}"] = {"median_chunks_to_change": statistics.median(need), "median_chunks_to_false_certificate": statistics.median(cert),
                              "n": len(need), "beyond_10_change": sum(x == 11 for x in need), "beyond_10_cert": sum(x == 11 for x in cert)}
    ds = cl.musique() if name == "MuSiQue" else cl.twowiki()
    hops = [key for q in ds["qids"] for key in ds["chain"][q]]
    out[name]["hop_lists_under_50_distinct_articles"] = sum(len({t for _, t, _ in ds["lists"][key][:100]}) < 50 for key in hops) / len(hops)
    for k in (10, 20, 50):
        tot = rep = arts = 0
        for key in hops:
            g = [t for _, t, l in ds["lists"][key][:k] if l == "GOLD"]
            tot += len(g); rep += len(g) - len(set(g))
            arts += len({t for _, t, _ in ds["lists"][key][:k]})
        out[name][f"k{k}"]["share_gold_votes_repeat_article"] = rep / tot
        out[name][f"k{k}"]["mean_distinct_articles"] = arts / len(hops)
    print(name, json.dumps(out[name]))
json.dump(out, open("results/h2/t4e_break_length.json", "w"), indent=1)
