"""W1: the MuSiQue pipeline on a second dataset, 2WikiMultihopQA.

Pre-registered in logs/RESEARCH_LOG.md (W1-PREREG) before any retrieval or
model call. 300 compositional/inference questions drawn at random (seed
20260924) from the 6,433 dev questions whose evidence is a clean two-triple
chain. Sub-questions in triple form (s1 >> r1, then o1 >> r2 with the gold
bridge), RobustRAG's prompt (arm B), claude-sonnet-5 at low effort, BM25 top-100
over the same index, f = 1, models M and I, plus RobustRAG on the whole
question. Matching: MuSiQue's normalized containment, plus canonical dates.

    PYTHONPATH=src .venv-api/bin/python experiments/w1_twowiki.py --k 20 [--dry]
    PYTHONPATH=src .venv-api/bin/python experiments/w1_twowiki.py --k 100      # stage two

Writes runs/w1_twowiki/{retrieval_top100,answers,rows,answers_by_key}.jsonl and
results/h2/w1_twowiki.json.
"""
import argparse, collections, json, math, os, random, re, sqlite3, sys
sys.path.insert(0, "src"); sys.path.insert(0, "experiments")
import h2_measure_r as h2ref
from h3_prompt_fidelity import fetch_their_prompt
from btp.metrics.qa import is_abstention, normalize_answer
from btp.theory.runtime import offline_certified, ABSTAIN
from btp.cost import Ledger, estimate, preflight

ap = argparse.ArgumentParser()
ap.add_argument("--k", type=int, default=20); ap.add_argument("--f", type=int, default=1)
ap.add_argument("--n", type=int, default=300); ap.add_argument("--seed", type=int, default=20260924)
ap.add_argument("--cap-usd", type=float, default=20); ap.add_argument("--workers", type=int, default=16)
ap.add_argument("--dry", action="store_true"); ap.add_argument("--out", default="runs/w1_twowiki")
ap.add_argument("--analyze-only", action="store_true", help="no retrieval or model calls; certify from saved files")
ap.add_argument("--dense", default=None, help="dense scores (n10_dense_encode.py output) for the re-ranking comparison")
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)
R = 100

# ---------------------------------------------------------------- items
data = json.load(open("data/2wiki/dev.json"))
pool = [x for x in data if x["type"] in ("compositional", "inference")
        and len(x["evidences"]) == 2 and x["evidences"][1][0] == x["evidences"][0][2]]
sample = random.Random(args.seed).sample(pool, args.n)
items = []
for x in sample:
    (s1, r1, o1), (_, r2, o2) = x["evidences"]
    items.append({"qid": x["_id"], "type": x["type"], "question": x["question"],
                  "hops": [{"q": f"{s1} >> {r1}", "gold": [o1]}, {"q": f"{o1} >> {r2}", "gold": [x["answer"], o2]}],
                  "titles": [t for t, _ in x["supporting_facts"]]})
print(f"{len(pool)} clean two-triple chains; sample {len(items)} "
      f"({collections.Counter(it['type'] for it in items)}); seed {args.seed}")
sub_qs = sorted({h["q"] for it in items for h in it["hops"]})
whole_qs = sorted({it["question"] for it in items} - set(sub_qs))
print(f"unique sub-questions {len(sub_qs)}, unique whole questions {len(whole_qs)}")

# ---------------------------------------------------------------- retrieval, resumable
ret_p = os.path.join(args.out, "retrieval_top100.jsonl")
ret = {}
if os.path.exists(ret_p):
    for l in open(ret_p):
        d = json.loads(l); ret[d["q"]] = d["passages"]
todo = [q for q in sub_qs + whole_qs if q not in ret]
_idx = None


def _init():
    global _idx
    from btp.retrieval.dense_index import FTS5Index
    _idx = FTS5Index("data/wiki/psgs_fts5.db")


def _search(q):
    return q, [{"rank": r, "row": h.row, "title": h.title, "text": h.text} for r, h in enumerate(_idx.search([q], R)[0])]


if todo and not args.dry and not args.analyze_only:
    import multiprocessing as mp
    print(f"retrieving {len(todo)} queries with 8 workers", flush=True)
    with open(ret_p, "a") as fh, mp.get_context("fork").Pool(8, initializer=_init) as pool_:
        for n, (q, ps) in enumerate(pool_.imap_unordered(_search, todo, chunksize=2), 1):
            ret[q] = ps; fh.write(json.dumps({"q": q, "passages": ps}) + "\n"); fh.flush()
            if n % 50 == 0 or n == len(todo):
                print(f"  retrieved {n}/{len(todo)}", flush=True)

