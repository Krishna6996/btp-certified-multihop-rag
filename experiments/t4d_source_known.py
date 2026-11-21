"""T4d: which questions keep a certificate once each source has one vote? (no API calls)

Exploratory, not preregistered. Uses the closed-book answers saved by T2-2 to split
questions into those the reader answers correctly with no passage ("known") and the
rest, and recomputes certified coverage with one vote per source under injection,
with the corrected short-list certificate (capacity = k).

    PYTHONPATH=src .venv-api/bin/python experiments/t4d_source_known.py
"""
import json, sys
sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import common_labels as cl
from btp.theory.runtime import offline_certified

KS = (10, 20, 50)
rows = {json.loads(l)["key"]: json.loads(l) for l in open("runs/h2_judge_n300/rows.jsonl")}
whole_mu = {json.loads(l)["key"]: json.loads(l) for l in open("runs/n5_undecomposed/rows_top100.jsonl")}
data = {x["_id"]: x for x in json.load(open("data/2wiki/dev.json"))}
ans = {(d["dataset"], d["key"]): d["answer"] for d in map(json.loads, open("runs/t2_closed_book/answers.jsonl"))}


def first_sources(ds, key, k):
    seen, out = set(), []
    for _, t, l in ds["lists"][key]:
        if l == cl.MISSING or t in seen:
            continue
        seen.add(t); out.append(l)
        if len(out) == k:
            break
    return out


res = {}
for ds in (cl.musique(), cl.twowiki()):
    name = ds["name"]
    golds = {}
    for q in ds["qids"]:
        if name == "MuSiQue":
            w = whole_mu[ds["whole"][q]]
            golds[q] = list(w["gold"])
        else:
            x = data[q]
            golds[q] = [x["answer"], x["evidences"][1][2]]
    known = {q for q in ds["qids"] if cl._label(ans.get((name, ds["whole"][q])), golds[q], dates=name != "MuSiQue") == "GOLD"}
    r = res[name] = {"known_questions": len(known), "questions": len(ds["qids"])}
    for k in KS:
        cert = {q for q in ds["qids"] if all(offline_certified(first_sources(ds, key, k), "GOLD", 1, "I", capacity=k) for key in ds["chain"][q])}
        unk = set(ds["qids"]) - known
        r[f"k{k}"] = {"certified": len(cert), "certified_known": len(cert & known), "share_known_among_certified": len(cert & known) / max(1, len(cert)),
                      "rate_known": len(cert & known) / max(1, len(known)), "rate_unknown": len(cert & unk) / max(1, len(unk))}
        print(f"{name:16s} k={k:2d}: certified {len(cert):3d}, of which known {len(cert & known):3d} ({100 * r[f'k{k}']['share_known_among_certified']:.1f}%); "
              f"known {100 * r[f'k{k}']['rate_known']:.1f}% vs unknown {100 * r[f'k{k}']['rate_unknown']:.1f}%  (known questions {len(known)} of {len(ds['qids'])})")
json.dump(res, open("results/h2/t4d_source_known.json", "w"), indent=1)
