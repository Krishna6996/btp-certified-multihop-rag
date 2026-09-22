"""H2: retrieved redundancy r on a real dense index, per hop, three ways.

THE MEASUREMENT THAT DECIDES THE PAPER (pre-registration E1 / H0 / H1).

For every gold sub-question of MuSiQue 2-hop bridge items, retrieve top-K from
the index and count, at each k in --ks, how many retrieved passages support the
gold answer. Three counts, deliberately independent of each other:

  r_string   normalised gold answer (or alias) occurs in the passage text.
             Cheap, crude, retriever-independent.
  r_judge    an LLM judge, structured true/false, asked whether the passage on
             its own states the answer. INDEPENDENT of the certifier's
             extraction prompt. This is the r_ret the pre-registration's H0
             requires ("never computed from the certifier's own votes").
  r_extract  the certifier's own votes: the isolated-generation prompt run on
             each passage, answer matched to gold with aliases. n1 and n2 come
             from here, and so do the certificates.

Plus the corpus oracle (--oracle): a grep over the whole TSV for passages that
co-mention the query's subject and the gold answer. That is corpus redundancy
R; r <= min(R, k) always, and the pre-registration requires R to predict
certifiability WORSE than r_judge, or the "retrieved, not corpus" claim is
withdrawn.

Hop 0's answer is the BRIDGE entity; hop 1's is the FINAL answer. H1 (the
asymmetry) is the ratio of certifiable fractions hop0 / hop1, paired by item,
bootstrap CI. H0 is the AUROC of eta * r_judge against the offline certificate
computed from r_extract, with eta fixed from S5 (0.74 to 0.78 across tiers).

Everything is written per (item, hop, rank) so any aggregate is recomputable.
Runs without the API (--no-llm) to check plumbing on a smoke index.
"""
import argparse
import collections
import concurrent.futures as cf
import json
import math
import os
import random
import subprocess
import sys
import tempfile
import threading
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from btp.seed import set_seed, SEED                              # noqa: E402
from btp.data import musique                                     # noqa: E402
from btp.data.musique import resolve_placeholders                # noqa: E402
from btp.decompose.canonical import is_comparison_question       # noqa: E402
from btp.defenses.robustrag import ISOLATED_PROMPT               # noqa: E402
from btp.metrics.qa import is_abstention, normalize_answer       # noqa: E402
from btp.theory.runtime import (certificate_from_labels, plurality,  # noqa: E402
                                offline_certified, ABSTAIN)
from btp.cost import estimate, preflight, Ledger                 # noqa: E402
from btp.io import write_jsonl                                   # noqa: E402

_lock = threading.Lock()

JUDGE_PROMPT = """Question: {question}
Proposed answer: {answer}

Passage:
{passage}

Does this passage, BY ITSELF, state or directly imply that the proposed answer
is the answer to the question? Say true only if the passage itself contains that
information. Do not use outside knowledge."""

JUDGE_SCHEMA = {"type": "object", "properties": {"supports": {"type": "boolean"}},
                "required": ["supports"], "additionalProperties": False}


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    hw = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, c - hw), min(1.0, c + hw))


def auroc(scores, labels):
    """Mann-Whitney AUROC; ties count half. None if one class is empty."""
    pos = [s for s, l in zip(scores, labels) if l]
    neg = [s for s, l in zip(scores, labels) if not l]
    if not pos or not neg:
        return None
    wins = 0.0
    for p in pos:
        for n in neg:
            wins += 1.0 if p > n else (0.5 if p == n else 0.0)
    return wins / (len(pos) * len(neg))


def matches(pred, golds):
    if pred is None:
        return False
    p = normalize_answer(pred)
    if not p:
        return False
    return any(g and (g in p or p in g) for g in golds)


