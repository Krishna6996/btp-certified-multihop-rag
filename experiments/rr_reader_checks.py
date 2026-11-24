"""RR: two reader checks the blind reviewers asked for, with the open readers on RE2's BM25 lists.

Preregistered in logs/RESEARCH_LOG.md (RR-PREREG).
  fresh   Proposition 1 treats each passage's vote as fixed: every experiment uses one saved answer per exact prompt. Greedy
          decoding with an open model is deterministic only up to batch arithmetic, so each reader reads its BM25 top-10
          prompts again with a different batch size, and we count the certificates that survive the fresh answers.
  concat  The usual RAG reader sees all retrieved passages at once. Each reader answers from the BM25 top 10 concatenated,
          with RobustRAG's prompt, so the isolate-then-vote pipeline can be placed against it (EM, F1 and our alias-aware match).

Every step runs on Pragya:
    python experiments/rr_reader_checks.py plan --db DB --template FILE
    python experiments/rr_reader_checks.py run --part fresh|concat --model DIR --name NAME --shard i/n --batch B
    python experiments/rr_reader_checks.py analyze
"""
import argparse, collections, glob, gzip, json, os, re, string, sys

sys.path[:0] = ["experiments", "src"]
import re2_one_chunk as R2

OUT, RESULT = "runs/rr", "results/h2/rr_reader_checks.json"
K, F = 10, 1
READERS = ("ministral", "qwen")
DATASETS = ("MuSiQue", "2WikiMultihopQA", "NQ")


def hops_and_index():
    hops = [json.loads(l) for l in gzip.open(f"{R2.BASE}/hops.jsonl.gz", "rt")]
    ix = collections.defaultdict(dict)
    for d in map(json.loads, gzip.open(f"{R2.BASE}/index.jsonl.gz", "rt")):
        ix[(d["d"], d["k"])][d["r"]] = d["id"]
    return hops, ix


def top10(h):
    return R2.merged(*h["bm"], [])[:K]          # the clean BM25 list in the order every RE experiment certifies


def cmd_plan(a):
    their = R2.their_template(a.template)
    hops, ix = hops_and_index()
    want = {i for h in hops for r in top10(h) for i in [ix[(h["d"], h["k"])].get(r)] if i}
    os.makedirs(OUT, exist_ok=True)
    n = 0
    with gzip.open(f"{R2.BASE}/prompts.jsonl.gz", "rt") as fi, gzip.open(f"{OUT}/prompts_fresh.jsonl.gz", "wt") as fo:
        for l in fi:
            d = json.loads(l)
            if d["id"] in want:
                fo.write(l if l.endswith("\n") else l + "\n"); n += 1
    texts = R2.texts_for(a.db, [r for h in hops for r in top10(h)])
    m = 0
    with gzip.open(f"{OUT}/prompts_concat.jsonl.gz", "wt") as fo, gzip.open(f"{OUT}/index_concat.jsonl.gz", "wt") as fx:
        seen = set()
        for h in hops:
            ctx = "\n\n".join(f"Title: {texts[r][0]}\nText: {texts[r][1]}" for r in top10(h))
            prompt = their.format(query_str=h["q"], context_str=ctx)
            p = R2.pid(prompt)
            fx.write(json.dumps({"d": h["d"], "k": h["k"], "id": p}) + "\n")
            if p not in seen:
                seen.add(p); fo.write(json.dumps({"id": p, "prompt": prompt}) + "\n"); m += 1
    print(f"fresh: {n:,} of {len(want):,} top-10 prompts found; concat: {m:,} prompts for {len(hops):,} hops", flush=True)
    if n != len(want):
        raise SystemExit("some top-10 prompts are missing from RE2's prompt file (RR-PREREG)")


def cmd_run(a):
    import b2_open_reader as B2
    B2.OUT, B2.PROMPTS = f"{OUT}/{a.part}", f"{OUT}/prompts_{a.part}.jsonl.gz"
    if a.part == "concat":
        B2.MAX_INPUT_TOKENS = 8192            # ten passages together: 2 of 5,531 prompts pass the 3,072 limit set for single passages
    os.makedirs(B2.OUT, exist_ok=True)
    B2.cmd_run(a)


def answers(path_glob):
    ans = {}
    for f in sorted(glob.glob(path_glob)):
        for l in open(f):
            try:
                d = json.loads(l)
            except ValueError:
                continue
            ans.setdefault(d["id"], d["answer"])
    return ans


def norm(s):
    s = s.lower()
    s = "".join(ch for ch in s if ch not in set(string.punctuation))
    s = re.sub(r"\b(a|an|the)\b", " ", s)
    return " ".join(s.split())


