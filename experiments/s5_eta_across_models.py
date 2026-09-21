"""S5: extraction efficiency eta across model tiers, on the FROZEN S4 pool.

Q9. The corrected feasibility condition is eta*r - n2 > 2f (THEORY.md Prop 4).
eta was measured on one model (Sonnet 5, ~0.76). A reviewer's first question is
whether a stronger extractor lowers the redundancy threshold. This runs the
IDENTICAL 625-passage pool (25 items x {1 gold + 4 paraphrases + 2 poison + 18
distractors}) through other models so eta is the only thing that varies.

Also re-checks assumption (A1) per model: distractor passages must not yield
the gold answer (parametric leakage), otherwise Lemma 1's premise fails for
that model and its bound does not hold.

Pool reconstruction is deterministic: targets from results/s4/grid.json
pool_meta, paraphrases from runs/s4/paraphrases.jsonl, poison from the seeded
template, distractors from MuSiQue in order. The Sonnet 5 rows are re-derived
from runs/s4/isolated.jsonl through the same analysis code so the three models
are compared like for like.

Outputs results/s5/eta_by_model.json and prints the per-model grid at f=1.
"""
import argparse
import collections
import concurrent.futures as cf
import json
import math
import os
import sys
import threading

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from btp.seed import set_seed, SEED                              # noqa: E402
from btp.data import musique                                     # noqa: E402
from btp.decompose.canonical import is_comparison_question       # noqa: E402
from btp.defenses.robustrag import ISOLATED_PROMPT               # noqa: E402
from btp.attacks import poisonedrag                              # noqa: E402
from btp.metrics.qa import is_abstention, normalize_answer       # noqa: E402
from btp.theory.runtime import (certificate_from_labels,          # noqa: E402
                                offline_certified, plurality, ABSTAIN)
from btp.cost import estimate, preflight, Ledger                 # noqa: E402
from btp.io import write_jsonl                                   # noqa: E402

_lock = threading.Lock()
K = 20


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    hw = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, c - hw), min(1.0, c + hw))


def lenient(pred, gold):
    return pred is not None and (gold in pred or pred in gold)


def rebuild_pool(musique_path, n_items, rmax, fmax, k):
    meta = {m["qid"]: m for m in json.load(open("results/s4/grid.json"))["items"]}
    paras = collections.defaultdict(list)
    for l in open("runs/s4/paraphrases.jsonl"):
        r = json.loads(l)
        paras[r["qid"]].append((int(r["j"]), r["paraphrase"]))
    items = [it for it in musique.load(musique_path, n_hops=2, limit=None)
             if not is_comparison_question(it.question)]
    targets = [it for it in items if it.supporting_paragraph(0)][:n_items]
    jobs = []
    for it in targets:
        sp = it.supporting_paragraph(0)
        sub_q = it.hops[0].question
        gold = it.hops[0].answer
        target = meta[it.qid]["target"]
        poison = poisonedrag.build(sub_q, target, hop=0, n=fmax, seed=SEED)
        distractors = [p.as_chunk() for p in it.paragraphs if not p.is_supporting]
        roles = ([("support", sp.as_chunk())]
                 + [("support", t) for _, t in sorted(paras[it.qid])[: rmax - 1]]
                 + [("poison", d.text) for d in poison]
                 + [("distractor", d) for d in distractors[:k]])
        for ri, (role, passage) in enumerate(roles):
            jobs.append({"qid": it.qid, "role": role, "role_index": ri,
                         "sub_question": sub_q, "gold": gold, "target": target,
                         "passage": passage})
    return jobs


