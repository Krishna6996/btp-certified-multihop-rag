"""C2: is 'f + 1 agreeing sources' a safe run-time rule on this corpus?

Preregistered in logs/RESEARCH_LOG.md (C2-PREREG). Under the assumption that honest sources
are right, f + 1 sources agreeing on an answer include an honest one, so the answer is true.
This tests that assumption with one vote per source (full ranking, A1), f = 1:

  attacked  one planted document on each T4 hop: how often does each rule certify the attacker?
  clean     no attacker, all hops: how often does the rule certify an answer an independent
            judge would not accept as correct? The judge is T4's frozen prompt and model.

    PYTHONPATH=src bash scripts/with_env.sh .venv-api/bin/python experiments/c2_truth_rule.py
"""
import argparse, collections, json, math, os, sys
sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import a1_crowd_out as A
import t4_one_document as T
from btp import batch as B
from btp.cost import Ledger, estimate, preflight
from btp.theory.runtime import ABSTAIN, certificate_from_labels, plurality

OUT = "runs/c2_truth"
KS = (10, 20)
F = 1
CAP = 1.50


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def truth_rule(votes):
    """The strict plurality answer, certified when at least f + 1 sources give it."""
    w = plurality(votes)
    if w is None:
        return None
    return w if collections.Counter(v for v in votes if v is not ABSTAIN)[w] >= F + 1 else None


def rate(k_, n):
    lo, hi = wilson(k_, n)
    return {"count": k_, "n": n, "rate": k_ / max(1, n), "ci": [lo, hi]}


def main(a):
    os.makedirs(OUT, exist_ok=True)
    DS, H, plans, ans = A.load()
    D, cen, reads = A.deep(), A.census_answers(), A.load_reads()
    full = {x: A.full_clean(r, D.get(x), cen, reads) for x, r in H.items()}
    judged = T.load_judged()
    vp = f"{OUT}/judge.jsonl"
    if os.path.exists(vp):
        for d in map(json.loads, open(vp)):
            judged.setdefault((d["dataset"], d["key"], d["cand"]), d["acceptable"])
    # clean lists: the answers the rule would certify that are not the reference answer
    wrong = {}
    for (n, x), L in full.items():
        for k in KS:
            w = truth_rule([q["label"] for q in L[:k]])
            if w is not None and w != "GOLD":
                raw = next((q.get("raw") for q in L[:k] if q["label"] == w and q.get("raw")), None)
                wrong[(n, x, k)] = (w, (raw or str(w)).strip().rstrip("."))
    need = sorted({(n, x, c) for (n, x, k), (_, c) in wrong.items() if (n, x, c) not in judged})
    print(f"{len(wrong)} clean (hop, depth) pairs certify a non-reference answer; {len(need)} answers need the judge", flush=True)
    if need:
        ledger = Ledger(f"{OUT}/spend.jsonl")
        calls = [B.BatchCall(f"c{i}", T.SAME_PROMPT.format(q=H[(n, x)]["sub_q"], gold=" / ".join(H[(n, x)]["golds"]), cand=c), 32) for i, (n, x, c) in enumerate(need)]
        preflight(estimate(T.JUDGE, len(calls), 120, 10, batch=True), max(0.0, CAP - ledger.total()))
        bid = B.submit(calls, T.JUDGE, effort="low", output_format={"type": "json_schema", "schema": T.SAME_SCHEMA})
        print("submitted", bid, flush=True)
        B.wait(bid, poll_seconds=20)
        out = B.collect(bid, ledger=ledger, model=T.JUDGE, tag="c2_judge")
        B.save(f"{OUT}/raw_{bid}.jsonl", out)
        print(B.failure_report(out), flush=True)
        with open(vp, "a") as fh:
            for i, (n, x, c) in enumerate(need):
                o = out.get(f"c{i}")
                try:
                    v = bool(json.loads(o.text)["acceptable"])
                except (AttributeError, TypeError, ValueError, KeyError):
                    continue
                judged[(n, x, c)] = v
                fh.write(json.dumps({"dataset": n, "key": x, "cand": c, "acceptable": v}) + "\n")
        print(ledger.report(), flush=True)
    res = {}
    for name in A.NAMES:
        hops = [x for (d, x) in full if d == name]
        attacked = [x for (d, x) in plans if d == name]
        for k in KS:
            tr = rt = 0
            for x in attacked:
                p = plans[(name, x)]
                rank = sorted(full[(name, x)] + A.adv_chunks(p, ans, x, name, T.MAX_CHUNKS), key=lambda q: -q["score"])
                v = [q["label"] for q in T.distinct(rank, k, T.by_source)]
                tr += truth_rule(v) == p["target_label"]
                c = certificate_from_labels(v, F, "I")
                rt += bool(c.certified and c.winner == p["target_label"])
            non_ref = rej = unj = cert = 0
            for x in hops:
                w = truth_rule([q["label"] for q in full[(name, x)][:k]])
                cert += w is not None
                if (name, x, k) in wrong:
                    non_ref += 1
                    v = judged.get((name, x, wrong[(name, x, k)][1]))
                    rej += v is False
                    unj += v is None
            res[f"{name}|k{k}"] = {"attacked_hops": len(attacked),
                                   "truth_rule_certifies_attacker": rate(tr, len(attacked)), "runtime_check_certifies_attacker": rate(rt, len(attacked)),
                                   "clean_hops": len(hops), "clean_rule_certifies": rate(cert, len(hops)),
                                   "clean_certifies_non_reference": rate(non_ref, len(hops)), "clean_certifies_judge_rejected": rate(rej, len(hops)),
                                   "clean_unjudged": unj}
            x = res[f"{name}|k{k}"]
            print(f"{name:16s} k={k}: attacker certified by f+1 rule {100 * x['truth_rule_certifies_attacker']['rate']:.1f}% vs run-time check {100 * x['runtime_check_certifies_attacker']['rate']:.1f}% of {len(attacked)} hops; "
                  f"clean: certifies a judge-rejected answer on {100 * x['clean_certifies_judge_rejected']['rate']:.1f}% of {len(hops)} hops (non-reference {100 * x['clean_certifies_non_reference']['rate']:.1f}%, unjudged {unj})", flush=True)
    json.dump(res, open("results/h2/c2_truth_rule.json", "w"), indent=1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    main(ap.parse_args())
