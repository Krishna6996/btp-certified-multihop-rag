"""N8: deeper chains. MuSiQue 3-hop (3hop1) and 4-hop (4hop1) questions.

Pre-registered in logs/RESEARCH_LOG.md (N8-PREREG) before any call. Same
per-hop protocol as the two-hop runs: gold earlier answers substituted into the
"#i" placeholders, BM25 top-10 over the same 21M-passage index, RobustRAG's
released prompt (arm B), claude-sonnet-5 at low effort, f = 1, models M and I,
string match against the hop's gold (final hop: gold plus MuSiQue aliases).
The undecomposed baseline (RobustRAG on the whole question) is run on the same
items. Identical query strings share one retrieval and one extraction.

    PYTHONPATH=src .venv-api/bin/python experiments/n8_depth_chains.py [--dry]
"""
import argparse, json, math, os, re, sys
sys.path.insert(0, "src"); sys.path.insert(0, "experiments")
import h2_measure_r as h2ref
from h3_prompt_fidelity import fetch_their_prompt
from btp.data import musique
from btp.decompose.canonical import is_comparison_question
from btp.metrics.qa import is_abstention, normalize_answer
from btp.theory.runtime import offline_certified, ABSTAIN
from btp.cost import Ledger, estimate, preflight

ap = argparse.ArgumentParser()
ap.add_argument("--k", type=int, default=10); ap.add_argument("--f", type=int, default=1)
ap.add_argument("--n3", type=int, default=300); ap.add_argument("--dry", action="store_true")
ap.add_argument("--cap-usd", type=float, default=25); ap.add_argument("--workers", type=int, default=16)
ap.add_argument("--out", default="runs/n8_depth")
ap.add_argument("--retrieve", type=int, default=20, help="passages retrieved per query (top-20 file is the reference)")
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)
PH = re.compile(r"#\d+")


def build(n_hops, prefix, limit):
    items, dropped = [], 0
    for it in musique.load("data/musique_ans_v1.0_dev.jsonl", n_hops=n_hops, limit=None):
        if not it.qid.startswith(prefix) or is_comparison_question(it.question):
            continue
        if not all(it.supporting_paragraph(i) for i in range(n_hops)):
            continue
        hops = []
        for i, h in enumerate(it.hops):
            q = musique.resolve_placeholders(h.question, [x.answer for x in it.hops[:i]])
            gold = [h.answer] + (list(it.aliases) if i == n_hops - 1 else [])
            hops.append({"q": q, "gold": gold})
        if any(PH.search(h["q"]) for h in hops):
            dropped += 1
            continue
        items.append({"qid": it.qid, "question": it.question, "hops": hops,
                      "final_gold": [it.answer] + list(it.aliases)})
        if limit and len(items) >= limit:
            break
    return items, dropped


sets = {}
for depth, prefix, limit in ((3, "3hop1", args.n3), (4, "4hop1", None)):
    sets[depth], dropped = build(depth, prefix, limit)
    print(f"depth {depth}: {len(sets[depth])} items ({dropped} dropped for an unresolved placeholder)")

sub_qs = sorted({h["q"] for d in sets for it in sets[d] for h in it["hops"]})
whole_qs = sorted({it["question"] for d in sets for it in sets[d]} - set(sub_qs))
print(f"unique sub-questions {len(sub_qs)}, unique whole questions {len(whole_qs)}")

# ---- retrieval: top-20 per unique string, resumable, sub-questions first ----
R = max(args.retrieve, args.k)
ret_p = os.path.join(args.out, "retrieval.jsonl" if R == 20 else f"retrieval_top{R}.jsonl")
ret = {}
if os.path.exists(ret_p):
    for l in open(ret_p):
        d = json.loads(l); ret[d["q"]] = d["passages"]
todo = [q for q in sub_qs + whole_qs if q not in ret]
_idx = None


def _init():
    global _idx
    from btp.retrieval.dense_index import FTS5Index
    _idx = FTS5Index("data/wiki/psgs_fts5.db")        # one read-only connection per worker