def f1(pred, gold):
    p, g = norm(pred).split(), norm(gold).split()
    common = collections.Counter(p) & collections.Counter(g)
    s = sum(common.values())
    if not p or not g or not s:
        return float(not p and not g)
    return 2 * s / (len(p) + len(g))


def cmd_analyze(a):
    import common_labels as cl
    from btp.theory.runtime import offline_certified, plurality
    hops, ix = hops_and_index()
    cix = {(d["d"], d["k"]): d["id"] for d in map(json.loads, gzip.open(f"{OUT}/index_concat.jsonl.gz", "rt"))}
    res = {}
    for name in READERS:
        saved = answers(f"{R2.BASE}/answers_{name}.*.jsonl")
        fresh = answers(f"{OUT}/fresh/answers_{name}.*.jsonl")
        concat = answers(f"{OUT}/concat/answers_{name}.*.jsonl")
        t = collections.Counter()
        for h in hops:
            x, d = (h["d"], h["k"]), h["d"]
            lab = lambda A, r: cl.MISSING if A.get(ix[x].get(r)) is None else cl._label(A[ix[x][r]], h["golds"], dates=h["dates"])
            v0 = [lab(saved, r) for r in top10(h)]
            v1 = [lab(fresh, r) for r in top10(h)]
            if cl.MISSING in v0:
                t[(d, "unread")] += 1
                continue
            t[(d, "hops")] += 1
            t[(d, "votes")] += len(v0)
            t[(d, "votes_changed")] += sum(1 for p, q in zip(v0, v1) if p != q and q != cl.MISSING)
            t[(d, "fresh_missing")] += sum(1 for q in v1 if q == cl.MISSING)
            win = plurality(v0)
            t[(d, "plurality_correct")] += win == "GOLD"
            cert = offline_certified(v0, "GOLD", F, "I", capacity=K)
            t[(d, "certified")] += bool(cert)
            if cert and cl.MISSING not in v1:
                t[(d, "certified_fresh_read")] += 1
                t[(d, "certified_survives")] += bool(offline_certified(v1, "GOLD", F, "I", capacity=K))
            wrong = win not in (None, "GOLD") and win is not cl.ABSTAIN and bool(offline_certified(v0, win, F, "I", capacity=K))
            t[(d, "certified_wrong")] += wrong
            c = concat.get(cix.get(x))
            if c is not None:
                t[(d, "concat_read")] += 1
                t[(d, "concat_match")] += cl._label(c, h["golds"], dates=h["dates"]) == "GOLD"
                t[(d, "concat_em")] += any(norm(c) == norm(g) for g in h["golds"])
                t[(d, "concat_f1_x1000")] += round(1000 * max(f1(c, g) for g in h["golds"]))
        res[name] = {"|".join(k): v for k, v in sorted(t.items())}
        for d in DATASETS:
            n = t[(d, "hops")]
            print(f"{name:9s} {d:16s} hops {n:5d}  certified {t[(d, 'certified')]:4d}  survive fresh {t[(d, 'certified_survives')]}/{t[(d, 'certified_fresh_read')]}  "
                  f"votes changed {t[(d, 'votes_changed')]}/{t[(d, 'votes')]}  wrong certified {t[(d, 'certified_wrong')]}  plurality acc {t[(d, 'plurality_correct')] / max(1, n):.3f}  "
                  f"concat match {t[(d, 'concat_match')] / max(1, t[(d, 'concat_read')]):.3f} EM {t[(d, 'concat_em')] / max(1, t[(d, 'concat_read')]):.3f} "
                  f"F1 {t[(d, 'concat_f1_x1000')] / 1000 / max(1, t[(d, 'concat_read')]):.3f}", flush=True)
    os.makedirs(os.path.dirname(RESULT), exist_ok=True)
    json.dump(res, open(RESULT, "w"), indent=1)
    print("wrote", RESULT, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("plan"); s.add_argument("--db", required=True); s.add_argument("--template", required=True)
    s = sub.add_parser("run"); s.add_argument("--part", choices=("fresh", "concat"), required=True); s.add_argument("--model", required=True)
    s.add_argument("--name", required=True); s.add_argument("--shard", default="0/1"); s.add_argument("--batch", type=int, default=24); s.add_argument("--limit", type=int, default=0)
    sub.add_parser("analyze")
    a = ap.parse_args()
    {"plan": cmd_plan, "run": cmd_run, "analyze": cmd_analyze}[a.cmd](a)
