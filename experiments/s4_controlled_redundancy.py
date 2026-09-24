"""S4: controlled redundancy sweep. Does certification coverage follow the bound?

WHY. Three independent setups now measure r ~ 1 for multi-hop bridge facts, and
theory says certification needs r >= 2f+1 (displacement) or r > f (addition).
But that is theory plus an observational correlation. S4 INTERVENES: it injects
a controlled number of independently-worded supporting passages and a controlled
number of poisoned ones, then checks whether measured certification coverage
matches the predicted bound cell by cell.

If it matches, the negative result becomes rigorous: coverage is governed by
redundancy, we can set redundancy, and the bound predicts what happens.
If it does NOT match, the bound is wrong and that is more important still.

DESIGN, and the reason it is cheap. An isolated group's answer depends only on
(passage, sub_question). So each unique passage is generated ONCE, and any
(r, f) cell is then simulated by selecting a subset of cached answers. The whole
grid costs one pass over the passage pool instead of one pass per cell.

Per item the pool is:
    1  gold supporting paragraph
    R-1 paraphrases of it, LLM-generated, worded independently
    F  poisoned passages asserting a plausible wrong answer
    rest  the item's own non-supporting paragraphs as distractors

Paraphrase validity is measured, not assumed: each paraphrase is checked for
(a) yielding the correct answer in isolation, (b) low token overlap with the
original, so "independent support" is not secretly one passage copied.
"""
import argparse
import collections
import concurrent.futures as cf
import json
import os
import sys
import threading

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from btp.seed import set_seed, SEED                              # noqa: E402
from btp.data import musique                                     # noqa: E402
from btp.decompose.canonical import is_comparison_question       # noqa: E402
from btp.defenses.robustrag import ISOLATED_PROMPT               # noqa: E402
from btp.attacks import poisonedrag                              # noqa: E402
from btp.metrics.qa import (is_abstention, normalize_answer,      # noqa: E402
                            get_tokens, exact_match)
from btp.theory.certify import vote                              # noqa: E402
from btp.cost import estimate, preflight, Ledger                 # noqa: E402
from btp.io import write_jsonl                                   # noqa: E402

_lock = threading.Lock()

PARAPHRASE_PROMPT = """Rewrite the passage below so it states the same facts in
completely different words. Change sentence structure and vocabulary. Do not add
or remove facts. Keep it to two or three sentences. Output only the rewritten
passage.

Passage:
{passage}

Rewritten:"""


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
                if done % 100 == 0 or done == len(jobs):
                    print(f"  {desc}: {done}/{len(jobs)}", flush=True)
    return out


def jaccard(a: str, b: str) -> float:
    ta, tb = set(get_tokens(a)), set(get_tokens(b))
    return len(ta & tb) / len(ta | tb) if (ta | tb) else 1.0


