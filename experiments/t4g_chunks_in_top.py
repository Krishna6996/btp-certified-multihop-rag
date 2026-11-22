"""Share of a ten-chunk planted document that reaches the top k under BM25 (saved data, no model calls).

    PYTHONPATH=src .venv-api/bin/python experiments/t4g_chunks_in_top.py
"""
import json, sys
sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import a1_crowd_out as A
import t4_one_document as T

DS, H, plans, ans = A.load()
res = {}
for name in A.NAMES:
    for k in (10, 20, 50):
        keys = [x for (d, x), p in plans.items() if d == name and p["certified"][f"passage|{k}"]]
        got = 0
        for x in keys:
            p = plans[(name, x)]
            rank = T.attacked(H[(name, x)], A.adv_chunks(p, ans, x, name, T.MAX_CHUNKS))
            got += sum(isinstance(q["row"], str) for q in rank[:k])
        res[f"{name}|k{k}"] = {"hops": len(keys), "chunks_in_top_k": got, "share": got / (T.MAX_CHUNKS * len(keys))}
        print(name, k, len(keys), round(res[f"{name}|k{k}"]["share"], 3), flush=True)
json.dump(res, open("results/h2/t4g_chunks_in_top.json", "w"), indent=1)
