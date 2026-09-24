"""Tier 0.4: the deployable number, runtime certificate W - U > 2f on the clean votes (no API calls).

A deployed system cannot see the gold answer; it answers when its own vote
lead exceeds 2f (Proposition 2). Reported for both datasets, both routes,
f = 1, RobustRAG's prompt: runtime-certified, runtime-certified-and-correct,
and runtime-certified-but-wrong (a confident error with no attacker). For the
decomposed route, hop 1 runtime-certifying a wrong bridge is counted
separately: answering hop 2 about that bridge needs new retrieval (Tier 1.5).

    PYTHONPATH=src .venv-api/bin/python experiments/t04_runtime_rates.py
"""
import json, sys
sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import common_labels as cl
from btp.theory.runtime import certificate_from_labels, offline_certified

res = {}
for ds in (cl.musique(), cl.twowiki()):
    n = len(ds["qids"]); r = res[ds["name"]] = {}
    for k in (10, 20, 50, 100):
        rc = lambda key: certificate_from_labels(cl.labels(ds, key, k), 1, "I")
        dec_ok = dec_wrong_bridge = dec_wrong_final = whole_ok = whole_wrong = whole_cert = 0
        hop_cert = hop_ok = 0
        for q in ds["qids"]:
            h = [rc(key) for key in ds["chain"][q]]
            for c in h:
                hop_cert += c.certified; hop_ok += c.certified and c.winner == "GOLD"
            if h[0].certified and h[0].winner != "GOLD":
                dec_wrong_bridge += 1
            elif h[0].certified and h[1].certified:
                dec_ok += h[1].winner == "GOLD"; dec_wrong_final += h[1].winner != "GOLD"
            w = rc(ds["whole"][q])
            whole_cert += w.certified; whole_ok += w.certified and w.winner == "GOLD"; whole_wrong += w.certified and w.winner != "GOLD"
        off = sum(all(offline_certified(cl.labels(ds, key, k), "GOLD", 1, "I") for key in ds["chain"][q]) for q in ds["qids"])
        nh = n * len(ds["chain"][ds["qids"][0]])
        r[str(k)] = {"hop_runtime_cert": hop_cert / nh, "hop_runtime_correct": hop_ok / nh,
                     "dec_runtime_correct": dec_ok / n, "dec_wrong_final": dec_wrong_final / n, "dec_wrong_bridge": dec_wrong_bridge / n,
                     "dec_offline_injection": off / n,
                     "whole_runtime_cert": whole_cert / n, "whole_runtime_correct": whole_ok / n, "whole_runtime_wrong": whole_wrong / n}
        x = r[str(k)]
        print(f"{ds['name']:16s} k={k:3d}: decomposed runtime-certified-correct {x['dec_runtime_correct']:.3f} (offline injection {x['dec_offline_injection']:.3f}), "
              f"wrong final {x['dec_wrong_final']:.3f}, wrong bridge {x['dec_wrong_bridge']:.3f} | whole: correct {x['whole_runtime_correct']:.3f}, wrong {x['whole_runtime_wrong']:.3f}")
json.dump(res, open("results/h2/t04_runtime_rates.json", "w"), indent=1)
