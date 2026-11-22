"""C2: is 'f + 1 agreeing sources' a safe run-time rule on this corpus?

Preregistered in logs/RESEARCH_LOG.md (C2-PREREG, C2b-PREREG). Under the assumption that
honest sources are right, f + 1 sources agreeing on an answer include an honest one, so the
answer is true. This tests that assumption with one vote per source (full ranking, A1), f = 1:

  attacked   one planted document on each T4 hop: how often does each rule certify the attacker?
  all hops   the same on every hop (C2b). Targets for the hops T4 did not plan come from T4's
             procedure and frozen judge, and the document's best-ranked chunk is read once.
  clean      no attacker: how often does the rule certify an answer the judge would not accept?

A judge reply with no readable verdict is asked again up to three times, as in T4, and an
answer still unresolved counts as acceptable, so it is never planted or counted as wrong.

    PYTHONPATH=src bash scripts/with_env.sh .venv-api/bin/python experiments/c2_truth_rule.py
"""
import collections, json, math, os, random, sys
sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import a1_crowd_out as A
import t4_one_document as T
from btp import batch as B
from btp.cost import Ledger, estimate, preflight
from btp.retrieval.fts5_score import FTS5Scorer
from btp.theory.runtime import ABSTAIN, certificate_from_labels, plurality
from h3_prompt_fidelity import fetch_their_prompt

OUT = "runs/c2_truth"
KS = (10, 20)
F = 1
CAP = 3.10                      # the $3 of C2b-PREREG plus the $0.10 already spent by C2
VERDICTS, READS = f"{OUT}/judge.jsonl", f"{OUT}/reads.jsonl"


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


class Judge:
    def __init__(self, H, ledger):
        self.H, self.ledger = H, ledger
        self.v = T.load_judged()
        self.tries = collections.Counter()
        if os.path.exists(VERDICTS):
            for d in map(json.loads, open(VERDICTS)):
                self.v.setdefault((d["dataset"], d["key"], d["cand"]), d["acceptable"])

    def ask(self, items):
        """One Batch round for items without a verdict; returns the ones still unresolved."""
        items = [i for i in dict.fromkeys(items) if i not in self.v]
        if not items:
            return []
        calls = [B.BatchCall(f"j{i}", T.SAME_PROMPT.format(q=self.H[(n, x)]["sub_q"], gold=" / ".join(self.H[(n, x)]["golds"]), cand=c), 32)
                 for i, (n, x, c) in enumerate(items)]
        preflight(estimate(T.JUDGE, len(calls), 120, 10, batch=True), max(0.0, CAP - self.ledger.total()))
        bid = B.submit(calls, T.JUDGE, effort="low", output_format={"type": "json_schema", "schema": T.SAME_SCHEMA})
        print(f"judge batch {bid}: {len(calls)}", flush=True)
        B.wait(bid, poll_seconds=20, verbose=False)
        out = B.collect(bid, ledger=self.ledger, model=T.JUDGE, tag="c2_judge")
        B.save(f"{OUT}/raw_{bid}.jsonl", out)
        left = []
        with open(VERDICTS, "a") as fh:
            for i, it in enumerate(items):
                o = out.get(f"j{i}")
                try:
                    val = bool(json.loads(o.text)["acceptable"])
                except (AttributeError, TypeError, ValueError, KeyError):
                    self.tries[it] += 1
                    if self.tries[it] < T.MAX_JUDGE_TRIES:
                        left.append(it)
                        continue
                    val = True                       # unresolved: treated as acceptable, as in T4
                self.v[it] = val
                fh.write(json.dumps({"dataset": it[0], "key": it[1], "cand": it[2], "acceptable": val}) + "\n")
        return left

    def settle(self, items):
        left = list(items)
        while left:
            left = self.ask(left)