def _search(q):
    return q, [{"rank": r, "row": h.row, "title": h.title, "text": h.text}
               for r, h in enumerate(_idx.search([q], R)[0])]


if todo and not args.dry:
    import multiprocessing as mp
    print(f"retrieving {len(todo)} queries with 8 workers", flush=True)
    with open(ret_p, "a") as fh, mp.get_context("fork").Pool(8, initializer=_init) as pool:
        for n, (q, ps) in enumerate(pool.imap_unordered(_search, todo, chunksize=2), 1):
            ret[q] = ps; fh.write(json.dumps({"q": q, "passages": ps}) + "\n"); fh.flush()
            if n % 50 == 0 or n == len(todo):
                print(f"  retrieved {n}/{len(todo)}", flush=True)

if R != 20 and not args.dry:
    # answers are keyed by (query, rank): reuse is valid only if the top-20 prefix is identical
    old20 = {}
    for l in open(os.path.join(args.out, "retrieval.jsonl")):
        d = json.loads(l); old20[d["q"]] = [p["row"] for p in d["passages"]]
    bad = [q for q in ret if [p["row"] for p in ret[q][:20]] != old20.get(q)]
    if bad:
        raise SystemExit(f"top-20 prefix differs for {len(bad)} queries, e.g. {bad[:2]}; not reusing answers")
    print(f"top-20 prefix identical for all {len(ret)} queries", flush=True)

# ---- extraction: arm B prompt, top-k, resumable ----
their, _ = fetch_their_prompt()
ans_p = os.path.join(args.out, "answers.jsonl"); ans = {}
if os.path.exists(ans_p):
    for l in open(ans_p):
        d = json.loads(l); ans[(d["q"], d["rank"])] = d["answer"]
jobs = [{"q": q, "rank": p["rank"],
         "prompt": their.format(query_str=q, context_str=f"Title: {p['title']}\nText: {p['text']}")}
        for q in sub_qs + whole_qs if q in ret for p in ret[q][:args.k] if (q, p["rank"]) not in ans]
n_jobs_full = len(jobs) if not args.dry else (len(sub_qs) + len(whole_qs)) * args.k
preflight(estimate("claude-sonnet-5", n_jobs_full, 340, 12, batch=False), args.cap_usd)
if args.dry:
    sys.exit(0)
import anthropic
client = anthropic.Anthropic(timeout=120.0, max_retries=5)
ledger = Ledger(os.path.join(args.out, "spend.jsonl"))


def do(j):
    resp = client.messages.create(model="claude-sonnet-5", max_tokens=64, output_config={"effort": "low"},
                                  messages=[{"role": "user", "content": j["prompt"]}])
    ledger.record("claude-sonnet-5", resp.usage, tag="n8_depth", batch=False)
    text = "" if resp.stop_reason == "refusal" else next((b.text for b in resp.content if b.type == "text"), "").strip()
    return {"q": j["q"], "rank": j["rank"], "answer": text}


if jobs:
    with open(ans_p, "a") as fh:
        for r in h2ref.run_concurrent(do, jobs, args.workers, "depth extract"):
            if r and "error" not in r:
                ans[(r["q"], r["rank"])] = r["answer"]; fh.write(json.dumps(r) + "\n")
    print(ledger.report())

# ---- certification ----
MISS = "\x00M"


def labels(q, gold):
    g = [normalize_answer(x) for x in gold]
    out = []
    for p in ret[q][:args.k]:
        a = ans.get((q, p["rank"]))
        if a is None:
            out.append(MISS)
        elif is_abstention(a) or not a.strip():
            out.append(ABSTAIN)
        else:
            out.append("GOLD" if h2ref.matches(a, g) else normalize_answer(a))
    return out


def cert(q, gold, model):
    L = [x for x in labels(q, gold) if x is not MISS]
    return offline_certified(L, "GOLD", args.f, model)


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0, c - h), 4), round(min(1, c + h), 4)]


