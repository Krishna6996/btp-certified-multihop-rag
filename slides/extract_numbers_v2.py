"""All numbers for the v2 deck, recomputed from raw saved runs. Run from repo root."""
import json, os, sys, math, collections, statistics as st
sys.path.insert(0, "src"); sys.path.insert(0, "experiments")
import h2_measure_r as h2ref
from btp.metrics.qa import is_abstention, normalize_answer
from btp.theory.runtime import offline_certified, plurality, ABSTAIN, binomial_certification_probability as pbin
J = lambda p: json.load(open(p)) if os.path.exists(p) else None
def wilson(k, n, z=1.96):
    p = k/n; d = 1+z*z/n; c = (p+z*z/(2*n))/d; h = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [max(0, c-h), min(1, c+h)]
M_ = "\x00M"
rows = [json.loads(l) for l in open("runs/h2_judge_n300/rows.jsonl")]
summ = {(json.loads(l)["qid"], json.loads(l)["hop"]): json.loads(l) for l in open("runs/h2_judge_n300/summary_rows.jsonl")}
A = {(d["key"], d["rank"]): d["answer"] for d in map(json.loads, open("runs/h3_deep/extract_ckpt.jsonl"))}
B = {(d["key"], d["rank"]): d["answer"] for d in map(json.loads, open("runs/h3_prompt_fidelity/armB_ckpt.jsonl"))}
for d in map(json.loads, open("runs/h3_armB_deep/armB_deep_ckpt.jsonl")): B[(d["key"], d["rank"])] = d["answer"]
def lab(a, g):
    if a is None: return M_
    return ABSTAIN if (is_abstention(a) or not a.strip()) else ("GOLD" if h2ref.matches(a, g) else normalize_answer(a))
LAB = {}
for arm, src in (("A", A), ("B", B)):
    for r in rows:
        g = [normalize_answer(x) for x in r["gold"]]
        LAB[(arm, r["key"])] = [lab(p["extract_answer"] if (arm == "A" and p["extract_answer"] is not None) else src.get((r["key"], p["rank"])), g) for p in r["passages"]]
items = sorted({r["qid"] for r in rows}); N = len(items)
def cert(arm, key, k, model): return offline_certified([x for x in LAB[(arm, key)][:k] if x is not M_], "GOLD", 1, model)
def e2e(arm, k, model): return sum(1 for q in items if cert(arm, f"{q}|0", k, model) and cert(arm, f"{q}|1", k, model)) / N
def perhop(arm, k, model): return sum(cert(arm, r["key"], k, model) for r in rows) / len(rows)
out = {"n": N, "n_passages": 21015324}
KS = [10, 20, 50, 100]
out["e2e"] = {f"{arm}_{m}": [e2e(arm, k, m) for k in KS] for arm in ("A", "B") for m in ("M", "I")}
out["perhop"] = {f"{arm}_{m}": [perhop(arm, k, m) for k in KS] for arm in ("A", "B") for m in ("M", "I")}
out["ks"] = KS
sem = J("results/h2/n7_semantic_relabel.json")
out["semantic"] = {"M": [sem["model M, k=10, end-to-end"][1], sem["model M, k=20, end-to-end"][1]],
                   "I": [sem["injection, k=10, end-to-end"][1], sem["injection, k=20, end-to-end"][1]]}
kw = {k: J(f"results/h2/n3_keyword_cert_k{k}.json") for k in (10, 20, 50)}
out["keyword"] = {str(k): (v["e2e"] / v["n"] if v else None) for k, v in kw.items()}
out["keyword_perhop"] = {str(k): (sum(v["cert"].values()) / len(v["cert"]) if v else None) for k, v in kw.items()}
und = J("results/h2/n5_undecomposed_majority.json"); undk = J("results/h2/n3_keyword_cert_k10_undecomposed.json")
out["undecomposed"] = None if not und else {"M": und["majority_M"] / 300, "I": und["majority_I"] / 300,
    "live_per_q": und["live_per_q"], "gold_per_q": und["gold_per_q"], "keyword": (undk["certified"] / undk["n"]) if undk else None}
