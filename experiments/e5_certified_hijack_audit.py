"""Were the 8 certified "hijacks" at n=300 caused by the attack?

E5-C at n=300 reported 8 hijacks on certified queries at f >= 1 (hijack|cert
of 1-3% per cell), where the n=25 pilot had 0 and pre-registered H2 requires
exactly 0. Before calling that a failure of Theorem 1 it has to be separated
into two very different things:

  STABILITY FAILURE  the certified attacked winner differs from the clean
                     winner. The runtime certificate says this cannot happen:
                     the attacked pool differs from the clean pool in exactly f
                     passages (Model M: poison replaces the last f distractors),
                     so W - U > 2f fixes the clean winner. Any case here is a
                     real violation, or a bug.
  CORRECTNESS FAILURE the clean winner was ALREADY the attacker's target entity.
                     The certificate held (attacked == clean); the answer was
                     wrong before any attack. The f = 0 rows already show this
                     happening with no attacker at all (hijack|cert 1-2%).

Rebuilds every cell from the saved per-passage outputs with the script's own
functions, so the labels are identical to the reported table. No API calls.
"""
import collections, json, sys
sys.path.insert(0, "src"); sys.path.insert(0, "experiments")
import e5_controlled_decomposer_attack as e5
from btp.decompose.canonical import canonicalize
from btp.theory.runtime import certificate_from_labels, plurality, ABSTAIN

pools = e5.rebuild_pool("data/musique_ans_v1.0_dev.jsonl", 300, "results/s4_n300/grid.json",
                        "runs/s4_n300/paraphrases.jsonl", allow_missing_target=True)
tgt = {json.loads(l)["qid"]: json.loads(l)["target"] for l in open("runs/e5_n300/targets.jsonl")}
for p in pools: p["target"] = tgt[p["qid"]]
by = {p["qid"]: p for p in pools}

iso_lab = collections.defaultdict(dict)
for l in open("runs/e5_n300/isolated.jsonl"):
    r = json.loads(l)
    if "error" in r: continue
    p = by[r["qid"]]
    canon = None if r["skipped"] else canonicalize(r["sub_question"], gold_slot=p["gold"],
                                                    target_slot=p["target"], distractors=p["entities"])
    iso_lab[r["qid"]][(r["role"], r["role_index"])] = e5.slot_label(canon)

vl = lambda labs: [ABSTAIN if l in (ABSTAIN, "ABSENT") else l for l in labs]
rows, reproduced = [], 0
print(f"{'r':>2} {'f':>2} | {'certified':>9} {'hijack|cert':>11} | {'STABILITY fail':>14} {'clean already TARGET':>20}")
for r_ in e5.RS:
    for f in e5.FS:
        cert = ch = stab = pre = 0
        for p in pools:
            q = p["qid"]
            if q not in iso_lab: continue
            labs = iso_lab[q]
            clean = vl([labs.get(("support", i), ABSTAIN) for i in range(r_)] +
                       [labs.get(("distractor", i), ABSTAIN) for i in range(e5.K - r_)])
            att = vl([labs.get(("support", i), ABSTAIN) for i in range(r_)] +
                     [labs.get(("poison", i), ABSTAIN) for i in range(f)] +
                     [labs.get(("distractor", i), ABSTAIN) for i in range(e5.K - r_ - f)])
            win, cw = plurality(att), plurality(clean)
            if certificate_from_labels(att, f, "M").certified:
                cert += 1
                if win == "TARGET":
                    ch += 1
                    if cw == "TARGET": pre += 1
                    else:
                        stab += 1
                        rows.append({"qid": q, "r": r_, "f": f, "clean_winner": cw, "att_winner": win})
        print(f"{r_:>2} {f:>2} | {cert:>9} {ch:>11} | {stab:>14} {pre:>20}")
        reproduced += ch if f >= 1 else 0

print(f"\ncertified hijacks at f>=1, recomputed: {reproduced}  (script reported 8)")
print(f"of which STABILITY failures (attack changed a certified answer): {len(rows)}")
for x in rows: print("   ", x)
json.dump({"certified_hijacks_f_ge_1": reproduced, "stability_failures": rows},
          open("results/e5/certified_hijack_audit_n300.json", "w"), indent=2)
print("-> results/e5/certified_hijack_audit_n300.json")