def mcnemar_exact(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


two_hop_qs = {json.loads(l)["sub_q"] for l in open("runs/h2_judge_n300/rows.jsonl")}
missing = sum(1 for (q, r) in [(q, p["rank"]) for q in sub_qs + whole_qs for p in ret.get(q, [])[:args.k]]
              if (q, r) not in ans)
res = {"k": args.k, "f": args.f, "missing_answers": missing, "depths": {}}
for depth, items in sets.items():
    n = len(items); D = {"n": n}
    inst = [h["q"] for it in items for h in it["hops"]]
    D["hop_instances"] = len(inst); D["unique_sub_questions"] = len(set(inst))
    D["hop_instances_seen_in_2hop_set"] = sum(q in two_hop_qs for q in inst)
    for model in ("M", "I"):
        C = [[cert(h["q"], h["gold"], model) for h in it["hops"]] for it in items]
        pos = [sum(c[i] for c in C) / n for i in range(depth)]
        e2e_k = sum(all(c) for c in C)
        und = [cert(it["question"], it["final_gold"], model) for it in items]
        dec_only = sum(all(c) and not u for c, u in zip(C, und)); und_only = sum(u and not all(c) for c, u in zip(C, und))
        prod = math.prod(pos); ci = wilson(e2e_k, n)
        D[model] = {"per_position": [round(p, 4) for p in pos], "product": round(prod, 4),
                    "e2e": round(e2e_k / n, 4), "e2e_count": e2e_k, "e2e_wilson": ci,
                    "product_inside_ci": ci[0] <= prod <= ci[1],
                    "undecomposed": round(sum(und) / n, 4), "undecomposed_count": sum(und),
                    "undecomposed_wilson": wilson(sum(und), n),
                    "decomposed_only": dec_only, "undecomposed_only": und_only,
                    "mcnemar_p": round(mcnemar_exact(dec_only, und_only), 4)}
    res["depths"][str(depth)] = D
json.dump(res, open("results/h2/n8_depth_chains.json" if args.k == 10 else f"results/h2/n8_depth_chains_k{args.k}.json", "w"), indent=1)

_deck = json.load(open("slides/deck_v2.json")); _ki = _deck["ks"].index(args.k)
ref = {"M": _deck["e2e"]["B_M"][_ki], "I": _deck["e2e"]["B_I"][_ki]}   # two-hop, same k, measured
print(f"\nDEPTH TEST, arm B, k={args.k}, f={args.f}, missing answers {missing}")
for depth, D in res["depths"].items():
    print(f"depth {depth}: n={D['n']}, {D['unique_sub_questions']} unique sub-questions, "
          f"{D['hop_instances_seen_in_2hop_set']}/{D['hop_instances']} hop instances also in the 2-hop set")
    for model in ("M", "I"):
        m = D[model]
        print(f"  model {model}: per position {m['per_position']}, product {m['product']:.4f}, "
              f"end-to-end {m['e2e_count']}/{D['n']} = {m['e2e']:.4f} {m['e2e_wilson']}, "
              f"product inside CI: {m['product_inside_ci']}")
        print(f"           undecomposed {m['undecomposed_count']}/{D['n']} = {m['undecomposed']:.4f}, "
              f"decomposed-only {m['decomposed_only']}, undecomposed-only {m['undecomposed_only']}, "
              f"McNemar p = {m['mcnemar_p']}")
outside = sum(not res["depths"][d][m]["product_inside_ci"] for d in res["depths"] for m in ("M", "I"))
print(f"\nP1 product rule: outside the interval in {outside}/4 cells -> "
      f"{'FALSIFIED' if outside >= 2 else 'HOLDS'}")
e3 = {m: res["depths"]["3"][m]["e2e"] for m in ("M", "I")}; e4 = {m: res["depths"]["4"][m]["e2e"] for m in ("M", "I")}
p2 = all(e3[m] < ref[m] and e4[m] <= e3[m] for m in ("M", "I"))
print(f"P2 depth cost: depth 3 {e3} vs two-hop {ref}; depth 4 {e4} -> {'HOLDS' if p2 else 'FALSIFIED'}")
