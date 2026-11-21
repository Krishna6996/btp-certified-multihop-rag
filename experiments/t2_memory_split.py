"""Why do facts the model knows certify more: memory votes, or more evidence? (no API calls; not preregistered)

Uses the closed-book answers (T2-2). For every hop, split by whether the reader knows
the hop's answer with no passage, and compare at k = 10 and 20:
  - correct votes per hop, and the share whose passage lacks the gold answer string;
  - hop certification (injection, f = 1) counting all votes, then counting only votes
    whose passage contains the answer string ("string-grounded");
  - on MuSiQue, also only votes the independent judge accepted (top 20).

    PYTHONPATH=src .venv-api/bin/python experiments/t2_memory_split.py
"""
import json, re, sys
sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import common_labels as cl
from btp.metrics.dates import canon_date
from btp.theory.runtime import ABSTAIN, offline_certified

def norm(s): return " " + " ".join(re.findall(r"[^\W_]+", s.lower())) + " "
def has_answer(text, golds, dates):
    t = norm(text)
    if any(norm(g) in t for g in golds):
        return True
    if dates:
        c = {canon_date(g) for g in golds} - {None}
        return bool(c) and canon_date(text) in c
    return False

cb = {(d["dataset"], d["key"]): d["answer"] for d in map(json.loads, open("runs/t2_closed_book/answers.jsonl"))}
rows = {json.loads(l)["key"]: json.loads(l) for l in open("runs/h2_judge_n300/rows.jsonl")}
tw_ret = {json.loads(l)["q"]: json.loads(l)["passages"] for l in open("runs/w1_twowiki/retrieval_top100.jsonl")}
tw_data = {x["_id"]: x for x in json.load(open("data/2wiki/dev.json"))}
res = {}
for ds in (cl.musique(), cl.twowiki()):
    name, is2 = ds["name"], ds["name"] != "MuSiQue"
    info = {}
    for q in ds["qids"]:
        for h, key in enumerate(ds["chain"][q]):
            if is2:
                x = tw_data[q]; (s1, r1, o1), (_, r2, o2) = x["evidences"]
                sq, golds = (f"{s1} >> {r1}", [o1]) if h == 0 else (f"{o1} >> {r2}", [x["answer"], o2])
                texts = [p["title"] + " " + p["text"] for p in tw_ret[sq]]
                judge = None
            else:
                r = rows[key]; golds = list(r["gold"])
                texts = [p["title"] + " " + p["text"] for p in r["passages"]]
                judge = [p["judge"] in (True, "True") for p in r["passages"][:20]]
            info[key] = (golds, texts, judge, cl._label(cb.get((name, key)), golds, dates=is2) == "GOLD")
    r = res[name] = {}
    for k in (10, 20):
        for known in (True, False):
            keys = [key for key, v in info.items() if v[3] == known]
            votes = nostr = c_all = c_str = c_j = 0
            for key in keys:
                golds, texts, judge, _ = info[key]
                labs = [l for _, _, l in ds["lists"][key][:k]]
                instr = [has_answer(texts[i], golds, is2) for i in range(len(labs))]
                votes += sum(l == "GOLD" for l in labs); nostr += sum(l == "GOLD" and not instr[i] for i, l in enumerate(labs))
                c_all += offline_certified([l for l in labs if l != cl.MISSING], "GOLD", 1, "I")
                g = [ABSTAIN if (l == "GOLD" and not instr[i]) else l for i, l in enumerate(labs)]
                c_str += offline_certified([l for l in g if l != cl.MISSING], "GOLD", 1, "I")
                if judge is not None:
                    g = [ABSTAIN if (l == "GOLD" and not judge[i]) else l for i, l in enumerate(labs)]
                    c_j += offline_certified([l for l in g if l != cl.MISSING], "GOLD", 1, "I")
            n = len(keys)
            e = {"hops": n, "votes_per_hop": votes / n, "share_votes_without_answer_string": nostr / max(1, votes),
                 "cert_all": c_all / n, "cert_string_grounded": c_str / n, "cert_judge_grounded": (c_j / n if not is2 else None)}
            r[f"k{k}|{'known' if known else 'unknown'}"] = e
            print(f"{name:16s} k={k:2d} {'known  ' if known else 'unknown'} hops {n:3d}: votes/hop {e['votes_per_hop']:.2f}, without answer string {e['share_votes_without_answer_string']:.1%}; "
                  f"certified {e['cert_all']:.1%}, string-grounded {e['cert_string_grounded']:.1%}" + (f", judge-grounded {e['cert_judge_grounded']:.1%}" if not is2 else ""))
cbq = json.load(open("results/h2/t2_closed_book.json"))
for ds in (cl.musique(), cl.twowiki()):
    name = ds["name"]; r = res[name]
    for k in (10, 20):
        a, b = r[f"k{k}|known"], r[f"k{k}|unknown"]
        ca, cb_ = round(a["cert_all"] * a["hops"]), round(b["cert_all"] * b["hops"])
        r[f"k{k}|share_of_certified_hops_known"] = ca / (ca + cb_)
        r[f"k{k}|share_of_hops_known"] = a["hops"] / (a["hops"] + b["hops"])
    q = cbq[name]["I|k10"]
    ka, ua = round(q["known"] * q["n_known"]), round(q["unknown"] * q["n_unknown"])
    r["questions_k10_injection"] = {"known_share_of_questions": q["n_known"] / (q["n_known"] + q["n_unknown"]),
                                    "known_share_of_certified_questions": ka / (ka + ua), "certified_known": ka, "certified_unknown": ua,
                                    "rate_known": q["known"], "rate_unknown": q["unknown"]}
    x = r["questions_k10_injection"]
    print(f"{name}: at k = 10, known hops are {r['k10|share_of_hops_known']:.1%} of hops and {r['k10|share_of_certified_hops_known']:.1%} of certified hops; "
          f"known questions are {x['known_share_of_questions']:.1%} of questions and {x['known_share_of_certified_questions']:.1%} of certified questions ({ka} of {ka + ua})")
json.dump(res, open("results/h2/t2_memory_split.json", "w"), indent=1)
