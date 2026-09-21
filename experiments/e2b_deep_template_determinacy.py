"""E2b: template determinacy at depth, with the target-index bug fixed.

Supersedes E2's 3-4 hop arm (invalid: scored against hops[1] while asking for
the final step; see RESEARCH_LOG E2-C). Q19/Q20.

ONE-LINE OBJECT CHECK (the rule adopted after E2-C):
    prompt asks for : the relation of the FINAL step, hops[h-1]
    gold field      : naturalize(hops[h-1].question).relation
    same object     : yes, by construction below (final_hop = it.hops[-1])

WHAT DIFFERS BETWEEN ARMS (the rule adopted after E2):
    A  question + inventory
    B  question + inventory + ONE evidence block: the supporting paragraph of
       the hop whose answer the final step refers to (#n in the final triple),
       i.e. the passage that reveals the entity the final step is about.
    Nothing else differs. Same inventory, same schema, same model, same effort.

DESIGN
    Items whose FINAL hop is a relation triple with a #n placeholder and whose
    referenced hop has a supporting paragraph. Inventory = every relation that
    appears as a triple at ANY hop of ANY 2/3/4-hop item, so the option set is
    identical across arms and hop counts and cannot leak the answer.

    The 2-hop arm is re-run through THIS harness as a calibration check: it
    must reproduce E2's valid 2-hop result (acc_A = acc_B ~ 0.95, agree ~ 0.99)
    or the harness is wrong and the 4-hop number is not evidence.

    3-hop has 26 usable items (< n=100 pilot floor) and is NOT run, per E2-C.

n per arm: 2-hop 150 (calibration), 4-hop 111 (all usable; PILOT, < 300).
"""
import argparse
import collections
import concurrent.futures as cf
import json
import math
import os
import re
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

This question takes {n_hops} steps. The FINAL step asks for a relation about an
entity found in an earlier step. You do not know that entity. From the list,
choose the relation the FINAL step asks for.

Relations:
{inventory}"""

PROMPT_B = """A complex question is answered in several steps. Each step asks
for one relation about one entity.

Complex question: {question}

This question takes {n_hops} steps. Evidence retrieved for the step whose
answer the FINAL step is about:
{evidence}

The FINAL step asks for a relation about the entity that evidence identifies.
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
                if done % 50 == 0 or done == len(jobs):
                    print(f"  {desc}: {done}/{len(jobs)}", flush=True)
    return out


