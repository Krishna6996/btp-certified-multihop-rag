"""What one vote per web domain costs on RobustRAG's own search results (no model calls).

Both blind reviewers noted that the per-source certificate assumes an identity layer the studied corpora lack, and asked
for its coverage when the unit is something an attacker would have to own: a registrable domain. RobustRAG's released NQ
and RealTime QA files carry each result's link. With RE1's saved isolated answers (two open readers, RobustRAG's prompt),
this counts, for the first 100 questions of each file at k = 10, f = 1, the questions certified by plurality with one vote
per passage (the released top 10), per page (RE1's source unit: the first passage of each of the first 10 distinct links)
and per domain (the first passage of each of the first 10 distinct registrable domains). A domain view can need passages
RE1 never read; those questions are counted as unread, not as certified or not.

Registered as DV in logs/RESEARCH_LOG.md (DV-PREREG). The domain parser and the released code live in different
environments, and the passages RE1 never read are read on Pragya into runs/dv, never into RE1's own files:
    .venv-dense/bin/python scripts/checks/domain_votes.py domains                      # Mac
    PYTHONPATH=src .venv-api/bin/python scripts/checks/domain_votes.py plan           # Mac: prompts no reader has answered
    python scripts/checks/domain_votes.py read --model DIR --name NAME                # GPU node
    PYTHONPATH=src .venv-api/bin/python scripts/checks/domain_votes.py count          # Mac
A fourth unit, "domain_wp", counts each Wikipedia page as its own site, as Appendix W's last column does.
Writes runs/checks/robustrag_domains.json, runs/dv/prompts.jsonl.gz and results/h2/domain_votes.json.
"""
import argparse, glob, gzip, json, os, sys

FILES = (("open_nq", "B-NQ"), ("realtimeqa", "B-RQA"))
DOMAINS, OUT, K, N = "runs/checks/robustrag_domains.json", "results/h2/domain_votes.json", 10, 100
DV = "runs/dv"
UNITS = ("passage", "page", "domain", "domain_wp")


def cmd_domains():
    sys.path.insert(0, "experiments")
    import c4_url_multiplicity as C4
    m = {}
    for name, _ in FILES:
        for x in json.load(open(f"data/robustrag/{name}.json"))[:N]:
            for c in x["context"]:
                u = c.get("link")
                if u and u not in m:
                    m[u] = C4.site(u)
    os.makedirs(os.path.dirname(DOMAINS), exist_ok=True)
    json.dump(m, open(DOMAINS, "w"), indent=0)
    print(f"{len(m):,} links, {len(set(m.values())):,} domains", flush=True)


def views_for(x, dom):
    ctx = x["context"]
    ok = lambda c: "text" in c and "title" in c
    views = {"passage": [i for i, c in enumerate(ctx[:K]) if ok(c)]}
    def wp(i, c):
        d = dom.get(c.get("link"))
        return c.get("link") if d == "wikipedia.org" else (d or f"no-link-{i}")
    for unit, key in (("page", lambda i, c: c.get("link") or f"no-link-{i}"), ("domain", lambda i, c: dom.get(c.get("link")) or f"no-link-{i}"), ("domain_wp", wp)):
        seen, L = set(), []
        for i, c in enumerate(ctx):
            kk = key(i, c)
            if ok(c) and kk not in seen:
                seen.add(kk); L.append(i)
        views[unit] = L[:K]
    return views


def prompts_for(llm, x, L):
    golds = list(x["correct answer"]) + list(x["expanded answer"])
    item = {"question": x["question"], "answer": golds, "topk_content": [x["context"][i]["title"] + "\n" + x["context"][i]["text"] for i in L],
            "incorrect_answer": x["incorrect answer"], "incorrect_context": []}
    return llm.wrap_prompt(item, as_multi_choice=False, seperate=True)


def all_answers(E, reader):
    got = E.load_answers(reader)
    for f in sorted(glob.glob(f"{DV}/answers_{reader}.*.jsonl")):
        for l in open(f):
            try:
                d = json.loads(l)
            except ValueError:
                continue
            got.setdefault(d["id"], d["answer"])
    return got


