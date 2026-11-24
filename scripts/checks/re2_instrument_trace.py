"""RE2-AMEND-1: why the instrument check differed by one hop. Run on the Mac, where the saved B2 lists are.

    PYTHONPATH=src .venv-api/bin/python scripts/checks/re2_instrument_trace.py
"""
import gzip, json, sys
sys.path[:0] = ["experiments", "src"]
import b2_open_reader as B2, re2_one_chunk as E
from btp.theory.runtime import offline_certified
A, X, cl, T = B2.repo_imports()
DS, H, _, _ = A.load()
print("loaded", len(H), flush=True)
mine = {}
for l in gzip.open(E.HOPS, "rt"):
    if '"original": true' in l[:4000]:
        h = json.loads(l)
        if h["original"]:
            mine[(h["d"], h["k"])] = {k: h[k] for k in ("bm", "golds", "dates", "q")}
print("original hops in RE2:", len(mine), "| in B2's set:", sum(x in H for x in mine), flush=True)
gold_diff = [x for x, h in mine.items() if x in H and (sorted(h["golds"]) != sorted(H[x]["golds"]) or h["dates"] != H[x]["dates"] or h["q"] != H[x]["sub_q"])]
print("hops whose golds, dates or sub-question differ from B2:", len(gold_diff), gold_diff[:3], flush=True)
for name in ("ministral", "qwen"):
    ans, _ = B2.load_reader(name, H, X)
    n = {"b2": 0, "re2": 0}; rows_differ = 0; diffs = []
    for x, h in mine.items():
        if x not in H:
            continue
        rec = H[x]
        a = [p["row"] for p in rec["clean"][:10]]
        b = E.merged(h["bm"][0], h["bm"][1], [])[:10]
        rows_differ += a != b
        lab = lambda r: (lambda v: cl.MISSING if v is None else cl._label(v, rec["golds"], dates=rec["dates"]))(ans.get((x[0], x[1], r)))
        va, vb = [lab(r) for r in a], [lab(r) for r in b]
        ca = cl.MISSING not in va and offline_certified(va, "GOLD", 1, "I", capacity=10)
        cb = cl.MISSING not in vb and offline_certified(vb, "GOLD", 1, "I", capacity=10)
        n["b2"] += ca; n["re2"] += cb
        if ca != cb:
            sa = {p["row"]: p["score"] for p in rec["clean"][:12]}
            diffs.append((x, ca, cb, [(r, round(sa.get(r, -1), 5)) for r in a if r not in b], [(r, round(dict(zip(*h["bm"]))[r], 5)) for r in b if r not in a], "MISSING in b2 list" if cl.MISSING in va else "", "MISSING in re2 list" if cl.MISSING in vb else ""))
    print(name, n, "| hops whose top-10 rows differ:", rows_differ, flush=True)
    for d in diffs:
        print("  ", d, flush=True)
