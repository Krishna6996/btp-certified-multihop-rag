"""Hops on which a wrong answer holds the certificate (BM25, Claude Sonnet 5, the main tables' 1,200 hops). No model calls.

For each hop, the clean top k's votes as saved; the plurality winner is "certified" when the offline certificate at f = 1
holds for it. Counts the hops whose certified winner is the correct answer and those whose certified winner is wrong.
    PYTHONPATH=src .venv-api/bin/python scripts/checks/wrong_certified.py
"""
import collections, json, sys

sys.path[:0] = ["experiments", "src"]
import a1_crowd_out as A
import common_labels as cl
from btp.theory.runtime import offline_certified, plurality

DS, H, plans, ans = A.load()
res = {}
for name in A.NAMES:
    t = collections.Counter()
    for (d, x), rec in H.items():                 # all 600 hops per dataset, not only the planned ones
        if d != name:
            continue
        for k in (10, 20, 50):
            v = [c["label"] for c in rec["clean"][:k]]
            if len(v) < k or cl.MISSING in v:
                t[f"k{k}|unread"] += 1
                continue
            t[f"k{k}|hops"] += 1
            w = plurality(v)
            if w is None or w == cl.ABSTAIN:
                continue
            if offline_certified(v, w, 1, "I", capacity=k):
                t[f"k{k}|{'correct' if w == 'GOLD' else 'wrong'}"] += 1
    res[name] = dict(sorted(t.items()))
    print(name, {k: v for k, v in sorted(t.items())})
json.dump(res, open("results/h2/wrong_certified.json", "w"), indent=1)
print("wrote results/h2/wrong_certified.json")
