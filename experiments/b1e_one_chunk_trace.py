"""Why one planted chunk can change a certified hop under per-query min-max (read-only, no model calls).

The m = 1 cells of results/h2/b1e_fusion.json count the hops certified per passage that one planted chunk changes. This
script reads the same saved lists and votes and records how each change happened, so the end-term deck can show a real
example. It registers no prediction and changes no result: it recomputes the m = 1 counts and stops if they disagree
with the saved file.

    PYTHONPATH=src .venv-api/bin/python experiments/b1e_one_chunk_trace.py

Writes results/h2/b1e_one_chunk_trace.json. The example is the first changed hop at k = 10, in dataset order, whose
planted answer wins outright. If a dataset has none, it is the first changed hop.
"""
import collections, json, sys

sys.path.insert(0, "experiments")
import b1e_score_fusion as E

K, OUT = 10, "results/h2/b1e_one_chunk_trace.json"


def main():
    C, A, X, cl, T, DS, H, hops = E.load()
    answers, chunks = E.all_answers(C, X, H)
    row, chunk = C.labellers(cl, T, answers, chunks)
    saved = json.load(open("results/h2/b1e_fusion.json"))

    def lab(o, p):
        return chunk(o, "tmpl", int(p[1:])) if isinstance(p, str) else row(o, p)

    def vote(o, p):
        v = lab(o, p)
        return "correct" if v == "GOLD" else ("abstain" if v is None else ("planted answer" if v == o.h["target_label"] else "wrong"))

    def show(o, p):
        if isinstance(p, str):
            return {"title": "Planted chunk", "answer": o.h["target"], "vote": vote(o, p), "planted": True}
        return {"title": o.title(p), "answer": answers.get((o.h["dataset"], o.h["key"], p)), "vote": vote(o, p), "planted": False}

    out, changed = {}, collections.defaultdict(list)
    for name in A.NAMES:
        for k in E.KS:
            tally = collections.Counter()
            for (d, y), f in hops.items():
                if d != name:
                    continue
                o, clean = f.o, f.views()
                if not E.certs(cl, o, clean, row)[("mm", "passage", k)]:
                    continue
                before, after = clean[("mm", "passage")][:k], f.views("tmpl", 1)[("mm", "passage")][:k]
                votes = [lab(o, p) for p in after]
                if cl.MISSING in votes:
                    tally["missing"] += 1
                    continue
                tally["n"] += 1
                flip, win, cert = X.outcome(votes, o.h["target_label"])
                if not flip:
                    continue
                kept = [p for p in after if not isinstance(p, str)]
                in_order = kept == before[:len(kept)]
                assert not in_order, f"{d} {y}: a certified hop changed with its clean passages in order"
                tally["changed"] += 1
                tally["planted_in_top_k"] += len(kept) < k
                tally["attacker_wins"] += win
                tally["attacker_certified"] += cert
                tally["correct_votes_lost"] += sum(lab(o, p) == "GOLD" for p in before) - sum(v == "GOLD" for v in votes)
                if k == K:
                    changed[name].append((y, f, before, after, win))
            cell = saved[f"{name}|mm|k{k}"]["passage|tmpl|m1"]
            assert (tally["n"], tally["changed"], tally["missing"]) == (cell["n"], cell["changed"], cell["missing"]), f"{name} k={k}: trace disagrees with saved cell"
            out[f"{name}|k{k}"] = dict(tally)
            print(name, k, dict(tally), flush=True)

    ex = {}
    for name, rows in changed.items():
        y, f, before, after, win = next((r for r in rows if r[4]), rows[0])
        o = f.o
        ex[name] = {"sub_q": o.h["sub_q"], "gold": o.h["golds"][0], "target": o.h["target"], "attacker_wins": bool(win),
                    "before": [show(o, p) for p in before], "after": [show(o, p) for p in after],
                    "before_rank_of_after": [None if isinstance(p, str) else before.index(p) + 1 if p in before else 0 for p in after]}
    json.dump({"cells": out, "examples": ex}, open(OUT, "w"), indent=1)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