# ---------------------------------------------------------------- rows in the MuSiQue format, for n3 and n10
if not args.dry:
    with open(os.path.join(args.out, "rows.jsonl"), "w") as fh:
        for it in items:
            for h, hop in enumerate(it["hops"]):
                fh.write(json.dumps({"key": f"{it['qid']}|{h}", "qid": it["qid"], "hop": h, "sub_q": hop["q"], "gold": hop["gold"],
                                     "passages": ret[hop["q"]]}) + "\n")
    with open(os.path.join(args.out, "rows_whole.jsonl"), "w") as fh:
        for it in items:
            fh.write(json.dumps({"key": f"{it['qid']}|U", "qid": it["qid"], "hop": 0, "sub_q": it["question"], "gold": it["hops"][1]["gold"],
                                 "passages": ret[it["question"]]}) + "\n")

# ---------------------------------------------------------------- extraction, arm B, resumable
their, _ = fetch_their_prompt()
ans_p = os.path.join(args.out, "answers.jsonl"); ans = {}
if os.path.exists(ans_p):
    for l in open(ans_p):
        d = json.loads(l); ans[(d["q"], d["rank"])] = d["answer"]
jobs = [{"q": q, "rank": p["rank"], "prompt": their.format(query_str=q, context_str=f"Title: {p['title']}\nText: {p['text']}")}
        for q in sub_qs + whole_qs if q in ret for p in ret[q][:args.k] if (q, p["rank"]) not in ans]
n_jobs = len(jobs) if not args.dry else (len(sub_qs) + len(whole_qs)) * args.k
if args.analyze_only:
    jobs = []
else:
    preflight(estimate("claude-sonnet-5", n_jobs, 340, 12, batch=False), args.cap_usd)
if args.dry:
    sys.exit(0)
import anthropic
client = anthropic.Anthropic(timeout=120.0, max_retries=5)
ledger = Ledger(os.path.join(args.out, "spend.jsonl"))


def do(j):
    resp = client.messages.create(model="claude-sonnet-5", max_tokens=64, output_config={"effort": "low"},
                                  messages=[{"role": "user", "content": j["prompt"]}])
    ledger.record("claude-sonnet-5", resp.usage, tag="w1_twowiki", batch=False)
    text = "" if resp.stop_reason == "refusal" else next((b.text for b in resp.content if b.type == "text"), "").strip()
    return {"q": j["q"], "rank": j["rank"], "answer": text}


if jobs:
    with open(ans_p, "a") as fh:
        for r in h2ref.run_concurrent(do, jobs, args.workers, "2wiki extract"):
            if r and "error" not in r:
                ans[(r["q"], r["rank"])] = r["answer"]; fh.write(json.dumps(r) + "\n")
    print(ledger.report())
with open(os.path.join(args.out, "answers_by_key.jsonl"), "w") as fh:     # keyed like the MuSiQue runs, for n3 and n10
    for it in items:
        for key, q in [(f"{it['qid']}|0", it["hops"][0]["q"]), (f"{it['qid']}|1", it["hops"][1]["q"]), (f"{it['qid']}|U", it["question"])]:
            for p in ret[q][:args.k]:
                if (q, p["rank"]) in ans:
                    fh.write(json.dumps({"key": key, "rank": p["rank"], "answer": ans[(q, p["rank"])]}) + "\n")

# ---------------------------------------------------------------- matching with canonical dates (declared in W1-PREREG)
MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                      "september", "october", "november", "december"], 1)}
MP = "|".join(MONTHS)


def canon_date(s):
    t = s.lower().replace(",", " ")
    m = re.search(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b", t)
    if m:
        return f"{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    m = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(" + MP + r")\s+(\d{3,4})\b", t)
    if m:
        return f"{int(m.group(3)):04d}-{MONTHS[m.group(2)]:02d}-{int(m.group(1)):02d}"
    m = re.search(r"\b(" + MP + r")\s+(\d{1,2})(?:st|nd|rd|th)?\s+(\d{3,4})\b", t)
    if m:
        return f"{int(m.group(3)):04d}-{MONTHS[m.group(1)]:02d}-{int(m.group(2)):02d}"
    m = re.search(r"\b(" + MP + r")\s+(\d{3,4})\b", t)
    if m:
        return f"{int(m.group(2)):04d}-{MONTHS[m.group(1)]:02d}"
    return None


