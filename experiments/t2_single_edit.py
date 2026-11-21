"""How many correct answers can one edited article flip? (no API calls; descriptive, not preregistered)

Among questions whose decomposed pipeline answers correctly (plurality is gold at
both hops), the share that is NOT certified against one edited article. The
article-level check is exact (article_level_certified_fast equals enumeration), so
"not certified" means some single-article edit changes or blocks the answer.
Two designs: passage votes (an article votes once per retrieved passage) and one
vote per article (T1). Also: one planted document, one vote per article.

    PYTHONPATH=src .venv-api/bin/python experiments/t2_single_edit.py
"""
import json, sys
sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import common_labels as cl
from btp.theory.runtime import plurality, offline_certified, article_level_certified_fast

def dedup(ds, key):
    seen, out = set(), []
    for _, t, l in ds["lists"][key]:
        if l != cl.MISSING and t not in seen:
            seen.add(t); out.append(l)
    return out

res = {}
for ds in (cl.musique(), cl.twowiki()):
    r = res[ds["name"]] = {}
    for k in (10, 20, 50):
        correct = [q for q in ds["qids"] if all(plurality(cl.labels(ds, key, k)) == "GOLD" for key in ds["chain"][q])]
        # the one-vote design is scored on the questions that design itself answers correctly
        correct_d = [q for q in ds["qids"] if all(plurality(dedup(ds, key)[:k]) == "GOLD" for key in ds["chain"][q])]
        def art(key):
            pairs = [(l, t) for _, t, l in ds["lists"][key][:k] if l != cl.MISSING]
            return article_level_certified_fast([l for l, _ in pairs], [t for _, t in pairs], "GOLD", 1)
        cert_pass = sum(all(art(key) for key in ds["chain"][q]) for q in correct)
        cert_dedup = sum(all(offline_certified(dedup(ds, key)[:k], "GOLD", 1, "M") for key in ds["chain"][q]) for q in correct_d)
        cert_inj = sum(all(offline_certified(dedup(ds, key)[:k], "GOLD", 1, "I", capacity=k) for key in ds["chain"][q]) for q in correct_d)
        n, nd = len(correct), len(correct_d)
        r[f"k{k}"] = {"correct_passage_votes": n, "correct_one_vote_per_article": nd,
                      "flip_one_edit_passage_votes": 1 - cert_pass / n,
                      "flip_one_edit_one_vote_per_article": 1 - cert_dedup / nd, "flip_one_planted_doc_one_vote_per_article": 1 - cert_inj / nd}
        print(f"{ds['name']:16s} k={k:2d}: passage votes {n} correct, flippable by one edited article {1 - cert_pass / n:.1%} | "
              f"one vote per article {nd} correct, by one edited article {1 - cert_dedup / nd:.1%}, by one planted document {1 - cert_inj / nd:.1%}")
json.dump(res, open("results/h2/t2_single_edit.json", "w"), indent=1)