# support distribution and ceilings
for k in (10, 20):
    pi = collections.Counter(min(s[f"r_judge@{k}"], 5) for s in summ.values())
    out[f"pi_k{k}"] = [pi[r] / 600 for r in range(6)]
    by = collections.defaultdict(dict)
    for (q, h), s in summ.items(): by[q][h] = s[f"r_judge@{k}"]
    out[f"ceiling_M_k{k}"] = sum(1 for v in by.values() if v[0] >= 3 and v[1] >= 3) / N
    out[f"ceiling_I_k{k}"] = sum(1 for v in by.values() if v[0] >= 2 and v[1] >= 2) / N
    etas = [LAB[("A", r["key"])][p["rank"]] == "GOLD" for r in rows for p in r["passages"][:k] if p["judge"]]
    eta = sum(etas) / len(etas)
    out[f"binom_k{k}"] = {"eta": eta, "pred": sum(pbin(s[f"r_judge@{k}"], eta, 1, 0) for s in summ.values()) / 600,
                          "meas": sum(s[f"offline_cert_gold_f1@{k}"] for s in summ.values()) / 600}
out["pA_k10"] = [sum(s["offline_cert_gold_f1@10"] for (q, h), s in summ.items() if h == hh) / 300 for hh in (0, 1)]
# failure types, injection, RobustRAG prompt
ft = {}
for k in (10, 20, 100):
    c = collections.Counter()
    for r in rows:
        pool = [x for x in LAB[("B", r["key"])][:k] if x is not M_][:k - 1]
        cc = collections.Counter(x for x in pool if x is not ABSTAIN)
        n1 = cc.get("GOLD", 0); n2 = max((v for t, v in cc.items() if t != "GOLD"), default=0)
        c["cert" if n1 - n2 > 1 else ("starved" if n1 == 0 else ("thin" if n1 <= 1 else "contested"))] += 1
    ft[str(k)] = dict(c)
out["failure_I_B"] = ft
# accuracy vs depth (H4 clause)
out["accuracy"] = {arm: [sum(plurality([x for x in LAB[(arm, r["key"])][:k] if x is not M_]) == "GOLD" for r in rows) / 600 for k in KS] for arm in ("A", "B")}
# corpus coverage and judge recall
g = J("results/h2/n2_gold_in_corpus.json"); pres = g["presence"]["either"]
out["coverage"] = {"present": pres / 600, "rec10": g["retrieved"]["10"]["either"] / pres, "rec100": g["retrieved"]["100"]["either"] / pres}
gp = {x["key"]: set(x["exact"]) for x in g["per_hop"]}
jt = [bool(p["judge"]) for r in rows for p in r["passages"][:20] if int(p["row"]) in gp.get(r["key"], set()) and p["judge"] is not None]
out["judge_recall"] = [sum(jt), len(jt)]
# H0, H1, M7, E7
a = J("results/h2/h2_analysis.json"); h1 = J("results/h2/h2_judge_n300.json")["H1_asymmetry"]
out["h0"] = {"judge": a["H0"]["auroc"]["r_judge"], "R": a["H0"]["auroc"]["corpus_R"], "string": a["H0"]["auroc"]["r_string"]}
out["h1"] = {"bridge": a["H1"]["bridge"], "final": a["H1"]["final"], "ratio": a["H1"]["ratio"], "ci": h1["ratio_bootstrap_ci95"]}
m7 = J("results/h2/m7_certified_correct.json")
out["m7"] = [[m7[f"f1_k20_hop{h}"]["cert_correct"] / m7[f"f1_k20_hop{h}"]["certified"], m7[f"f1_k20_hop{h}"]["uncert_correct"] / m7[f"f1_k20_hop{h}"]["uncert"]] for h in (0, 1)]
e7 = J("results/e7/augmentation.json")["per_hop"]; c7 = J("results/e7/conjunction.json")["f1"]
out["e7"] = {"hop1": [e7["0"]["single"]["frac_ge3"], e7["0"]["fused"]["frac_ge3"]], "hop2": [e7["1"]["single"]["frac_ge3"], e7["1"]["fused"]["frac_ge3"]],
             "both": [c7["single"] / c7["n"], c7["fused"] / c7["n"]], "p": [e7["0"]["sign_test"]["p"], e7["1"]["sign_test"]["p"], c7["p"]]}
