"""Saved per-passage labels for every experiment family, in one shape.

Each loader returns
    {"name", "qids", "chain": {qid: [hop keys in order]}, "whole": {qid: key},
     "lists": {key: [(row, title, label), ...]},          # rank order, RobustRAG's prompt (arm B)
     "lists_A": {key: [...]}}                             # our stricter prompt (arm A), MuSiQue two-hop only
A label is "GOLD", ABSTAIN (None) or a normalized rival answer; MISSING marks a
rank with no saved answer. Consumers slice to k first, then drop MISSING, as the
main analyses do. Matching is exactly the one used for each dataset's results.
Run from the repository root.
"""
import json, os, random, sys
sys.path.insert(0, "src"); sys.path.insert(0, "experiments")
import h2_measure_r as h2ref
from btp.metrics.qa import is_abstention, normalize_answer
from btp.metrics.dates import canon_date
from btp.theory.runtime import ABSTAIN

MISSING = "\x00M"


def _label(a, gold, dates=False):
    if a is None:
        return MISSING
    if is_abstention(a) or not a.strip():
        return ABSTAIN
    g = [normalize_answer(x) for x in gold]
    if h2ref.matches(a, g):
        return "GOLD"
    if dates:
        ca = canon_date(a)
        if ca and ca in {canon_date(x) for x in gold}:
            return "GOLD"
        if ca:
            return "DATE:" + ca
    return normalize_answer(a)


def musique():
    ns = {}
    exec(open("slides/extract_numbers_v2.py").read().split("out = {")[0], ns)
    rows, LAB, items = ns["rows"], ns["LAB"], ns["items"]
    lists, lists_A, chain, whole = {}, {}, {}, {}
    for r in rows:
        ids = [(int(p["row"]), p["title"]) for p in r["passages"]]
        lists[r["key"]] = [(i, t, l) for (i, t), l in zip(ids, LAB[("B", r["key"])])]
        lists_A[r["key"]] = [(i, t, l) for (i, t), l in zip(ids, LAB[("A", r["key"])])]
    ans = {}
    for l in open("runs/n5_undecomposed/answers.jsonl"):
        d = json.loads(l); ans[(d["key"], d["rank"])] = d["answer"]
    for l in open("runs/n5_undecomposed/rows_top100.jsonl"):
        r = json.loads(l)
        lists[r["key"]] = [(int(p["row"]), p["title"], _label(ans.get((r["key"], p["rank"])), r["gold"])) for p in r["passages"]]
        whole[r["qid"]] = r["key"]
    for q in items:
        chain[q] = [f"{q}|0", f"{q}|1"]
    return {"name": "MuSiQue", "qids": list(items), "chain": chain, "whole": whole, "lists": lists, "lists_A": lists_A}


def twowiki(seed=20260924, n=300):
    data = json.load(open("data/2wiki/dev.json"))
    pool = [x for x in data if x["type"] in ("compositional", "inference")
            and len(x["evidences"]) == 2 and x["evidences"][1][0] == x["evidences"][0][2]]
    sample = random.Random(seed).sample(pool, n)
    ret = {json.loads(l)["q"]: json.loads(l)["passages"] for l in open("runs/w1_twowiki/retrieval_top100.jsonl")}
    ans = {}
    for l in open("runs/w1_twowiki/answers.jsonl"):
        d = json.loads(l); ans[(d["q"], d["rank"])] = d["answer"]
    lists, chain, whole, qids = {}, {}, {}, []
    for x in sample:
        (s1, r1, o1), (_, r2, o2) = x["evidences"]
        q = x["_id"]; qids.append(q)
        hops = [(f"{s1} >> {r1}", [o1]), (f"{o1} >> {r2}", [x["answer"], o2])]
        chain[q] = []
        for h, (sq, gold) in enumerate(hops):
            key = f"{q}|{h}"; chain[q].append(key)
            lists[key] = [(int(p["row"]), p["title"], _label(ans.get((sq, p["rank"])), gold, dates=True)) for p in ret[sq]]
        key = f"{q}|U"; whole[q] = key
        lists[key] = [(int(p["row"]), p["title"], _label(ans.get((x["question"], p["rank"])), hops[1][1], dates=True)) for p in ret[x["question"]]]
    return {"name": "2WikiMultihopQA", "qids": qids, "chain": chain, "whole": whole, "lists": lists}


def chains(prefix="4hop1", n_hops=4, limit=None):
    """MuSiQue 3-hop or 4-hop chains from the N8 runs (answers saved to rank 49)."""
    from btp.data import musique as mq
    from btp.decompose.canonical import is_comparison_question
    items = []
    for it in mq.load("data/musique_ans_v1.0_dev.jsonl", n_hops=n_hops, limit=None):
        if not it.qid.startswith(prefix) or is_comparison_question(it.question):
            continue
        if not all(it.supporting_paragraph(i) for i in range(n_hops)):
            continue
        items.append(it)
        if limit and len(items) >= limit:
            break
    ret = {json.loads(l)["q"]: json.loads(l)["passages"] for l in open("runs/n8_depth/retrieval_top100.jsonl")}
    ans = {}
    for l in open("runs/n8_depth/answers.jsonl"):
        d = json.loads(l); ans[(d["q"], d["rank"])] = d["answer"]
    lists, chain, whole, qids = {}, {}, {}, []
    for it in items:
        q = it.qid; qids.append(q); chain[q] = []
        for i, h in enumerate(it.hops):
            sq = mq.resolve_placeholders(h.question, [x.answer for x in it.hops[:i]])
            gold = [h.answer] + (list(it.aliases) if i == n_hops - 1 else [])
            key = f"{q}|{i}"; chain[q].append(key)
            lists[key] = [(int(p["row"]), p["title"], _label(ans.get((sq, p["rank"])), gold)) for p in ret[sq]]
        key = f"{q}|U"; whole[q] = key
        lists[key] = [(int(p["row"]), p["title"], _label(ans.get((it.question, p["rank"])), [it.answer] + list(it.aliases)))
                      for p in ret[it.question]]
    return {"name": f"MuSiQue {prefix}", "qids": qids, "chain": chain, "whole": whole, "lists": lists}


def labels(ds, key, k, arm="B"):
    """Labels of the top k, missing answers dropped (the main analyses' convention)."""
    src = ds["lists_A"] if arm == "A" else ds["lists"]
    return [l for _, _, l in src[key][:k] if l != MISSING]