def usable(items):
    """Final hop is a triple with a #n reference whose hop has a supporting paragraph."""
    out = []
    for it in items:
        fin = it.hops[-1]
        nz = naturalize(fin.question)
        if not nz.was_triple:
            continue
        refs = [int(m) - 1 for m in re.findall(r"#(\d+)", fin.question)]
        if not refs:
            continue
        ref = max(refs)
        sup = it.supporting_paragraph(ref)
        if sup is None:
            continue
        out.append((it, nz.relation.lower(), ref, sup))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--musique", default="data/musique_ans_v1.0_dev.jsonl")
    ap.add_argument("--model", default="claude-sonnet-5")
    ap.add_argument("--hopcounts", default="2,4")
    ap.add_argument("--cap-per-hopcount", type=int, default=150)
    ap.add_argument("--effort", default="low")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--cap-usd", type=float, default=4.0)
    ap.add_argument("--i-accept-the-cost", action="store_true")
    ap.add_argument("--out", default="runs/e2b")
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()
    set_seed(args.seed)
    hopcounts = [int(x) for x in args.hopcounts.split(",")]

    # Global inventory over every triple relation at any hop of any item.
    inventory = set()
    for hc in (2, 3, 4):
        for it in musique.load(args.musique, n_hops=hc, limit=None):
            for h in it.hops:
                nz = naturalize(h.question)
                if nz.was_triple:
                    inventory.add(nz.relation.lower())
    inv = sorted(inventory)
    inv_text = "\n".join(f"- {r}" for r in inv)
    print(f"relation inventory: {len(inv)} relations (chance = {1/len(inv):.3f})")

    pools = {}
    for hc in hopcounts:
        u = usable(musique.load(args.musique, n_hops=hc, limit=None))
        pools[hc] = u[: args.cap_per_hopcount]
        print(f"  {hc}-hop: {len(u)} usable, running {len(pools[hc])}"
              + ("  [PILOT, n<300]" if len(pools[hc]) < 300 else ""))

    print("\nOBJECT CHECK: prompt asks for FINAL-step relation; gold = hops[-1] relation. Same object.")
    print("ARMS DIFFER IN: presence of one evidence block (referenced hop's supporting paragraph). Nothing else.\n")

    schema = {"type": "object",
              "properties": {"relation": {"type": "string", "enum": inv}},
              "required": ["relation"], "additionalProperties": False}

    jobs = []
    for hc in hopcounts:
        for it, gold, ref, sup in pools[hc]:
            base = {"qid": it.qid, "n_hops": hc, "gold_relation": gold, "ref_hop": ref}
            jobs.append({**base, "cond": "A",
                         "prompt": PROMPT_A.format(question=it.question, n_hops=hc,
                                                   inventory=inv_text)})
            jobs.append({**base, "cond": "B",
                         "prompt": PROMPT_B.format(question=it.question, n_hops=hc,
                                                   evidence=sup.as_chunk(), inventory=inv_text)})

    print(f"{len(jobs)} calls ({len(jobs)//2} items x 2 conditions)")
    est = estimate(args.model, len(jobs), 750, 12, batch=False)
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
        ledger.record(args.model, resp.usage, tag="e2b", batch=False)
        if resp.stop_reason == "refusal":
            return {**{k: v for k, v in j.items() if k != "prompt"}, "picked": None, "refusal": True}
        txt = next((b.text for b in resp.content if b.type == "text"), "{}")
        try:
            picked = json.loads(txt).get("relation")
        except json.JSONDecodeError:
            picked = None
        return {**{k: v for k, v in j.items() if k != "prompt"}, "picked": picked, "refusal": False}

    rows = run_concurrent(do, jobs, args.workers, "E2b")
    os.makedirs(args.out, exist_ok=True)
    write_jsonl(os.path.join(args.out, "rows.jsonl"), [r for r in rows if r])
    ok = [r for r in rows if r and "error" not in r and r.get("picked")]
    print(f"\n{len(ok)}/{len(rows)} calls returned a valid relation")

    by = collections.defaultdict(dict)
    for r in ok:
        by[(r["qid"], r["n_hops"])][r["cond"]] = r

    print(f"\n=== E2b: relation-label agreement, FINAL hop, corrected target ===")
    print(f"  {'hops':>5} {'n':>5} {'acc_A':>16} {'acc_B':>16} {'agree(A,B)':>16} "
          f"{'disagree':>9} {'P(correct|agree)':>17}")
    summary = []
    for hc in hopcounts:
        pairs = [v for k, v in by.items() if k[1] == hc and "A" in v and "B" in v]
        n = len(pairs)
        if not n:
            continue
        a_ok = sum(v["A"]["picked"] == v["A"]["gold_relation"] for v in pairs)
        b_ok = sum(v["B"]["picked"] == v["B"]["gold_relation"] for v in pairs)
        agree = sum(v["A"]["picked"] == v["B"]["picked"] for v in pairs)
        agree_ok = sum(v["A"]["picked"] == v["B"]["picked"] == v["A"]["gold_relation"] for v in pairs)
        la, ua = wilson(a_ok, n); lb, ub = wilson(b_ok, n); lg, ug = wilson(agree, n)
        gold_spread = collections.Counter(v["A"]["gold_relation"] for v in pairs)
        b_spread = collections.Counter(v["B"]["picked"] for v in pairs)
        summary.append({"n_hops": hc, "n": n, "pilot": n < 300,
                        "acc_A": a_ok / n, "acc_A_ci": [la, ua],
                        "acc_B": b_ok / n, "acc_B_ci": [lb, ub],
                        "agree": agree / n, "agree_ci": [lg, ug], "disagree": 1 - agree / n,
                        "p_correct_given_agree": (agree_ok / agree) if agree else float("nan"),
                        "gold_spread": gold_spread.most_common(), "B_spread": b_spread.most_common(8)})
        print(f"  {hc:>5} {n:>5} {a_ok/n:>6.3f} [{la:.2f},{ua:.2f}] {b_ok/n:>6.3f} [{lb:.2f},{ub:.2f}] "
              f"{agree/n:>6.3f} [{lg:.2f},{ug:.2f}] {1-agree/n:>9.3f} "
              f"{(agree_ok/agree if agree else float('nan')):>17.3f}")

    print("\n  validity check per arm: if P(correct|agree) is near chance, the two conditions are")
    print("  agreeing on shared WRONG answers and the agreement number is not evidence (E2's failure).")
    os.makedirs("results/e2b", exist_ok=True)
    json.dump({"config": vars(args), "n_relations": len(inv), "inventory": inv,
               "summary": summary}, open("results/e2b/relation_determinacy_deep.json", "w"), indent=1)
    print("\n=== measured spend ===")
    print(ledger.report())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