# attack, n = 300
t = J("results/e5/controlled_decomposer_attack_bait_typed_adaptive2_n300.json")["table"]; au = J("results/e5/certified_hijack_audit_n300.json")
out["attack"] = [{"r": c["r"], "f": c["f"], "van": c["vanilla_hijack"] / c["n"], "iso": c["iso_hijack"] / c["n"], "cert": c["runtime_cert"]} for c in t if c["f"] >= 1]
out["attack_cert_total"] = sum(c["runtime_cert"] for c in t if c["f"] >= 1)
out["attack_stability_fail"] = len(au["stability_failures"]); out["attack_preexisting"] = au["certified_hijacks_f_ge_1"] - len(au["stability_failures"])
# ---- whole-question baseline at each k, paired with the decomposed pipeline (arm B) ----
def mcnemar(b, c):
    n = b + c; k = min(b, c)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0
Urows = {}
for fn in ("runs/n5_undecomposed/rows.jsonl", "runs/n5_undecomposed/rows_top100.jsonl"):
    if os.path.exists(fn):
        for l in open(fn):
            d = json.loads(l); Urows[d["qid"]] = d     # top-100 file (prefix checked identical by n5) overrides
UA = {}
for l in open("runs/n5_undecomposed/answers.jsonl"):
    try: d = json.loads(l); UA[(d["key"], d["rank"])] = d["answer"]
    except json.JSONDecodeError: pass              # a line still being written by a running job
def ulab(q, k):
    r = Urows[q]; g = [normalize_answer(x) for x in r["gold"]]
    return [lab(UA.get((r["key"], p["rank"])), g) for p in r["passages"][:k]]
out["undecomposed_k"] = {}
for k in KS:
    if not all(len(Urows[q]["passages"]) >= k for q in items): out["undecomposed_k"][str(k)] = None; continue
    miss = sum(x is M_ for q in items for x in ulab(q, k))
    if miss > 0.01 * k * N: out["undecomposed_k"][str(k)] = None; continue
    d = {"missing": miss}
    for m in ("M", "I"):
        dec = {q: cert("B", f"{q}|0", k, m) and cert("B", f"{q}|1", k, m) for q in items}
        und = {q: offline_certified([x for x in ulab(q, k) if x is not M_], "GOLD", 1, m) for q in items}
        do = sum(dec[q] and not und[q] for q in items); uo = sum(und[q] and not dec[q] for q in items); both = sum(dec[q] and und[q] for q in items)
        d[m] = {"dec": sum(dec.values()) / N, "und": sum(und.values()) / N, "both": both, "dec_only": do, "und_only": uo,
                "p": mcnemar(do, uo), "union": (both + do + uo) / N}
    out["undecomposed_k"][str(k)] = d
out["keyword_paired"] = {}
for k in (10, 20, 50):
    a_, b_ = J(f"results/h2/n3_keyword_cert_k{k}.json"), J(f"results/h2/n3_keyword_cert_k{k}_undecomposed.json")
    if not (a_ and b_): out["keyword_paired"][str(k)] = None; continue
    dec = {q: a_["cert"].get(q + "|0", False) and a_["cert"].get(q + "|1", False) for q in items}
    und = {kk.split("|")[0]: v for kk, v in b_["cert"].items()}
    do = sum(dec[q] and not und[q] for q in items); uo = sum(und[q] and not dec[q] for q in items); both = sum(dec[q] and und[q] for q in items)
    out["keyword_paired"][str(k)] = {"dec": sum(dec.values()) / N, "und": sum(und.values()) / N, "both": both, "dec_only": do,
                                     "und_only": uo, "p": mcnemar(do, uo), "union": (both + do + uo) / N}