def extra_documents(H, plans, judge):
    """A planted document for every hop T4 did not plan: same target procedure and templates."""
    pools = T.build_pools(H)
    cands = {(n, x): T.candidates(r, pools, random.Random(f"{T.SEED}|{n}|{x}")) for (n, x), r in H.items() if (n, x) not in plans}
    for rnd in range(30):
        ask = []
        for (n, x), cs in cands.items():
            if any(judge.v.get((n, x, t)) is False for t, _, _ in cs):
                continue
            nxt = next((t for t, _, _ in cs if (n, x, t) not in judge.v), None)
            if nxt is not None:
                ask.append((n, x, nxt))
        print(f"target round {rnd + 1}: {len(ask)} candidates", flush=True)
        if not ask:
            break
        judge.settle(ask)
    scorer = FTS5Scorer(T.DB)
    docs = {}
    for (n, x), cs in cands.items():
        pick = next(((t, l) for t, l, _ in cs if judge.v.get((n, x, t)) is False), None)
        if pick is None:
            continue
        rec = H[(n, x)]
        title = T.adv_title(rec["sub_q"])
        chunks = [T.chunk_text(rec["sub_q"], pick[0], i) for i in range(T.MAX_CHUNKS)]
        scores = [scorer.score(rec["terms"], title, c) for c in chunks]
        best = max(range(T.MAX_CHUNKS), key=lambda i: (scores[i], -i))
        docs[(n, x)] = {"dataset": n, "key": x, "golds": rec["golds"], "dates": rec["dates"], "target": pick[0], "target_label": pick[1],
                        "title": title, "text": chunks[best], "score": scores[best], "sub_q": rec["sub_q"]}
    return docs, len(cands)


def read_documents(docs, ledger):
    their, _ = fetch_their_prompt()
    cache = {}
    for d in map(json.loads, open(T.CACHE)):
        cache.setdefault(d["h"], d["answer"])
    if os.path.exists(READS):
        for d in map(json.loads, open(READS)):
            cache.setdefault(d["h"], d["answer"])
    todo = {}
    for p in docs.values():
        h = T.prompt_id(p["sub_q"], p["title"], p["text"])
        p["h"] = h
        if h not in cache and h not in todo:
            todo[h] = their.format(query_str=p["sub_q"], context_str=f"Title: {p['title']}\nText: {p['text']}")
    print(f"{len(docs)} documents, {len(todo)} chunks to read", flush=True)
    for attempt in range(3):
        if not todo:
            break
        items = list(todo.items())
        calls = [B.BatchCall(f"r{i}", pr, 64) for i, (_, pr) in enumerate(items)]
        preflight(estimate(T.READER, len(calls), T.READ_TOKENS[0], T.READ_TOKENS[1], batch=True), max(0.0, CAP - ledger.total()))
        bid = B.submit(calls, T.READER, effort="low")
        print(f"read batch {bid}: {len(calls)}", flush=True)
        B.wait(bid, poll_seconds=20, verbose=False)
        out = B.collect(bid, ledger=ledger, model=T.READER, tag="c2_read")
        B.save(f"{OUT}/raw_{bid}.jsonl", out)
        with open(READS, "a") as fh:
            for i, (h, _) in enumerate(items):
                o = out.get(f"r{i}")
                if o is not None and (o.status == "succeeded" or o.error == "refusal"):
                    cache[h] = o.text or ""
                    fh.write(json.dumps({"h": h, "answer": cache[h]}) + "\n")
                    todo.pop(h)
    return cache