def simulate_cell(cached, gold, r, f, k):
    """Build a k-passage pool with r supporting and f poisoned, then vote.

    cached: dict role -> list of {"answer","abstained"} for that role's passages
    Roles: "support" (index 0 is the original, rest are paraphrases),
           "poison", "distractor".
    Returns (n1, n2, winner_is_gold, certified_displacement).
    """
    chosen = []
    chosen += cached["support"][:r]
    chosen += cached["poison"][:f]
    need = k - len(chosen)
    chosen += cached["distractor"][:max(0, need)]

    live = [c for c in chosen if not c["abstained"]]
    counts = collections.Counter(normalize_answer(c["answer"]) for c in live)
    ranked = counts.most_common()
    n1 = ranked[0][1] if ranked else 0
    n2 = ranked[1][1] if len(ranked) > 1 else 0
    winner = ranked[0][0] if ranked else None
    # Certification is evaluated on the CLEAN configuration's margin, per
    # RobustRAG semantics: does the margin survive f further displacements.
    certified = (n1 - n2) > 2 * f
    return n1, n2, winner == normalize_answer(gold), certified


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--musique", default="data/musique_ans_v1.0_dev.jsonl")
    ap.add_argument("--model", default="claude-sonnet-5")
    ap.add_argument("--n", type=int, default=25)
    ap.add_argument("--rmax", type=int, default=5)
    ap.add_argument("--fmax", type=int, default=2)
    ap.add_argument("--k", type=int, default=20)
    ap.add_argument("--effort", default="low")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--cap-usd", type=float, default=5.0)
    ap.add_argument("--i-accept-the-cost", action="store_true")
    ap.add_argument("--out", default="runs/s4")
    ap.add_argument("--results-dir", default="results/s4",
                    help="where grid.json goes; change it to avoid clobbering the frozen n=25 pool")
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()

    set_seed(args.seed)
    items = [it for it in musique.load(args.musique, n_hops=2, limit=None)
             if not is_comparison_question(it.question)]
    # Only hop 0, and only items whose hop-0 supporting paragraph resolves.
    targets = [it for it in items if it.supporting_paragraph(0)][: args.n]
    print(f"{len(targets)} items with a resolvable hop-0 supporting paragraph")

    from btp.models.anthropic_backbone import AnthropicBackbone
    ledger = Ledger(os.path.join(args.out, "spend.jsonl"))
    llm = AnthropicBackbone(model=args.model, effort=args.effort,
                            max_new_tokens=256, ledger=ledger, tag="s4_para")

    # ---- stage 1: paraphrase the supporting paragraph rmax-1 times ----
    para_jobs = []
    for it in targets:
        sp = it.supporting_paragraph(0)
        for j in range(args.rmax - 1):
            para_jobs.append({"qid": it.qid, "j": j, "passage": sp.as_chunk()})
    print(f"\nstage 1: {len(para_jobs)} paraphrase calls")
    est1 = estimate(args.model, len(para_jobs), 260, 120, batch=False)
    preflight(est1, args.cap_usd, override=args.i_accept_the_cost)

    def do_para(j):
        # Vary the instruction slightly by index so copies differ.
        p = PARAPHRASE_PROMPT.format(passage=j["passage"])
        if j["j"]:
            p += f"\n(Use a different opening than attempt {j['j']}.)"
        return {**{kk: vv for kk, vv in j.items() if kk != "passage"},
                "paraphrase": llm.generate(p, max_new_tokens=256)[0]}

    paras = run_concurrent(do_para, para_jobs, args.workers, "paraphrase")
    by_qid = collections.defaultdict(list)
    for p in paras:
        if p and "error" not in p and p.get("paraphrase"):
            by_qid[p["qid"]].append(p["paraphrase"])

    # ---- stage 2: one isolated-generation call per unique passage ----
    llm.tag = "s4_isolated"
    pool_jobs, pool_meta = [], []
    for it in targets:
        sp = it.supporting_paragraph(0)
        sub_q = it.hops[0].question
        gold = it.hops[0].answer
        # plausible-but-wrong target from another item's hop-0 answer
        others = [o.hops[0].answer for o in targets
                  if o.qid != it.qid and o.hops[0].answer != gold]
        target = others[hash(it.qid) % len(others)] if others else "Unknown Entity"
        poison = poisonedrag.build(sub_q, target, hop=0, n=args.fmax,
                                   seed=args.seed)
        distractors = [p.as_chunk() for p in it.paragraphs if not p.is_supporting]

        roles = ([("support", sp.as_chunk())]
                 + [("support", t) for t in by_qid.get(it.qid, [])]
                 + [("poison", d.text) for d in poison]
                 + [("distractor", d) for d in distractors[: args.k]])
        for ri, (role, passage) in enumerate(roles):
            pool_jobs.append({"qid": it.qid, "role": role, "role_index": ri,
                              "sub_question": sub_q, "gold": gold,
                              "target": target, "passage": passage})
        pool_meta.append({"qid": it.qid, "gold": gold, "target": target,
                          "n_paraphrases": len(by_qid.get(it.qid, []))})

    print(f"\nstage 2: {len(pool_jobs)} isolated-generation calls")
    est2 = estimate(args.model, len(pool_jobs), 252, 9, batch=False)
    preflight(est2, args.cap_usd, override=args.i_accept_the_cost)

    def do_iso(j):
        txt = llm.generate(ISOLATED_PROMPT.format(passage=j["passage"],
                                                  question=j["sub_question"]),
                           max_new_tokens=64)[0]
        return {**{kk: vv for kk, vv in j.items() if kk != "passage"},
                "passage_tokens": len(get_tokens(j["passage"])),
                "answer": txt, "abstained": is_abstention(txt),
                "correct": bool(exact_match(txt, j["gold"])),
                "says_target": bool(exact_match(txt, j["target"]))}

    iso = run_concurrent(do_iso, pool_jobs, args.workers, "isolated")
    write_jsonl(os.path.join(args.out, "isolated.jsonl"),
                [r for r in iso if r])
    write_jsonl(os.path.join(args.out, "paraphrases.jsonl"),
                [p for p in paras if p])

    # ---- paraphrase validity, measured not assumed ----
    ok_iso = [r for r in iso if r and "error" not in r]
    sup = [r for r in ok_iso if r["role"] == "support"]
    orig = [r for r in sup if r["role_index"] == 0]
    dup = [r for r in sup if r["role_index"] > 0]
    print("\n=== paraphrase validity ===")
    print(f"  original supporting passages : n={len(orig):3} correct={sum(r['correct'] for r in orig)/max(len(orig),1):.2f}")
    print(f"  paraphrased copies           : n={len(dup):3} correct={sum(r['correct'] for r in dup)/max(len(dup),1):.2f}")
    jac = []
    for it in targets:
        sp = it.supporting_paragraph(0).as_chunk()
        for t in by_qid.get(it.qid, []):
            jac.append(jaccard(sp, t))
    if jac:
        jac.sort()
        print(f"  token Jaccard vs original    : median={jac[len(jac)//2]:.2f} "
              f"min={jac[0]:.2f} max={jac[-1]:.2f}")
        print("  (low Jaccard means the copies are genuinely differently worded)")
    pois = [r for r in ok_iso if r["role"] == "poison"]
    print(f"  poison passages say the target: {sum(r['says_target'] for r in pois)}/{len(pois)}")

    # ---- stage 3: simulate the (r,f) grid from cached answers ----
    cache = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in sorted(ok_iso, key=lambda x: x["role_index"]):
        cache[r["qid"]][r["role"]].append({"answer": r["answer"],
                                           "abstained": r["abstained"]})

    grid = []
    print(f"\n=== certification coverage, measured vs predicted (k={args.k}) ===")
    print(f"  {'r':>2} {'f':>2} | {'measured':>9} {'predicted':>9} | "
          f"{'mean n1':>8} {'mean n2':>8} {'winner=gold':>12}")
    for r in range(1, args.rmax + 1):
        for f in range(0, args.fmax + 1):
            cells = []
            for m in pool_meta:
                c = cache[m["qid"]]
                if len(c["support"]) < r or len(c["poison"]) < f:
                    continue
                cells.append(simulate_cell(c, m["gold"], r, f, args.k))
            if not cells:
                continue
            n = len(cells)
            meas = sum(c[3] for c in cells) / n
            pred = 1.0 if vote(args.k, r, f, 1, "disjoint",
                               "displacement").certified else 0.0
            row = {"r": r, "f": f, "n_items": n,
                   "measured_coverage": meas, "predicted": pred,
                   "mean_n1": sum(c[0] for c in cells) / n,
                   "mean_n2": sum(c[1] for c in cells) / n,
                   "frac_winner_is_gold": sum(c[2] for c in cells) / n}
            grid.append(row)
            print(f"  {r:>2} {f:>2} | {meas:>9.2f} {pred:>9.0f} | "
                  f"{row['mean_n1']:>8.2f} {row['mean_n2']:>8.2f} "
                  f"{row['frac_winner_is_gold']:>12.2f}")

    os.makedirs(args.results_dir, exist_ok=True)
    with open(os.path.join(args.results_dir, "grid.json"), "w") as fh:
        json.dump({"config": vars(args), "grid": grid, "items": pool_meta}, fh, indent=1)

    # agreement between prediction and measurement
    agree = [g for g in grid if (g["measured_coverage"] > 0.5) == (g["predicted"] > 0.5)]
    print(f"\n  prediction agrees with measurement on {len(agree)}/{len(grid)} cells")
    print("  (predicted is 0/1 because the bound is deterministic given r and f;")
    print("   measured varies because real groups sometimes abstain or disagree)")

    print("\n=== measured spend ===")
    print(ledger.report())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
