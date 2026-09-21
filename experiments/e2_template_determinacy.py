"""E2 (Tier 0): is the sub-question TEMPLATE determined by the question alone?

Decides the paper's framing per the pre-registration:
  < 5% disagreement  -> "Certify the Bridge, Then Compose" (slot certificate)
  > 20% on 3-4 hop   -> "Certify the Question" (full decomposer certificate)

SUPERSEDES S11, which produced an invalid number twice: condition-A compliance
was 0.56 (the model wrote hop 0 instead of hop 1) and the Jaccard predicate
metric counted verbosity, because condition A writes self-contained questions
restating the chain while B writes terse ones.

THIS DESIGN REMOVES BOTH CONFOUNDS. Instead of comparing generated free text,
both conditions choose a RELATION from a closed inventory via structured output.
MuSiQue writes 29-42% of hop-1 sub-questions as explicit triples ("#1 >>
spouse"), so the gold relation is a label and scoring is exact agreement.

  no verbosity term          the output is one enum value
  no hop-selection ambiguity the prompt asks for the relation of the FINAL step
                             and the inventory contains only hop-1 relations
  no leakage asymmetry       both conditions see the identical inventory

Three numbers per hop count:
  agree(A,B)     do the two conditions pick the same relation
  acc_A          does question-only recover the GOLD relation
  acc_B          does evidence-conditioned recover the GOLD relation
acc_B >> acc_A means evidence carries template information. agree(A,B) high with
acc_A ~ acc_B means the template is question-determined.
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
from btp.data.naturalize import naturalize                       # noqa: E402
from btp.cost import estimate, preflight, Ledger                 # noqa: E402
from btp.io import write_jsonl                                   # noqa: E402

_lock = threading.Lock()

PROMPT_A = """A complex question is answered in several steps. Each step asks
for one relation about one entity.

Complex question: {question}

The FINAL step asks for a relation about an entity found in an earlier step.
You do not know that entity. From the list, choose the relation the FINAL step
asks for.

Relations:
{inventory}"""

PROMPT_B = """A complex question is answered in several steps. Each step asks
for one relation about one entity.

Complex question: {question}

Evidence retrieved for the FIRST step:
{evidence}

The FINAL step asks for a relation about an entity found in an earlier step.
From the list, choose the relation the FINAL step asks for.