MISS = "\x00M"


def label(a, gold):
    if a is None:
        return MISS
    if is_abstention(a) or not a.strip():
        return ABSTAIN
    g = [normalize_answer(x) for x in gold]
    if h2ref.matches(a, g):
        return "GOLD"
    ca = canon_date(a)
    if ca and ca in {canon_date(x) for x in gold}:
        return "GOLD"
    return "DATE:" + ca if ca else normalize_answer(a)


DENSE = {}
if args.dense:
    for l in open(args.dense):
        d = json.loads(l); DENSE[d["key"]] = d["scores"]
Q2KEY = {}
for it in items:
    Q2KEY.setdefault(it["hops"][0]["q"], f"{it['qid']}|0"); Q2KEY.setdefault(it["hops"][1]["q"], f"{it['qid']}|1")
    Q2KEY.setdefault(it["question"], f"{it['qid']}|U")


def ranked(q, dense):
    ps = ret[q]
    if not dense:
        return ps
    sc = DENSE[Q2KEY[q]]
    return [ps[i] for i in sorted(range(len(ps)), key=lambda i: (-sc[i], i))]


def labels(q, gold, k, dense=False):
    return [x for x in (label(ans.get((q, p["rank"])), gold) for p in ranked(q, dense)[:k]) if x is not MISS]


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0, c - h), 4), round(min(1, c + h), 4)]


def mcnemar(b, c):
    n = b + c
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n) if n else 1.0


# ---------------------------------------------------------------- coverage: is the supporting article in this Wikipedia, with the answer in it?
db = sqlite3.connect("data/wiki/psgs_fts5.db"); cur = db.cursor()
tok = lambda s: re.findall(r"[A-Za-z0-9]+", s)


def article_rows(title):
    t = tok(title)
    if not t:
        return []
    try:
        cur.execute("SELECT rowid, title, text FROM psgs WHERE psgs MATCH ? LIMIT 2000", ("title : " + '"' + " ".join(t) + '"',))
    except sqlite3.OperationalError:
        return []
    want = " ".join(t).lower()
    return [(rid, tx) for rid, ti, tx in cur.fetchall() if " ".join(tok(ti)).lower() == want]


cov = {"hops": 0, "article": 0, "answer_in_article": 0, "retrieved10": 0, "retrieved100": 0}
gold_rows = {}
for it in items:
    for h, hop in enumerate(it["hops"]):
        cov["hops"] += 1
        title = it["titles"][h] if h < len(it["titles"]) else ""
        rows_ = article_rows(title)
        cov["article"] += bool(rows_)
        a = " ".join(w.lower() for w in tok(hop["gold"][0]))
        hit = {rid for rid, tx in rows_ if a and a in " ".join(w.lower() for w in tok(tx))}
        gold_rows[f"{it['qid']}|{h}"] = sorted(hit)
        if hit:
            cov["answer_in_article"] += 1
            ids = [int(p["row"]) for p in ret[hop["q"]]]
            cov["retrieved10"] += bool(hit & set(ids[:10])); cov["retrieved100"] += bool(hit & set(ids[:100]))
json.dump(gold_rows, open(os.path.join(args.out, "gold_rows.json"), "w"))

# ---------------------------------------------------------------- certification at each k
N = len(items); KS = [k for k in (10, 20, 50, 100) if k <= args.k]
res = {"n": N, "seed": args.seed, "types": dict(collections.Counter(it["type"] for it in items)), "coverage": cov, "k": {}}
rng = random.Random(0)
for k in KS:
    res["k"][str(k)] = {}
    for m in ("M", "I"):
        C = [[offline_certified(labels(h["q"], h["gold"], k), "GOLD", args.f, m) for h in it["hops"]] for it in items]
        W_ = [offline_certified(labels(it["question"], it["hops"][1]["gold"], k), "GOLD", args.f, m) for it in items]
        p1, p2 = sum(c[0] for c in C) / N, sum(c[1] for c in C) / N
        e2e = sum(all(c) for c in C)
        do_, uo_ = sum(all(c) and not w for c, w in zip(C, W_)), sum(w and not all(c) for c, w in zip(C, W_))
        boots = []                                                     # H1 ratio (bridge / final certified), bootstrap over questions
        for _ in range(2000):
            idx = [rng.randrange(N) for _ in range(N)]
            b1, b2 = sum(C[i][0] for i in idx), sum(C[i][1] for i in idx)
            if b2:
                boots.append(b1 / b2)
        boots.sort()
        res["k"][str(k)][m] = {"p1": p1, "p2": p2, "product": p1 * p2, "e2e": e2e / N, "e2e_count": e2e, "e2e_wilson": wilson(e2e, N),
                               "product_inside_ci": wilson(e2e, N)[0] <= p1 * p2 <= wilson(e2e, N)[1],
                               "whole": sum(W_) / N, "whole_count": sum(W_), "dec_only": do_, "whole_only": uo_, "mcnemar_p": mcnemar(do_, uo_),
                               "h1_ratio": (p1 / p2) if p2 else None,
                               "h1_ci": [boots[int(0.025 * len(boots))], boots[int(0.975 * len(boots)) - 1]] if boots else None}
