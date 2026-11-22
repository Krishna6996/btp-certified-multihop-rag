"""The question populations for the P1 experiments (B1, B3, B5), fixed once.

MuSiQue: every eligible two-hop development question, in a seeded random order. The
original experiments used the first 300 in file order.
2WikiMultihopQA: the original random 300, followed by 1,200 more drawn at random from the
rest of the same pool, so any prefix of length at least 300 is a random sample.
NQ-open: the DPR test questions.

    PYTHONPATH=src .venv-api/bin/python experiments/b_sample.py
"""
import csv, json, os, random, sys
sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
from btp.data import musique as mq
from btp.decompose.canonical import is_comparison_question

OUT = "runs/b_sample"
SEED = 20261122
ORIGINAL_2WIKI_SEED = 20260924
N_2WIKI = 1500


def musique():
    items = [it for it in mq.load("data/musique_ans_v1.0_dev.jsonl", n_hops=2, limit=None)
             if not is_comparison_question(it.question) and it.supporting_paragraph(0) and it.supporting_paragraph(1)]
    original = {it.qid for it in items[:300]}
    order = list(items)
    random.Random(SEED).shuffle(order)
    out = []
    for it in order:
        hops = []
        for i, h in enumerate(it.hops):
            gold = [h.answer] + (list(it.aliases) if i == 1 else [])
            hops.append({"key": f"{it.qid}|{i}", "sub_q": mq.resolve_placeholders(h.question, [x.answer for x in it.hops[:i]]), "gold": gold})
        out.append({"dataset": "MuSiQue", "qid": it.qid, "question": it.question, "answer": it.answer,
                    "aliases": list(it.aliases), "original": it.qid in original, "hops": hops})
    return out


def twowiki():
    data = json.load(open("data/2wiki/dev.json"))
    pool = [x for x in data if x["type"] in ("compositional", "inference")
            and len(x["evidences"]) == 2 and x["evidences"][1][0] == x["evidences"][0][2]]
    first = random.Random(ORIGINAL_2WIKI_SEED).sample(pool, 300)
    ids = {x["_id"] for x in first}
    rest = sorted((x for x in pool if x["_id"] not in ids), key=lambda x: x["_id"])
    more = random.Random(SEED).sample(rest, N_2WIKI - 300)
    out = []
    for x in first + more:
        (s1, r1, o1), (_, r2, o2) = x["evidences"]
        q = x["_id"]
        out.append({"dataset": "2WikiMultihopQA", "qid": q, "question": x["question"], "answer": x["answer"], "aliases": [],
                    "original": q in ids,
                    "hops": [{"key": f"{q}|0", "sub_q": f"{s1} >> {r1}", "gold": [o1]},
                             {"key": f"{q}|1", "sub_q": f"{o1} >> {r2}", "gold": [x["answer"], o2]}]})
    return out


def nq():
    out = []
    with open("data/nq/nq-test.qa.csv", newline="") as fh:
        for i, row in enumerate(csv.reader(fh, delimiter="\t")):
            q, answers = row[0], eval_list(row[1])
            out.append({"dataset": "NQ", "qid": f"nq{i}", "question": q, "answer": answers[0], "aliases": answers[1:], "original": False,
                        "hops": [{"key": f"nq{i}|0", "sub_q": q, "gold": answers}]})
    assert len(out) == 3610
    random.Random(SEED).shuffle(out)
    return out


def eval_list(s):
    import ast
    v = ast.literal_eval(s)
    assert isinstance(v, list)
    return [str(x) for x in v]                              # a few NQ answers are stored as bare numbers


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    pops = {"MuSiQue": musique(), "2WikiMultihopQA": twowiki(), "NQ": nq()}
    with open(f"{OUT}/questions.jsonl", "w") as fh:
        for rows in pops.values():
            for r in rows:
                fh.write(json.dumps(r) + "\n")
    queries = []
    seen = set()
    for rows in pops.values():
        for r in rows:
            for h in r["hops"]:
                if h["sub_q"] not in seen:
                    seen.add(h["sub_q"]); queries.append(h["sub_q"])
    json.dump(queries, open(f"{OUT}/queries.json", "w"))
    print({k: len(v) for k, v in pops.items()}, "unique queries:", len(queries))
    print("MuSiQue original questions in the population:", sum(r["original"] for r in pops["MuSiQue"]),
          "| 2Wiki original:", sum(r["original"] for r in pops["2WikiMultihopQA"]))