Relations:
{inventory}"""


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    hw = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, c - hw), min(1.0, c + hw))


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


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--musique", default="data/musique_ans_v1.0_dev.jsonl")
    ap.add_argument("--model", default="claude-sonnet-5")
    ap.add_argument("--per-hopcount", type=int, default=150)
    ap.add_argument("--hopcounts", default="2,3,4")
    ap.add_argument("--effort", default="low")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--cap-usd", type=float, default=4.0)
    ap.add_argument("--i-accept-the-cost", action="store_true")
    ap.add_argument("--out", default="runs/e2")
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()

    set_seed(args.seed)
    hopcounts = [int(x) for x in args.hopcounts.split(",")]

    # Global relation inventory over ALL triple-form hop-1 sub-questions, so the
    # option set does not vary with hop count and cannot leak the answer.
    inventory = set()
    pools = {}
    for hc in hopcounts:
        items = musique.load(args.musique, n_hops=hc, limit=None)
        trip = [it for it in items
                if len(it.hops) > 1
                and naturalize(it.hops[1].question).was_triple
                and it.supporting_paragraph(0)]
        pools[hc] = trip[: args.per_hopcount]
        for it in trip:
            inventory.add(naturalize(it.hops[1].question).relation.lower())
    inv = sorted(inventory)
    inv_text = "\n".join(f"- {r}" for r in inv)
    print(f"relation inventory: {len(inv)} relations")
    for hc in hopcounts:
        print(f"  {hc}-hop: {len(pools[hc])} items")

    schema = {"type": "object",
              "properties": {"relation": {"type": "string", "enum": inv}},
              "required": ["relation"], "additionalProperties": False}

    jobs = []
    for hc in hopcounts:
        for it in pools[hc]:
            gold = naturalize(it.hops[1].question).relation.lower()
            sup = it.supporting_paragraph(0)
            jobs.append({"qid": it.qid, "n_hops": hc, "cond": "A",
                         "gold_relation": gold,
                         "prompt": PROMPT_A.format(question=it.question,
                                                   inventory=inv_text)})
            jobs.append({"qid": it.qid, "n_hops": hc, "cond": "B",
                         "gold_relation": gold,
                         "prompt": PROMPT_B.format(question=it.question,
                                                   evidence=sup.as_chunk(),
                                                   inventory=inv_text)})

    print(f"\n{len(jobs)} calls ({len(jobs)//2} items x 2 conditions)")
    est = estimate(args.model, len(jobs), 700, 12, batch=False)
    preflight(est, args.cap_usd, override=args.i_accept_the_cost)

    import anthropic
    client = anthropic.Anthropic()
    ledger = Ledger(os.path.join(args.out, "spend.jsonl"))

    def do(j):
        resp = client.messages.create(
            model=args.model, max_tokens=64,
            output_config={"effort": args.effort,
                           "format": {"type": "json_schema", "schema": schema}},
            messages=[{"role": "user", "content": j["prompt"]}])
        ledger.record(args.model, resp.usage, tag="e2", batch=False)
        if resp.stop_reason == "refusal":
            return {**{k: v for k, v in j.items() if k != "prompt"},
                    "picked": None, "refusal": True}
        txt = next((b.text for b in resp.content if b.type == "text"), "{}")
        try:
            picked = json.loads(txt).get("relation")
        except json.JSONDecodeError:
            picked = None
        return {**{k: v for k, v in j.items() if k != "prompt"},
                "picked": picked, "refusal": False}

    rows = run_concurrent(do, jobs, args.workers, "E2")
    write_jsonl(os.path.join(args.out, "rows.jsonl"), [r for r in rows if r])
    ok = [r for r in rows if r and "error" not in r and r.get("picked")]
    print(f"\n{len(ok)}/{len(rows)} calls returned a valid relation")

    by = collections.defaultdict(dict)
    for r in ok:
        by[(r["qid"], r["n_hops"])][r["cond"]] = r

    print(f"\n=== E2: relation-label agreement (n>=100 per cell = above pilot) ===")
    print(f"  {'hops':>5} {'n':>5} {'acc_A':>16} {'acc_B':>16} {'agree(A,B)':>16} "
          f"{'disagree':>10}")
    summary = []
    for hc in hopcounts:
        pairs = [v for k, v in by.items() if k[1] == hc and "A" in v and "B" in v]
        n = len(pairs)
        if not n:
            continue
        a_ok = sum(v["A"]["picked"] == v["A"]["gold_relation"] for v in pairs)
        b_ok = sum(v["B"]["picked"] == v["B"]["gold_relation"] for v in pairs)
        agree = sum(v["A"]["picked"] == v["B"]["picked"] for v in pairs)
        la, ua = wilson(a_ok, n)
        lb, ub = wilson(b_ok, n)
        lg, ug = wilson(agree, n)
        summary.append({"n_hops": hc, "n": n,
                        "acc_A": a_ok / n, "acc_A_ci": [la, ua],
                        "acc_B": b_ok / n, "acc_B_ci": [lb, ub],
                        "agree": agree / n, "agree_ci": [lg, ug],
                        "disagree": 1 - agree / n})
        print(f"  {hc:>5} {n:>5} {a_ok/n:>7.3f} [{la:.2f},{ua:.2f}] "
              f"{b_ok/n:>7.3f} [{lb:.2f},{ub:.2f}] "
              f"{agree/n:>7.3f} [{lg:.2f},{ug:.2f}] {1-agree/n:>10.3f}")

    os.makedirs("results/e2", exist_ok=True)
    json.dump({"config": vars(args), "n_relations": len(inv),
               "inventory": inv, "summary": summary},
              open("results/e2/relation_determinacy.json", "w"), indent=1)

    tot_n = sum(s["n"] for s in summary)
    tot_dis = sum(s["disagree"] * s["n"] for s in summary) / tot_n
    dl, du = wilson(int(round(tot_dis * tot_n)), tot_n)
    deep = [s for s in summary if s["n_hops"] >= 3]
    deep_dis = (sum(s["disagree"] * s["n"] for s in deep) /
                sum(s["n"] for s in deep)) if deep else float("nan")

    print(f"\n=== PRE-REGISTERED DECISION ===")
    print(f"  overall disagreement : {tot_dis:.3f}  [{dl:.3f}, {du:.3f}]  n={tot_n}")
    print(f"  3-4 hop disagreement : {deep_dis:.3f}")
    if tot_dis < 0.05:
        print("\n  < 5%: template is QUESTION-DETERMINED.")
        print("  -> paper is 'Certify the Bridge, Then Compose'. C3 is honestly a")
        print("     slot certificate plus the composition result. Do not claim a")
        print("     new intermediate-artifact object.")
    elif deep_dis > 0.20:
        print("\n  > 20% on 3-4 hop: evidence carries template information there.")
        print("  -> paper is 'Certify the Question'. Evaluate where the rate is")
        print("     highest, and report 2-hop separately since it is lower.")
    else:
        print("\n  5-20%: mostly question-determined, no clean split.")
        print("  -> take the safer framing ('Certify the Bridge, Then Compose')")
        print("     and report the evidence channel as a secondary subsection.")

    print("\n  interpretation guide:")
    print("   acc_B >> acc_A  -> evidence carries template information")
    print("   acc_A ~ acc_B and agree high -> question-determined")
    print("\n=== measured spend ===")
    print(ledger.report())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