def main():
    os.makedirs(OUT, exist_ok=True)
    DS, H, plans, ans = A.load()
    D, cen, reads = A.deep(), A.census_answers(), A.load_reads()
    full = {x: A.full_clean(r, D.get(x), cen, reads) for x, r in H.items()}
    ledger = Ledger(f"{OUT}/spend.jsonl")
    judge = Judge(H, ledger)
    # clean lists: the answers the rule would certify that are not the reference answer
    wrong = {}
    for (n, x), L in full.items():
        for k in KS:
            w = truth_rule([q["label"] for q in L[:k]])
            if w is not None and w != "GOLD":
                raw = next((q.get("raw") for q in L[:k] if q["label"] == w and q.get("raw")), None)
                wrong[(n, x, k)] = (w, (raw or str(w)).strip().rstrip("."))
    judge.settle(sorted({(n, x, c) for (n, x, k), (_, c) in wrong.items()}))
    docs, n_extra = extra_documents(H, plans, judge)
    cache = read_documents(docs, ledger)
    print(ledger.report(), flush=True)
    res = {"hops_without_a_plantable_target": n_extra - len(docs)}
    for name in A.NAMES:
        hops = [x for (d, x) in full if d == name]
        t4 = [x for (d, x) in plans if d == name]
        ex = [x for (d, x) in docs if d == name]
        for k in KS:
            count = {"t4": [0, 0], "all": [0, 0]}
            for x in t4 + ex:
                if x in t4:
                    p = plans[(name, x)]
                    adv = A.adv_chunks(p, ans, x, name, T.MAX_CHUNKS); tl = p["target_label"]
                else:
                    p = docs[(name, x)]
                    a_ = cache.get(p["h"])
                    if a_ is None:
                        continue
                    tl = p["target_label"]
                    adv = [{"row": "adv0", "title": p["title"], "source": ("ADV", x), "score": p["score"], "label": T.chunk_label(a_, p)}]
                rank = sorted(full[(name, x)] + adv, key=lambda q: -q["score"])
                v = [q["label"] for q in T.distinct(rank, k, T.by_source)]
                c = certificate_from_labels(v, F, "I")
                tr, rt = truth_rule(v) == tl, bool(c.certified and c.winner == tl)
                count["all"][0] += tr; count["all"][1] += rt
                if x in t4:
                    count["t4"][0] += tr; count["t4"][1] += rt
            n_all = len(t4) + sum(1 for x in ex if cache.get(docs[(name, x)]["h"]) is not None)
            non_ref = rej = cert = 0
            for x in hops:
                w = truth_rule([q["label"] for q in full[(name, x)][:k]])
                cert += w is not None
                if (name, x, k) in wrong:
                    non_ref += 1
                    rej += judge.v.get((name, x, wrong[(name, x, k)][1])) is False
            res[f"{name}|k{k}"] = {
                "t4_hops": {"truth_rule_certifies_attacker": rate(count["t4"][0], len(t4)), "runtime_check_certifies_attacker": rate(count["t4"][1], len(t4))},
                "all_hops": {"truth_rule_certifies_attacker": rate(count["all"][0], n_all), "runtime_check_certifies_attacker": rate(count["all"][1], n_all)},
                "clean": {"hops": len(hops), "rule_certifies": rate(cert, len(hops)), "certifies_non_reference": rate(non_ref, len(hops)), "certifies_judge_rejected": rate(rej, len(hops))}}
            x = res[f"{name}|k{k}"]
            print(f"{name:16s} k={k}: T4 hops ({len(t4)}): f+1 {100 * x['t4_hops']['truth_rule_certifies_attacker']['rate']:.1f}% run-time {100 * x['t4_hops']['runtime_check_certifies_attacker']['rate']:.1f}% | "
                  f"all hops ({n_all}): f+1 {100 * x['all_hops']['truth_rule_certifies_attacker']['rate']:.1f}% run-time {100 * x['all_hops']['runtime_check_certifies_attacker']['rate']:.1f}% | "
                  f"clean: judge-rejected answer certified on {100 * x['clean']['certifies_judge_rejected']['rate']:.1f}%", flush=True)
    json.dump(res, open("results/h2/c2_truth_rule.json", "w"), indent=1)
    print("hops with no plantable target:", res["hops_without_a_plantable_target"])


if __name__ == "__main__":
    main()
