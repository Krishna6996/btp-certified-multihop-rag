"""EA0: the abstention gate, run through the Claude API, no retriever required.

WHY THIS CAN RUN TODAY. MuSiQue ships exactly 20 candidate paragraphs per item,
of which exactly 2 are supporting. So the 20 paragraphs ARE the retrieved set:
isolation at omega=1 gives 20 groups with the supporting evidence guaranteed
present. No embedder, no FAISS, no reranker, no local GPU. It also removes
retrieval as a confound: if groups cannot answer even when the supporting
paragraph is definitely in the pool, the gate is red for a real reason.

WHAT IT MEASURES, three things, all of which gate the project:

  G1 ANSWER-SIDE ABSTENTION. Can an isolated group answer a single-hop
     sub-question? ICML 2026 reports per-passage isolation on HotpotQA yields
     "always 'I don't know'". If that reproduces, no certificate can ever fire.

  G2 DECOMPOSITION-SIDE SKIP. Can a group holding ONE passage produce a usable
     next sub-question? This is the thesis's asymmetry claim tested directly:
     answering 2 hops needs 2 passages, but writing hop 2's question needs only
     the bridge entity, which lives in one passage.

  G3 FORMAT CONFOUND. 37.8% of gold sub-questions are relation triples
     ('Green >> performer'). Run raw and naturalised forms on the same items and
     compare abstention. If the gap is large, question format is a confound and
     every later number must control for it.

It also measures the thing the budget plan is least sure about: actual output
tokens per call, including any thinking tokens.

Nothing is printed as a result except the gate verdicts. Per-call rows go to
JSONL; spend goes to the ledger.
"""
import argparse
import concurrent.futures as cf
import os
import sys
import threading

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from btp.seed import set_seed, SEED                             # noqa: E402
from btp.data import musique                                    # noqa: E402
from btp.data.naturalize import naturalize                      # noqa: E402
from btp.decompose.canonical import canonicalize, is_comparison_question  # noqa: E402
from btp.defenses.robustrag import ISOLATED_PROMPT              # noqa: E402
from btp.decompose.grouped import DECOMPOSE_PROMPT, SKIP        # noqa: E402
from btp.metrics.qa import is_abstention, exact_match, normalize_answer  # noqa: E402
from btp.cost import estimate, preflight, Ledger                # noqa: E402
from btp.io import write_jsonl                                  # noqa: E402

_lock = threading.Lock()