def run_concurrent(fn, jobs, workers, desc):
    out = [None] * len(jobs)
    done = 0
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(fn, j): i for i, j in enumerate(jobs)}
        for fut in cf.as_completed(futs):
            i = futs[fut]
            try:
                out[i] = fut.result()
            except Exception as e:                       # noqa: BLE001
                out[i] = {"error": f"{type(e).__name__}: {e}"}
            with _lock:
                done += 1
                if done % 200 == 0 or done == len(jobs):
                    print(f"  {desc}: {done}/{len(jobs)}", flush=True)
    return out


def oracle_counts(tsv, queries):
    """R: passages in the whole corpus co-mentioning subject and gold answer.
    One grep pass for all gold strings, then a Python filter per query."""
    pats = sorted({g for q in queries for g in q["gold_raw"] if len(g) >= 3})
    with tempfile.NamedTemporaryFile("w", delete=False, suffix=".txt") as fh:
        fh.write("\n".join(pats) + "\n")
        pat_path = fh.name
    print(f"  oracle: grep -F -i over {tsv} for {len(pats)} answer strings", flush=True)
    if tsv.endswith(".gz"):
        proc = subprocess.run(f"gzip -dc {tsv} | grep -F -i -f {pat_path}", shell=True,
                              capture_output=True, text=True, errors="replace")
    else:
        proc = subprocess.run(["grep", "-F", "-i", "-f", pat_path, tsv],
                              capture_output=True, text=True, errors="replace")
    os.unlink(pat_path)
    lines = [l.lower() for l in proc.stdout.splitlines()]
    print(f"  oracle: {len(lines):,} candidate lines", flush=True)
    R = {}
    for q in queries:
        subj = q["subject"].lower()
        golds = [g.lower() for g in q["gold_raw"] if len(g) >= 3]
        R[q["key"]] = sum(1 for l in lines if subj in l and any(g in l for g in golds))
    return R


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", default=None,
                    help="H1 output dir, or a .tsv path when --retriever bm25")
    ap.add_argument("--from-rows", default=None,
                    help="skip retrieval; load hits from a previous run's rows.jsonl "
                         "(for clusters whose GPU nodes have no outbound network)")
    ap.add_argument("--retriever", default="dense", choices=["dense", "bm25", "fts5"],
                    help="bm25 builds BM25 over the TSV in-process (small corpora only); "
                         "fts5 uses a SQLite FTS5 BM25 index from scripts/build_fts5_wiki.py")
    ap.add_argument("--musique", default="data/musique_ans_v1.0_dev.jsonl")
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--ks", default="5,10,20,50,100")
    ap.add_argument("--k-llm", type=int, default=20, help="passages per query sent to judge/extractor")
    ap.add_argument("--fs", default="1,2")
    ap.add_argument("--eta", type=float, default=0.76, help="extraction efficiency from S5, for H0")
    ap.add_argument("--model", default="claude-sonnet-5",
                    help="the CERTIFIER/extractor: runs ISOLATED_PROMPT, produces r_extract")
    ap.add_argument("--judge-model", default="claude-opus-5",
                    help="the JUDGE: runs JUDGE_PROMPT, produces r_judge. Pre-registration "
                         "requires r_ret never come from the certifier's own votes; using a "
                         "DIFFERENT model as well as a different prompt also removes correlated "
                         "errors between the two measurements.")
    ap.add_argument("--effort", default="low")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--no-llm", action="store_true")
    ap.add_argument("--oracle", action="store_true", help="grep the whole TSV for corpus redundancy R")
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--cap-usd", type=float, default=15.0)
    ap.add_argument("--i-accept-the-cost", action="store_true")
    ap.add_argument("--out", default="runs/h2")
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()
    set_seed(args.seed)
    ks = sorted(int(x) for x in args.ks.split(","))
    fs = [int(x) for x in args.fs.split(",")]
    K = max(ks)
    os.makedirs(args.out, exist_ok=True)

    from btp.retrieval.dense_index import DenseIndex, BM25TSVIndex, FTS5Index, Hit

    items = [it for it in musique.load(args.musique, n_hops=2, limit=None)
             if not is_comparison_question(it.question)
             and it.supporting_paragraph(0) and it.supporting_paragraph(1)]
    items = items[: args.n]
    print(f"{len(items)} 2-hop bridge items" + ("  [PILOT, n<300]" if len(items) < 300 else ""))

    queries = []
    for it in items:
        sq0 = it.hops[0].question
        sq1 = resolve_placeholders(it.hops[1].question, [it.hops[0].answer])
        queries.append({"key": f"{it.qid}|0", "qid": it.qid, "hop": 0, "sub_q": sq0,
                        "gold_raw": [it.hops[0].answer],
                        "gold": [normalize_answer(it.hops[0].answer)],
                        "subject": it.supporting_paragraph(0).title})
        queries.append({"key": f"{it.qid}|1", "qid": it.qid, "hop": 1, "sub_q": sq1,
                        "gold_raw": [it.hops[1].answer] + list(it.aliases),
                        "gold": [normalize_answer(a) for a in [it.hops[1].answer] + list(it.aliases)],
                        "subject": it.hops[0].answer})

    # ---- retrieval, or reload from a previous run ----
    if args.from_rows:
        prev = {r["key"]: r for r in (json.loads(l) for l in open(args.from_rows))}
        manifest = json.load(open(os.path.join(os.path.dirname(args.from_rows), "index_manifest.json")))
        print(f"loading hits from {args.from_rows} ({len(prev)} queries)")
        queries = [q for q in queries if q["key"] in prev]
        for q in queries:
            q["hits"] = [Hit(p["row"], p["score"], p["pid"], p["title"], p["text"])
                         for p in prev[q["key"]]["passages"]][:K]
        class _M:                                   # minimal stand-in for the index
            pass
        index = _M()
        index.manifest = manifest
    else:
        if args.retriever == "bm25":
            index = BM25TSVIndex(args.index)
        elif args.retriever == "fts5":
            index = FTS5Index(args.index)
        else:
            index = DenseIndex(args.index, device=args.device)
        print(f"index: {index.manifest['n_passages']:,} passages, encoder={index.manifest['encoder']}, "
              f"kind={index.manifest['index_kind']}, "
              f"recall_check={index.manifest['recall_check']['recall_at_k']:.3f}")
        ckpt_path = os.path.join(args.out, "hits_ckpt.jsonl")
        done = {}
        if os.path.exists(ckpt_path):
            with open(ckpt_path) as fh:
                for line in fh:
                    if not line.strip():
                        continue
                    rec = json.loads(line)
                    done[rec["key"]] = rec
        print(f"retrieving top-{K} for {len(queries)} sub-questions "
              f"({len(done)} already checkpointed)", flush=True)
        t_retrieve = time.time()
        n_done = 0
        with open(ckpt_path, "a") as ckpt:
            for q in queries:
                if q["key"] in done:
                    q["hits"] = [Hit(p["row"], p["score"], p["pid"], p["title"], p["text"])
                                 for p in done[q["key"]]["passages"]][:K]
                else:
                    q["hits"] = index.search([q["sub_q"]], K)[0]
                    ckpt.write(json.dumps({
                        "key": q["key"],
                        "passages": [{"row": h.row, "score": h.score, "pid": h.pid,
                                      "title": h.title, "text": h.text} for h in q["hits"]],
                    }) + "\n")
                    ckpt.flush()
                n_done += 1
                if n_done % 25 == 0 or n_done == len(queries):
                    print(f"  retrieved {n_done}/{len(queries)} "
                          f"in {time.time() - t_retrieve:.0f}s", flush=True)
    for q in queries:
        q["string_hit"] = [any(g in normalize_answer(x.title + " " + x.text) for g in q["gold"])
                           for x in q["hits"]]
    json.dump(index.manifest, open(os.path.join(args.out, "index_manifest.json"), "w"), indent=1, default=str)

    # ---- oracle R ----
    R = oracle_counts(index.manifest["tsv"], queries) if args.oracle else {}
    if args.from_rows and not args.oracle:
        for q in queries:
            R[q["key"]] = prev[q["key"]].get("R_oracle")

    # ---- LLM judge + extraction on top-k_llm ----
    judge = {}
    extract = {}
    if not args.no_llm:
        import anthropic
        client = anthropic.Anthropic()
        ledger = Ledger(os.path.join(args.out, "spend.jsonl"))
        # Haiku 4.5 rejects `effort` (400); S5 found this. Applied per role because
        # judge and certifier may be different models.
        def _extra(model):
            return {} if "haiku" in model else {"output_config": {"effort": args.effort}}
        extra_ex = _extra(args.model)
        extra_ju = _extra(args.judge_model)
        jobs = []
        for q in queries:
            for rank, h in enumerate(q["hits"][: args.k_llm]):
                jobs.append({"key": q["key"], "rank": rank, "kind": "judge",
                             "prompt": JUDGE_PROMPT.format(question=q["sub_q"], answer=q["gold_raw"][0],
                                                           passage=h.chunk())})
                jobs.append({"key": q["key"], "rank": rank, "kind": "extract",
                             "prompt": ISOLATED_PROMPT.format(passage=h.chunk(), question=q["sub_q"])})
        n_judge = sum(1 for j in jobs if j["kind"] == "judge")
        n_ext = len(jobs) - n_judge
        est_ju = estimate(args.judge_model, n_judge, 320, 10, batch=False)
        est_ex = estimate(args.model, n_ext, 320, 10, batch=False)
        print(f"judge  ({args.judge_model}):")
        print(est_ju.pretty())
        print(f"certifier ({args.model}):")
        print(est_ex.pretty())
        combined = est_ju
        combined.total_usd = est_ju.total_usd + est_ex.total_usd
        combined.input_usd = est_ju.input_usd + est_ex.input_usd
        combined.output_usd = est_ju.output_usd + est_ex.output_usd
        combined.n_calls = len(jobs)
        combined.model = f"{args.judge_model} + {args.model}"
        preflight(combined, args.cap_usd, override=args.i_accept_the_cost)

        def do(j):
            if j["kind"] == "judge":
                fmt = {"format": {"type": "json_schema", "schema": JUDGE_SCHEMA}}
                oc = {"output_config": {**extra_ju.get("output_config", {}), **fmt}}
                resp = client.messages.create(model=args.judge_model, max_tokens=32, **oc,
                                              messages=[{"role": "user", "content": j["prompt"]}])
                ledger.record(args.judge_model, resp.usage, tag="h2_judge", batch=False)
                txt = next((b.text for b in resp.content if b.type == "text"), "{}")
                try:
                    val = bool(json.loads(txt).get("supports", False))
                except json.JSONDecodeError:
                    val = False
                return {"key": j["key"], "rank": j["rank"], "kind": "judge", "supports": val}
            resp = client.messages.create(model=args.model, max_tokens=64, **extra_ex,
                                          messages=[{"role": "user", "content": j["prompt"]}])
            ledger.record(args.model, resp.usage, tag="h2_extract", batch=False)
            txt = "" if resp.stop_reason == "refusal" else \
                next((b.text for b in resp.content if b.type == "text"), "")
            txt = txt.strip()
            return {"key": j["key"], "rank": j["rank"], "kind": "extract",
                    "answer": txt, "abstained": is_abstention(txt) or not txt}

        res = run_concurrent(do, jobs, args.workers, "H2 llm")
        for r in res:
            if not r or "error" in r:
                continue
            (judge if r["kind"] == "judge" else extract)[(r["key"], r["rank"])] = r
        print(ledger.report())

    # ---- per-query rows and per-k counts ----
    rows, summary_rows = [], []
    for q in queries:
        golds = q["gold"]
        per_rank = []
        for rank, h in enumerate(q["hits"]):
            j = judge.get((q["key"], rank))
            e = extract.get((q["key"], rank))
            lab = None
            if e is not None:
                lab = ABSTAIN if e["abstained"] else ("GOLD" if matches(e["answer"], golds)
                                                     else normalize_answer(e["answer"]))
            per_rank.append({"rank": rank, "row": h.row, "pid": h.pid, "title": h.title,
                             "text": h.text, "score": h.score, "string_hit": q["string_hit"][rank],
                             "judge": None if j is None else j["supports"],
                             "extract_answer": None if e is None else e["answer"],
                             "extract_label": lab})
        rows.append({"key": q["key"], "qid": q["qid"], "hop": q["hop"], "sub_q": q["sub_q"],
                     "gold": q["gold_raw"], "subject": q["subject"], "R_oracle": R.get(q["key"]),
                     "passages": per_rank})

        srow = {"key": q["key"], "qid": q["qid"], "hop": q["hop"], "R_oracle": R.get(q["key"])}
        for k in ks:
            srow[f"r_string@{k}"] = sum(p["string_hit"] for p in per_rank[:k])
            # Judge and extractor only ran on the top k_llm, so r_judge@k for
            # k > k_llm is a TRUNCATION, not a measurement. Leave it unset so it
            # cannot be read as a saturating curve.
            if judge and k <= args.k_llm:
                srow[f"r_judge@{k}"] = sum(bool(p["judge"]) for p in per_rank[:k])
            if extract and k <= args.k_llm:
                labs = [p["extract_label"] for p in per_rank[:k]]
                srow[f"r_extract@{k}"] = sum(1 for l in labs if l == "GOLD")
                c = collections.Counter(l for l in labs if l is not ABSTAIN)
                n1 = c.get("GOLD", 0)
                n2 = max((v for l, v in c.items() if l != "GOLD"), default=0)
                srow[f"n1@{k}"], srow[f"n2@{k}"] = n1, n2
                win = plurality(labs)
                srow[f"plurality_gold@{k}"] = (win == "GOLD")
                for f in fs:
                    srow[f"offline_cert_f{f}@{k}"] = (win is not None and offline_certified(labs, win, f, "M"))
                    srow[f"offline_cert_gold_f{f}@{k}"] = offline_certified(labs, "GOLD", f, "M")
        summary_rows.append(srow)

    write_jsonl(os.path.join(args.out, "rows.jsonl"), rows)
    write_jsonl(os.path.join(args.out, "summary_rows.jsonl"), summary_rows)

    # ---- aggregate ----
    def agg(hop, col):
        vals = [s[col] for s in summary_rows if s["hop"] == hop and col in s]
        return vals

    out = {"config": vars(args), "n_items": len(items), "index": index.manifest, "per_hop": {}}
    print(f"\n=== H2: retrieved redundancy by hop (hop 0 = bridge entity, hop 1 = final answer) ===")
    for hop in (0, 1):
        out["per_hop"][hop] = {}
        print(f"\n  hop {hop}")
        print(f"  {'k':>4} | {'mean r_string':>13} {'frac>=3':>8} | {'mean r_judge':>12} {'frac>=3':>8} | "
              f"{'mean r_extract':>14} {'frac>=3':>8} | " + " ".join(f"{'cert f='+str(f):>9}" for f in fs))
        for k in ks:
            rs = agg(hop, f"r_string@{k}")
            rj = agg(hop, f"r_judge@{k}")
            re_ = agg(hop, f"r_extract@{k}")
            cert = {f: agg(hop, f"offline_cert_gold_f{f}@{k}") for f in fs}
            rec = {"k": k, "n": len(rs),
                   "r_string_mean": sum(rs) / len(rs), "r_string_frac_ge3": sum(x >= 3 for x in rs) / len(rs)}
            line = f"  {k:>4} | {rec['r_string_mean']:>13.2f} {rec['r_string_frac_ge3']:>8.2f} | "
            if rj:
                rec.update({"r_judge_mean": sum(rj) / len(rj), "r_judge_frac_ge3": sum(x >= 3 for x in rj) / len(rj)})
                line += f"{rec['r_judge_mean']:>12.2f} {rec['r_judge_frac_ge3']:>8.2f} | "
            else:
                line += f"{'-':>12} {'-':>8} | "
            if re_:
                rec.update({"r_extract_mean": sum(re_) / len(re_), "r_extract_frac_ge3": sum(x >= 3 for x in re_) / len(re_)})
                line += f"{rec['r_extract_mean']:>14.2f} {rec['r_extract_frac_ge3']:>8.2f} | "
                for f in fs:
                    c = cert[f]
                    rec[f"offline_cert_gold_f{f}"] = sum(c) / len(c)
                    rec[f"offline_cert_gold_f{f}_ci"] = list(wilson(sum(c), len(c)))
                    line += f"{sum(c)/len(c):>9.2f}"
            else:
                line += f"{'-':>14} {'-':>8} | " + " ".join(f"{'-':>9}" for _ in fs)
            print(line)
            out["per_hop"][hop][k] = rec

    # ---- H1: asymmetry, paired bootstrap on the certifiable fraction at f=1, k=k_llm ----
    if extract:
        k = min(args.k_llm, max(ks))
        by_item = collections.defaultdict(dict)
        for s in summary_rows:
            by_item[s["qid"]][s["hop"]] = s.get(f"offline_cert_gold_f1@{k}", False)
        pairs = [(v[0], v[1]) for v in by_item.values() if 0 in v and 1 in v]
        rng = random.Random(args.seed)
        ratios = []
        for _ in range(2000):
            smp = [pairs[rng.randrange(len(pairs))] for _ in pairs]
            a = sum(x for x, _ in smp)
            b = sum(y for _, y in smp)
            ratios.append((a + 0.5) / (b + 0.5))
        ratios.sort()
        h1 = {"k": k, "n_pairs": len(pairs),
              "bridge_cert_frac": sum(x for x, _ in pairs) / len(pairs),
              "final_cert_frac": sum(y for _, y in pairs) / len(pairs),
              "ratio_bootstrap_ci95": [ratios[int(0.025 * len(ratios))], ratios[int(0.975 * len(ratios))]]}
        out["H1_asymmetry"] = h1
        print(f"\n=== H1 asymmetry at f=1, k={k}: bridge {h1['bridge_cert_frac']:.3f} vs final "
              f"{h1['final_cert_frac']:.3f}; ratio CI95 {h1['ratio_bootstrap_ci95'][0]:.2f}..{h1['ratio_bootstrap_ci95'][1]:.2f} "
              f"(pre-reg: CONFIRMED if >= 1.5 with CI excluding 1) ===")

        # ---- H0: does eta*r_judge predict the offline certificate? R must do worse. ----
        labels = [s[f"offline_cert_gold_f1@{k}"] for s in summary_rows]
        h0 = {}
        if judge:
            h0["auroc_eta_r_judge"] = auroc([args.eta * s[f"r_judge@{k}"] for s in summary_rows], labels)
            h0["n_with_R_oracle"] = sum(1 for s in summary_rows if s.get("R_oracle") is not None)
        h0["auroc_r_string"] = auroc([s[f"r_string@{k}"] for s in summary_rows], labels)
        if R:
            _nR = sum(1 for s_ in summary_rows if s_.get("R_oracle") is not None)
            if _nR == 0:
                h0["auroc_R_oracle"] = None
                h0["auroc_R_oracle_note"] = ("R was NOT measured (no --oracle); a constant "
                    "scores 0.5 by convention, which must NOT be read as R predicting worse")
            else:
               h0["auroc_R_oracle"] = auroc([s["R_oracle"] or 0 for s in summary_rows], labels)
        out["H0_prediction"] = h0
        print(f"\n=== H0 predictors of offline certification (f=1, k={k}): {h0} ===")
        print("  pre-reg: CONFIRMED at AUROC >= 0.90 for eta*r_judge; FALSIFIED < 0.75; R must be worse.")

    os.makedirs("results/h2", exist_ok=True)
    json.dump(out, open(os.path.join("results/h2", os.path.basename(args.out.rstrip('/')) + ".json"), "w"),
              indent=1, default=str)
    print(f"\nwrote results/h2/{os.path.basename(args.out.rstrip('/'))}.json and {args.out}/rows.jsonl")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
