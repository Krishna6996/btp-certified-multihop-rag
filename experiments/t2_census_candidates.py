"""T2 census, stage 1: every passage in the corpus that could vote for a hop's gold answer (no API calls).

An isolated reader can return the gold answer for a hop only from a passage that
contains the answer (RobustRAG's prompt requires words found in the context) and
says which entity it is about. So for each hop the candidate set is

    (answer phrase OR alias phrase OR ...) AND (every content word of the subject)

matched over title + text in the FTS5 index (porter tokenizer). Subject words come
from the subject's article title with any "(disambiguation)" removed, so passages
of the subject's own article match through their title. This is a superset of the
passages that name both the subject and the answer, which is what makes a small
census count meaningful as an upper bound on extractive support.

Candidates beyond CAP per hop (ranked by FTS5 bm25 on the census query) are not
read; such hops are flagged `capped` and their counts are lower bounds.

    PYTHONPATH=src .venv-api/bin/python experiments/t2_census_candidates.py
"""
import json, os, re, sqlite3, sys
sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import common_labels as cl
from btp.metrics.dates import canon_date

CAP = 200
DB = "data/wiki/psgs_fts5.db"
OUT = "runs/t2_census/candidates.jsonl"
STOP = set("a an the of in on at to for and or by with from is was de la le du des von van der".split())
MONTHS = "January February March April May June July August September October November December".split()


TOKEN = re.compile(r"[^\W_]+")          # Unicode letters and digits, as FTS5's unicode61 tokenizer sees them


def words(s):
    s = re.sub(r"\([^)]*\)", " ", s)
    return [w for w in TOKEN.findall(s) if w.lower() not in STOP]


def phrase(s):
    toks = TOKEN.findall(s)
    return '"' + " ".join(toks).replace('"', '""') + '"' if toks else None


def subject_alternatives(sub_q, subject):
    """Word lists, any one of which marks a passage as being about the hop's subject.

    'X >> relation': X itself (the paragraph title can be a different article), plus the
    title. A natural-language sub-question: the paragraph title, plus the question's
    capitalised words after the first."""
    alts = []
    if ">>" in sub_q:
        alts.append(words(sub_q.split(">>")[0]))
    alts.append(words(subject))
    if ">>" not in sub_q:
        caps = [w for w in TOKEN.findall(sub_q)[1:] if w[:1].isupper() and w.lower() not in STOP]
        if caps:
            alts.append(caps)
    out = []
    for a in alts:
        if a and a not in out:
            out.append(a)
    return out


def date_variants(a):
    c = canon_date(a)
    if not c:
        return []
    parts = c.split("-")
    out = [parts[0]] if len(parts) >= 1 and parts[0].isdigit() else []
    if len(parts) == 3:
        y, m, d = parts
        mon = MONTHS[int(m) - 1]
        out += [f"{int(d)} {mon} {y}", f"{mon} {int(d)} {y}"]
    return out


def hop_specs():
    """(dataset, key, sub_q, subject, golds, date_answers) for every hop of both datasets."""
    specs = []
    rows = {json.loads(l)["key"]: json.loads(l) for l in open("runs/h2_judge_n300/rows.jsonl")}
    mu = cl.musique()
    for q in mu["qids"]:
        for key in mu["chain"][q]:
            r = rows[key]
            specs.append(("MuSiQue", key, r["sub_q"], r["subject"], list(r["gold"]), False))
    data = {x["_id"]: x for x in json.load(open("data/2wiki/dev.json"))}
    tw = cl.twowiki()
    for q in tw["qids"]:
        x = data[q]
        (s1, r1, o1), (_, r2, o2) = x["evidences"]
        specs.append(("2WikiMultihopQA", f"{q}|0", f"{s1} >> {r1}", s1, [o1], True))
        specs.append(("2WikiMultihopQA", f"{q}|1", f"{o1} >> {r2}", o1, [x["answer"], o2], True))
    return specs


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    cur = con.cursor()
    out = open(OUT, "w")
    tot = capped = empty = 0
    for ds, key, sub_q, subject, golds, dates in hop_specs():
        ans = []
        for g in golds:
            ans.append(g)
            if "," in g and len(g.split(",")[0].strip()) >= 3:
                ans.append(g.split(",")[0])          # "Victorville, California" -> "Victorville"
            if dates:
                ans += date_variants(g)
        aph = sorted({p for p in (phrase(a) for a in ans if len(a.strip()) >= 2) if p})
        alts = subject_alternatives(sub_q, subject)
        if not aph or not alts:
            rec = {"dataset": ds, "key": key, "sub_q": sub_q, "subject": subject, "golds": golds,
                   "query": None, "n_candidates": 0, "capped": False, "candidates": []}
            empty += 1
        else:
            subj = " OR ".join("(" + " AND ".join(phrase(w) for w in a) + ")" for a in alts)
            query = f"({' OR '.join(aph)}) AND ({subj})"
            cur.execute("SELECT count(*) FROM psgs WHERE psgs MATCH ?", (query,))
            n = int(cur.fetchone()[0])
            cur.execute("SELECT rowid, title FROM psgs WHERE psgs MATCH ? ORDER BY rank LIMIT ?", (query, CAP))
            cands = [[int(r), t] for r, t in cur.fetchall()]
            rec = {"dataset": ds, "key": key, "sub_q": sub_q, "subject": subject, "golds": golds,
                   "query": query, "n_candidates": n, "capped": n > CAP, "candidates": cands}
            capped += n > CAP
            tot += len(cands)
        out.write(json.dumps(rec) + "\n")
    out.close()
    print(f"hops written to {OUT}; candidates to read (before reuse): {tot:,}; capped hops: {capped}; hops with no query: {empty}")


if __name__ == "__main__":
    main()