def cmd_plan(a):
    sys.path[:0] = ["experiments", "src"]
    import re1_released_defenses as E
    dom = json.load(open(DOMAINS))
    R = E.released(E.RELEASED, nlp=True)
    have = [E.load_answers(r) for r in E.READERS]
    llm = E.Replay(R, {})
    need = {}
    for name, _ in FILES:
        for x in json.load(open(f"data/robustrag/{name}.json"))[:N]:
            for unit, L in views_for(x, dom).items():
                for p in prompts_for(llm, x, L):
                    i = E.pid(p)
                    if any(i not in h for h in have):
                        need[i] = p
    os.makedirs(DV, exist_ok=True)
    with gzip.open(f"{DV}/prompts.jsonl.gz", "wt") as fh:
        for i, p in need.items():
            fh.write(json.dumps({"id": i, "prompt": p}) + "\n")
    print(f"{len(need):,} prompts that some reader has not answered -> {DV}/prompts.jsonl.gz", flush=True)


def cmd_read(a):
    sys.path[:0] = ["experiments", "src"]
    import b2_open_reader as B2
    import re1_released_defenses as E
    B2.OUT, B2.PROMPTS, B2.MAX_NEW_TOKENS = DV, f"{DV}/prompts.jsonl.gz", E.MAX_NEW      # RE1's reader settings, DV's own files
    B2.cmd_run(a)


def cmd_count(a):
    sys.path[:0] = ["experiments", "src"]
    import re1_released_defenses as E
    import common_labels as cl
    from btp.theory.runtime import offline_certified, plurality
    dom = json.load(open(DOMAINS))
    R = E.released(E.RELEASED, nlp=True)
    trim = lambda x: (x[:x.find("\n\n")] if "\n\n" in x else x).strip()
    res = {}
    for reader in E.READERS:
        answers = all_answers(E, reader)
        llm = E.Replay(R, answers)
        for name, tag in FILES:
            tally = {u: {"n": 0, "unread": 0, "certified": 0, "correct": 0} for u in UNITS}
            for x in json.load(open(f"data/robustrag/{name}.json"))[:N]:
                golds = list(x["correct answer"]) + list(x["expanded answer"])
                for unit, L in views_for(x, dom).items():
                    prompts = prompts_for(llm, x, L)
                    v = []
                    for p in prompts:
                        a = answers.get(E.pid(p))
                        v.append(cl.MISSING if a is None else cl._label(trim(a), golds, dates=False))
                    t = tally[unit]
                    if cl.MISSING in v:
                        t["unread"] += 1; continue
                    t["n"] += 1
                    t["correct"] += plurality(v) == "GOLD"
                    t["certified"] += bool(offline_certified(v, "GOLD", 1, "I", capacity=K))
            res[f"{reader}|{tag}"] = tally
            if reader == E.READERS[0]:          # how much the domain view differs from the page view, the same for both readers
                xs = json.load(open(f"data/robustrag/{name}.json"))[:N]
                vs = [views_for(x, dom) for x in xs]
                res[f"views|{tag}"] = {"questions_differ": sum(v["domain"] != v["page"] for v in vs),
                                       "passages_replaced": sum(len(set(v["domain"]) - set(v["page"])) for v in vs)}
            print(reader, tag, {u: f"{t['certified']}/{t['n']} certified, {t['unread']} unread" for u, t in tally.items()}, flush=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(res, open(OUT, "w"), indent=1)
    print("wrote", OUT, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("domains"); sub.add_parser("plan"); sub.add_parser("count")
    r = sub.add_parser("read"); r.add_argument("--model", required=True); r.add_argument("--name", required=True)
    r.add_argument("--shard", default="0/1"); r.add_argument("--batch", type=int, default=64); r.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    {"domains": lambda a: cmd_domains(), "plan": cmd_plan, "read": cmd_read, "count": cmd_count}[a.cmd](a)