# per-position rates, two-hop, arm B, k = 10 (reference row of the depth table)
out["pos_B_k10"] = {m: [sum(cert("B", f"{q}|{h}", 10, m) for q in items) / N for h in (0, 1)] for m in ("M", "I")}
out["pos_B"] = {str(k): {m: [sum(cert("B", f"{q}|{h}", k, m) for q in items) / N for h in (0, 1)] for m in ("M", "I")} for k in KS}
# ---- votes the passage cannot support, and repeated articles (k = 10) ----
def vote_stats(rowlist, labels_fn, answer_fn, only_cert):
    v = gabs = aabs = rep = 0
    for r in rowlist:
        L = labels_fn(r)
        if only_cert and not offline_certified([x for x in L if x is not M_], "GOLD", 1, "I"): continue
        g = [normalize_answer(x) for x in r["gold"]]; seen = set()
        for p, l in zip(r["passages"][:10], L):
            if l != "GOLD": continue
            v += 1; t = normalize_answer(p["title"] + " " + p["text"]); a = normalize_answer(answer_fn(r, p) or "")
            if not any(x and x in t for x in g):
                gabs += 1
                if not (a and a in t): aabs += 1
            rep += p["title"] in seen; seen.add(p["title"])
    return {"votes": v, "gold_absent": gabs, "answer_absent": aabs, "repeat_article": rep}
Ulist = [Urows[q] for q in items]
out["votes_whole"] = {c: vote_stats(Ulist, lambda r: ulab(r["qid"], 10), lambda r, p: UA.get((r["key"], p["rank"])), c == "cert") for c in ("all", "cert")}
out["votes_hops"] = {c: vote_stats(rows, lambda r: LAB[("B", r["key"])][:10], lambda r, p: B.get((r["key"], p["rank"])), c == "cert") for c in ("all", "cert")}
# ---- model M against an attacker who edits whole articles (n9) ----
art = J("results/h2/n9_article_level_budget.json")
out["article"] = {arm: [[art[f"{arm}_k{k}"]["passage_level_e2e"] / N, art[f"{arm}_k{k}"]["article_level_e2e"] / N] for k in KS] for arm in ("A", "B")}
out["article_hops"] = {arm: [[art[f"{arm}_k{k}"]["passage_level_hops"], art[f"{arm}_k{k}"]["article_level_hops"]] for k in KS] for arm in ("A", "B")}
# ---- real whole-question examples: one passage states both facts; one answer comes from memory ----
def ex_whole(needle, title):
    q = next(q for q in items if needle in Urows[q]["sub_q"]); r = Urows[q]
    p = next(p for p in r["passages"][:10] if p["title"] == title and lab(UA.get((r["key"], p["rank"])), [normalize_answer(x) for x in r["gold"]]) == "GOLD")
    return {"q": r["sub_q"], "gold": r["gold"][0], "title": p["title"], "text": p["text"], "answer": UA[(r["key"], p["rank"])],
            "certified_I": offline_certified([x for x in ulab(q, 10) if x is not M_], "GOLD", 1, "I")}
out["ex_whole"] = {"both": ex_whole("Rabat Ajax", "Rabat Ajax F.C."), "memory": ex_whole("Snappy Tomato", "Snappy Tomato Pizza")}
# ---- correct votes by depth, both routes: why the gap grows with k ----
out["votes_by_k"] = {}
for k in KS:
    if not out["undecomposed_k"].get(str(k)): continue
    out["votes_by_k"][str(k)] = {
        "whole": sum(x == "GOLD" for q in items for x in ulab(q, k)) / N,
        "hop": sum(x == "GOLD" for r in rows for x in LAB[("B", r["key"])][:k]) / len(rows),
        "whole_ge2": sum(1 for q in items if sum(x == "GOLD" for x in ulab(q, k)) >= 2) / N,
        "hops_ge2": sum(1 for q in items if all(sum(x == "GOLD" for x in LAB[("B", f"{q}|{h}")][:k]) >= 2 for h in (0, 1))) / N}