def run_concurrent(fn, jobs, workers: int, desc: str):
    """Map fn over jobs with a thread pool, printing coarse progress."""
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
                if done % 25 == 0 or done == len(jobs):
                    print(f"  {desc}: {done}/{len(jobs)}", flush=True)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--musique", default="data/musique_ans_v1.0_dev.jsonl")
    ap.add_argument("--model", default="claude-sonnet-5")
    ap.add_argument("--n", type=int, default=5, help="items; 60-80 calls each")
    ap.add_argument("--effort", default="low")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--cap-usd", type=float, default=2.0)
    ap.add_argument("--i-accept-the-cost", action="store_true")
    ap.add_argument("--skip-raw-form", action="store_true",
                    help="skip G3, the raw-vs-naturalised comparison")
    ap.add_argument("--out", default="runs/ea0")
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()

    set_seed(args.seed)

    items = [it for it in musique.load(args.musique, n_hops=2, limit=None)
             if not is_comparison_question(it.question)][: args.n]
    if not items:
        print("FATAL: no eligible 2-hop bridge items")
        return 2

    # Build the job list up front so cost is known before anything is spent.
    ans_jobs, dec_jobs, raw_jobs = [], [], []
    for it in items:
        paras = [p.as_chunk() for p in it.paragraphs]
        gold0 = it.hops[0].answer
        for h in it.hops:
            nat = naturalize(h.question)
            sub_q = musique.resolve_placeholders(nat.text, [gold0])
            sup = it.supporting_paragraph(h.index)
            sup_chunk = sup.as_chunk() if sup else None
            for gi, para in enumerate(paras):
                ans_jobs.append({
                    "qid": it.qid, "hop": h.index, "group": gi,
                    "sub_question": sub_q, "gold": h.answer,
                    "passage": para, "is_support": para == sup_chunk,
                    "was_triple": nat.was_triple, "form": "naturalized",
                })
            if nat.was_triple and not args.skip_raw_form:
                raw_q = musique.resolve_placeholders(h.question, [gold0])
                for gi, para in enumerate(paras):
                    raw_jobs.append({
                        "qid": it.qid, "hop": h.index, "group": gi,
                        "sub_question": raw_q, "gold": h.answer,
                        "passage": para, "is_support": para == sup_chunk,
                        "was_triple": True, "form": "raw_triple",
                    })
        # G2: decomposition probe for hop 1, conditioned on hop-0 evidence
        for gi, para in enumerate(paras):
            dec_jobs.append({
                "qid": it.qid, "hop": 1, "group": gi,
                "question": it.question, "passage": para,
                "gold_slot": gold0,
                "is_support": para == (it.supporting_paragraph(0).as_chunk()
                                       if it.supporting_paragraph(0) else None),
            })

    n_calls = len(ans_jobs) + len(dec_jobs) + len(raw_jobs)
    print(f"{len(items)} items -> {n_calls} calls "
          f"({len(ans_jobs)} answer, {len(dec_jobs)} decompose, "
          f"{len(raw_jobs)} raw-form)")
    est = estimate(args.model, n_calls, 260, 30, batch=False)
    preflight(est, args.cap_usd, override=args.i_accept_the_cost)

    from btp.models.anthropic_backbone import AnthropicBackbone
    ledger = Ledger(os.path.join(args.out, "spend.jsonl"))
    llm = AnthropicBackbone(model=args.model, effort=args.effort,
                            max_new_tokens=64, ledger=ledger, tag="ea0")

    def do_answer(j):
        txt = llm.generate(ISOLATED_PROMPT.format(passage=j["passage"],
                                                  question=j["sub_question"]))[0]
        return {**{k: v for k, v in j.items() if k != "passage"},
                "answer": txt, "abstained": is_abstention(txt),
                "em_vs_gold": exact_match(txt, j["gold"])}

    def do_decompose(j):
        txt = llm.generate(DECOMPOSE_PROMPT.format(question=j["question"],
                                                   evidence=j["passage"]))[0]
        skipped = (not txt) or normalize_answer(txt) == normalize_answer(SKIP)
        canon = canonicalize(txt, gold_slot=j["gold_slot"])
        return {**{k: v for k, v in j.items() if k != "passage"},
                "sub_question": txt, "skipped": skipped,
                "slot": canon.slot, "slot_verdict": canon.slot_verdict.value,
                "parse_ok": canon.parse_ok}

    print("\nrunning answer-side (G1)...")
    ans_rows = run_concurrent(do_answer, ans_jobs, args.workers, "G1")
    print("running decomposition-side (G2)...")
    dec_rows = run_concurrent(do_decompose, dec_jobs, args.workers, "G2")
    raw_rows = []
    if raw_jobs:
        print("running raw-form control (G3)...")
        raw_rows = run_concurrent(do_answer, raw_jobs, args.workers, "G3")

    write_jsonl(os.path.join(args.out, "answers.jsonl"), ans_rows)
    write_jsonl(os.path.join(args.out, "decompositions.jsonl"), dec_rows)
    if raw_rows:
        write_jsonl(os.path.join(args.out, "answers_raw_form.jsonl"), raw_rows)

    ok = lambda rs: [r for r in rs if r and "error" not in r]   # noqa: E731
    a, d, rw = ok(ans_rows), ok(dec_rows), ok(raw_rows)
    errs = (len(ans_rows) - len(a)) + (len(dec_rows) - len(d)) + (len(raw_rows) - len(rw))

    print(f"\nwrote {len(a)+len(d)+len(rw)} rows to {args.out}/"
          + (f"  ({errs} calls errored)" if errs else ""))

    # --------------------------- G1 ---------------------------
    print("\n=== G1  answer-side abstention ===")
    if a:
        print(f"group abstention rate          : {sum(r['abstained'] for r in a)/len(a):.3f}")
        live_by_hop = {}
        for r in a:
            k = (r["qid"], r["hop"])
            live_by_hop[k] = live_by_hop.get(k, 0) + (0 if r["abstained"] else 1)
        zero = sum(1 for v in live_by_hop.values() if v == 0)
        print(f"hops with ZERO live groups     : {zero}/{len(live_by_hop)}")
        print(f"median live groups per hop     : "
              f"{sorted(live_by_hop.values())[len(live_by_hop)//2]} of 20")
        sup = [r for r in a if r["is_support"]]
        non = [r for r in a if not r["is_support"]]
        if sup:
            print(f"GOLD-support groups: abstain {sum(r['abstained'] for r in sup)/len(sup):.3f}, "
                  f"EM {sum(r['em_vs_gold'] for r in sup)/len(sup):.3f}")
        if non:
            print(f"distractor groups  : abstain {sum(r['abstained'] for r in non)/len(non):.3f}, "
                  f"EM {sum(r['em_vs_gold'] for r in non)/len(non):.3f}")
            print("  (distractors SHOULD mostly abstain; that is isolation working)")

    # --------------------------- G2 ---------------------------
    print("\n=== G2  decomposition-side skip ===")
    if d:
        print(f"group SKIP rate                : {sum(r['skipped'] for r in d)/len(d):.3f}")
        live = [r for r in d if not r["skipped"]]
        print(f"non-skipping groups            : {len(live)}/{len(d)}")
        if live:
            vd = {}
            for r in live:
                vd[r["slot_verdict"]] = vd.get(r["slot_verdict"], 0) + 1
            print(f"slot verdicts among those      : {vd}")
        sup = [r for r in d if r["is_support"]]
        if sup:
            print(f"hop-0 GOLD-support groups      : skip "
                  f"{sum(r['skipped'] for r in sup)/len(sup):.3f}, "
                  f"gold slot "
                  f"{sum(r['slot_verdict']=='gold' for r in sup)/len(sup):.3f}")

    # --------------------------- G3 ---------------------------
    if rw:
        nat_triple = [r for r in a if r["was_triple"]]
        print("\n=== G3  question-format confound ===")
        if nat_triple:
            print(f"same items, naturalised form   : abstain "
                  f"{sum(r['abstained'] for r in nat_triple)/len(nat_triple):.3f}, "
                  f"EM {sum(r['em_vs_gold'] for r in nat_triple)/len(nat_triple):.3f}")
        print(f"same items, raw triple form    : abstain "
              f"{sum(r['abstained'] for r in rw)/len(rw):.3f}, "
              f"EM {sum(r['em_vs_gold'] for r in rw)/len(rw):.3f}")
        print("  (a large gap means question format is a confound and must be")
        print("   controlled in every later experiment)")

    # ------------------------ cost truth ----------------------
    print("\n=== measured spend ===")
    print(ledger.report())
    import json
    with open(os.path.join(args.out, "spend.jsonl")) as f:
        rows = [json.loads(l) for l in f if l.strip()]
    if rows:
        print(f"\nactual tokens/call: "
              f"{sum(r['input_tokens'] for r in rows)/len(rows):.0f} in, "
              f"{sum(r['output_tokens'] for r in rows)/len(rows):.0f} out")
        print("Feed the output figure back into experiments/budget_plan.py; it is")
        print("the least certain input in the whole budget.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