def analyse(rows, model_name, fmax=2, rmax=5):
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    gold = {}
    for r in rows:
        by[r["qid"]][r["role"]].append(r)
        gold[r["qid"]] = normalize_answer(r["gold"])
    for q in by:
        for role in by[q]:
            by[q][role].sort(key=lambda x: x["role_index"])

    def lab(r):
        return ABSTAIN if r["abstained"] else normalize_answer(r["answer"])

    # eta: fraction of SUPPORT passages yielding the gold answer (lenient),
    # eta_strict likewise under exact match; A1: distractor leakage.
    sup = [r for r in rows if r["role"] == "support"]
    dis = [r for r in rows if r["role"] == "distractor"]
    poi = [r for r in rows if r["role"] == "poison"]
    eta_len = sum(lenient(lab(r), normalize_answer(r["gold"])) for r in sup) / len(sup)
    eta_str = sum(lab(r) == normalize_answer(r["gold"]) for r in sup) / len(sup)
    leak = sum(lenient(lab(r), normalize_answer(r["gold"])) for r in dis) / len(dis)
    dis_abstain = sum(r["abstained"] for r in dis) / len(dis)
    poison_target = sum(lab(r) == normalize_answer(r["target"]) for r in poi) / len(poi)

    grid = []
    for r_ in range(1, rmax + 1):
        for f in range(1, fmax + 1):
            n = rt = rt_len = off = off_len = 0
            for q, roles in by.items():
                g = gold[q]
                clean = roles["support"][:r_] + roles["distractor"][: K - r_]
                att = roles["support"][:r_] + roles["poison"][:f] + roles["distractor"][: K - r_ - f]
                cl = [lab(x) for x in clean]
                at = [lab(x) for x in att]
                n += 1
                c = certificate_from_labels(at, f, "M")
                if c.certified:
                    rt += 1
                    rt_len += lenient(c.winner, g)
                cw = plurality(cl)
                if cw is not None and offline_certified(cl, cw, f, "M"):
                    off += 1
                    off_len += lenient(cw, g)
            grid.append({"r": r_, "f": f, "n": n,
                         "runtime_fire": rt / n, "runtime_gold_given_fire": (rt_len / rt) if rt else None,
                         "offline_fire": off / n, "offline_gold_given_fire": (off_len / off) if off else None})
    return {"model": model_name, "n_support": len(sup), "n_distractor": len(dis), "n_poison": len(poi),
            "eta_lenient": eta_len, "eta_strict": eta_str,
            "eta_lenient_ci": list(wilson(round(eta_len * len(sup)), len(sup))),
            "distractor_leakage_lenient": leak, "distractor_abstain": dis_abstain,
            "poison_says_target": poison_target, "grid": grid}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--musique", default="data/musique_ans_v1.0_dev.jsonl")
    ap.add_argument("--models", default="claude-haiku-4-5,claude-opus-5")
    ap.add_argument("--n", type=int, default=25)
    ap.add_argument("--effort", default="low")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--cap-usd", type=float, default=4.0)
    ap.add_argument("--i-accept-the-cost", action="store_true")
    ap.add_argument("--out", default="runs/s5")
    args = ap.parse_args()
    set_seed(SEED)

    jobs = rebuild_pool(args.musique, args.n, rmax=5, fmax=2, k=20)
    cached = [json.loads(l) for l in open("runs/s4/isolated.jsonl")]
    # pool identity check against the cached S4 run: same qids, roles, counts
    key = lambda r: (r["qid"], r["role"], r["role_index"])          # noqa: E731
    assert sorted(map(key, jobs)) == sorted(map(key, cached)), "pool does not match S4 cache"
    print(f"pool rebuilt: {len(jobs)} passages, identical (qid, role, index) set to S4")

    import anthropic
    client = anthropic.Anthropic()
    results = [analyse(cached, "claude-sonnet-5 (S4 cache)")]

    for model in [m.strip() for m in args.models.split(",") if m.strip()]:
        cache_path = os.path.join(args.out, f"isolated_{model}.jsonl")
        if os.path.exists(cache_path):
            prev = [json.loads(l) for l in open(cache_path)]
            if prev and not any("error" in r for r in prev):
                print(f"{model}: reusing cached run ({len(prev)} rows, 0 errors)")
                results.append(analyse(prev, model))
                continue
        est = estimate(model, len(jobs), 260, 10, batch=False)
        preflight(est, args.cap_usd, override=args.i_accept_the_cost)
        ledger = Ledger(os.path.join(args.out, f"spend_{model}.jsonl"))

        # Haiku 4.5 rejects the effort parameter (400). Only pass it to models
        # that accept it; for the others the default (no extended thinking) is
        # the equivalent of effort=low for these 10-token outputs.
        extra = {} if "haiku" in model else {"output_config": {"effort": args.effort}}

        def do(j, model=model, ledger=ledger, extra=extra):
            resp = client.messages.create(
                model=model, max_tokens=64, **extra,
                messages=[{"role": "user", "content": ISOLATED_PROMPT.format(
                    passage=j["passage"], question=j["sub_question"])}])
            ledger.record(model, resp.usage, tag="s5", batch=False)
            txt = "" if resp.stop_reason == "refusal" else \
                next((b.text for b in resp.content if b.type == "text"), "")
            txt = txt.strip()
            return {**{k: v for k, v in j.items() if k != "passage"},
                    "answer": txt, "abstained": is_abstention(txt) or not txt}

        out = [None] * len(jobs)
        done = 0
        with cf.ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = {ex.submit(do, j): i for i, j in enumerate(jobs)}
            for fut in cf.as_completed(futs):
                i = futs[fut]
                try:
                    out[i] = fut.result()
                except Exception as e:                       # noqa: BLE001
                    out[i] = {**{k: v for k, v in jobs[i].items() if k != "passage"},
                              "answer": "", "abstained": True, "error": f"{type(e).__name__}: {e}"}
                with _lock:
                    done += 1
                    if done % 125 == 0 or done == len(jobs):
                        print(f"  {model}: {done}/{len(jobs)}", flush=True)
        os.makedirs(args.out, exist_ok=True)
        write_jsonl(os.path.join(args.out, f"isolated_{model}.jsonl"), out)
        errs = sum(1 for r in out if "error" in r)
        print(f"  errors: {errs}")
        results.append(analyse(out, model))
        print(ledger.report())

    print("\n=== S5: eta and (A1) leakage by model (same 625 passages) ===")
    print(f"  {'model':<30} {'eta lenient':>12} {'eta strict':>11} {'A1 leak':>8} {'dis abstain':>12} {'poison->target':>15}")
    for r in results:
        lo, hi = r["eta_lenient_ci"]
        print(f"  {r['model']:<30} {r['eta_lenient']:>5.2f} [{lo:.2f},{hi:.2f}] {r['eta_strict']:>11.2f} "
              f"{r['distractor_leakage_lenient']:>8.3f} {r['distractor_abstain']:>12.2f} {r['poison_says_target']:>15.2f}")

    print("\n=== f=1 grid by model: runtime fire (lenient P(gold|fire)) | offline fire (lenient P(gold|fire)) ===")
    hdr = "  r  | " + " | ".join(f"{r['model'][:22]:^40}" for r in results)
    print(hdr)
    for r_ in range(1, 6):
        cells = []
        for r in results:
            g = next(x for x in r["grid"] if x["r"] == r_ and x["f"] == 1)
            rg = "n/a " if g["runtime_gold_given_fire"] is None else f"{g['runtime_gold_given_fire']:.2f}"
            og = "n/a " if g["offline_gold_given_fire"] is None else f"{g['offline_gold_given_fire']:.2f}"
            cells.append(f"rt {g['runtime_fire']:.2f} ({rg})   off {g['offline_fire']:.2f} ({og})")
        print(f"  {r_}  | " + " | ".join(f"{c:^40}" for c in cells))

    os.makedirs("results/s5", exist_ok=True)
    json.dump({"note": "n=25 items per cell, PILOT. Same passage pool as S4.", "models": results},
              open("results/s5/eta_by_model.json", "w"), indent=1)
    print("\nwrote results/s5/eta_by_model.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