# ---- dense re-ranking of the saved top 100 (n10) and route combination (n11) ----
out["dense"] = J("results/h2/n10_dense_rerank.json")
out["cascade"] = J("results/h2/n11_route_cascade.json")
# ---- deeper chains (n8) ----
out["depth"] = J("results/h2/n8_depth_chains.json")
out["depth_k50"] = J("results/h2/n8_depth_chains_k50.json")
out["twowiki"] = J("results/h2/w1_twowiki.json")
out["twowiki_keyword"] = J("results/h2/w1_keyword_paired.json")
# ---- Tier 0 (free analyses of saved labels)
out["t01_budget"] = J("results/h2/t01_budget_sweep.json")
out["t02_clean_depth"] = J("results/h2/t02_clean_depth.json")
out["t03_overlap"] = J("results/h2/t03_hop_overlap.json")
out["t04_runtime"] = J("results/h2/t04_runtime_rates.json")
out["t05_stability"] = J("results/e5/h2_stability_rescore.json")
out["t06_cascade"] = J("results/h2/t06_cascade_both.json")
out["t07_spread"] = J("results/h2/t07_config_spread.json")
json.dump(out, open("slides/deck_v2.json", "w"), indent=1)
print(json.dumps({k: out[k] for k in ("e2e", "semantic", "keyword", "undecomposed", "ceiling_M_k10", "ceiling_I_k10", "binom_k10", "coverage", "judge_recall", "accuracy")}, indent=1, default=lambda x: round(x, 3)))

# ---- real example traces (RobustRAG prompt answers, judge labels), straight from saved runs ----
def trace(key, k=10):
    r = next(x for x in rows if x["key"] == key); L = LAB[("B", key)]
    t = []
    for p, l in zip(r["passages"][:k], L[:k]):
        v = "abstain" if l is ABSTAIN else ("gold" if l == "GOLD" else (B.get((key, p["rank"])) or "")[:40])
        t.append({"rank": p["rank"] + 1, "title": p["title"][:44], "support": bool(p["judge"]), "vote": v})
    g0 = r["gold"][0].lower(); last = g0.split()[-1] if len(g0.split()) >= 2 and len(g0.split()[-1]) >= 4 else None
    mentions = sum(1 for p in r["passages"][:k] if g0 in p["text"].lower() or (last and last in p["text"].lower()))
    return {"sub_q": r["sub_q"], "gold": r["gold"][0], "rows": t, "mentions": mentions,
            "r": sum(x["support"] for x in t), "n1": sum(x["vote"] == "gold" for x in t),
            "cert_I": cert("B", key, k, "I"), "cert_M": cert("B", key, k, "M")}
green = "2hop__460946_294723"
qt = {json.loads(l)["id"]: json.loads(l)["question"] for l in open("data/musique_ans_v1.0_dev.jsonl")}
cands = [q for q in items if "Qui de" in qt.get(q, "")]
ok = [q for q in cands if all(cert("B", f"{q}|{h}", 10, "M") for h in (0, 1))]
if not ok:   # fall back to any question certified on both hops, RobustRAG prompt, model M, k = 10
    ok = [q for q in items if all(cert("B", f"{q}|{h}", 10, "M") for h in (0, 1))]
ched = ok[0]
out["ex_green"] = [trace(f"{green}|0"), trace(f"{green}|1")]
out["ex_ched"] = [trace(f"{ched}|0"), trace(f"{ched}|1")]
qtext = qt
out["ex_q"] = {"green": qtext[green], "ched": qtext[ched]}
po = next(json.loads(l) for l in open("runs/e5_n300/poison_passages.jsonl") if green in l)
out["ex_poison"] = po["poison"][0].split("\n\n", 1)[-1][:260]
van = {(json.loads(l)["r"], json.loads(l)["f"]): json.loads(l)["sub_question"] for l in open("runs/e5_n300/vanilla.jsonl") if green in l}
out["ex_vanilla"] = {"clean": van.get((3, 0)), "attacked": van.get((3, 1))}
json.dump(out, open("slides/deck_v2.json", "w"), indent=1)
print("examples:", out["ex_q"], "\n green hop1 r/n1:", out["ex_green"][0]["r"], out["ex_green"][0]["n1"], "| ched certified (I, M):",
      out["ex_ched"][0]["cert_I"], out["ex_ched"][1]["cert_I"], out["ex_ched"][0]["cert_M"], out["ex_ched"][1]["cert_M"])
print(" poison:", out["ex_poison"][:120], "...\n vanilla:", out["ex_vanilla"])