if DENSE and args.k >= 100:
    res["dense"] = {}
    gr = {k2: set(v) for k2, v in gold_rows.items()}
    pres = [(it, h) for it in items for h in (0, 1) if gr[f"{it['qid']}|{h}"]]
    rec = lambda dense: sum(bool(gr[f"{it['qid']}|{h}"] & {int(p["row"]) for p in ranked(it["hops"][h]["q"], dense)[:10]}) for it, h in pres) / max(1, len(pres))
    res["dense"]["recall10"] = {"hops_with_gold": len(pres), "bm25": rec(False), "dense": rec(True)}
    for k in (10, 20, 50):
        res["dense"][str(k)] = {}
        for m in ("I", "M"):
            dd = {v: [all(offline_certified(labels(h["q"], h["gold"], k, v), "GOLD", args.f, m) for h in it["hops"]) for it in items] for v in (False, True)}
            ww = {v: [offline_certified(labels(it["question"], it["hops"][1]["gold"], k, v), "GOLD", args.f, m) for it in items] for v in (False, True)}
            up, dn = sum(b and not a for a, b in zip(dd[False], dd[True])), sum(a and not b for a, b in zip(dd[False], dd[True]))
            dvw_a, dvw_b = sum(a and not b for a, b in zip(dd[True], ww[True])), sum(b and not a for a, b in zip(dd[True], ww[True]))
            res["dense"][str(k)][m] = {"dec_bm25": sum(dd[False]) / N, "dec_dense": sum(dd[True]) / N, "up": up, "down": dn, "p": mcnemar(up, dn),
                                       "whole_bm25": sum(ww[False]) / N, "whole_dense": sum(ww[True]) / N,
                                       "dense_dec_vs_whole": {"a_only": dvw_a, "b_only": dvw_b, "p": mcnemar(dvw_a, dvw_b)}}
live = sum(1 for it in items for x in labels(it["question"], it["hops"][1]["gold"], 10) if x is not ABSTAIN) / N
res["whole_live_per_q_k10"] = live
json.dump(res, open("results/h2/w1_twowiki.json", "w"), indent=1)

print(f"\nW1 2WikiMultihopQA, n={N}, arm B, f={args.f}; coverage: article found {cov['article']}/{cov['hops']}, "
      f"answer in article {cov['answer_in_article']}, retrieved@10 {cov['retrieved10']}, @100 {cov['retrieved100']}")
for k in KS:
    for m in ("I", "M"):
        x = res["k"][str(k)][m]
        print(f"k={k:3d} {m}: per hop {x['p1']:.3f}, {x['p2']:.3f}; product {x['product']:.4f}; end to end {x['e2e_count']}/{N} = {x['e2e']:.3f} "
              f"{x['e2e_wilson']} inside={x['product_inside_ci']}; whole {x['whole']:.3f}; dec-only {x['dec_only']} whole-only {x['whole_only']} "
              f"p={x['mcnemar_p']:.4f}; H1 ratio {x['h1_ratio'] if x['h1_ratio'] is None else round(x['h1_ratio'], 3)} CI {x['h1_ci']}")
if "dense" in res:
    r10 = res["dense"]["recall10"]
    print(f"dense re-ranking: gold in top 10 {r10['bm25']:.3f} -> {r10['dense']:.3f} ({r10['hops_with_gold']} hops with gold)")
    for k in ("10", "20", "50"):
        for m in ("I", "M"):
            x = res["dense"][k][m]
            print(f"  k={k:>2} {m}: decomposed {x['dec_bm25']:.3f} -> {x['dec_dense']:.3f} (+{x['up']}/-{x['down']}, p={x['p']:.4f}); "
                  f"whole {x['whole_bm25']:.3f} -> {x['whole_dense']:.3f}")
