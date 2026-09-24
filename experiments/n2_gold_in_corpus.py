"""Does the DPR Wikipedia corpus contain MuSiQue's gold evidence, and did BM25 find it?

MuSiQue is a reading-comprehension dataset: each hop's gold supporting paragraph
comes from its seed datasets (SQuAD, T-REx, Natural Questions, ...), not from
the DPR Dec-2018 Wikipedia split we retrieve over. So "the retriever missed the
support" and "the support isn't in this corpus" are both live explanations for
a starved hop, and nothing so far has separated them.

Two presence tests per hop, both local FTS5 lookups, no API calls:

  EXACT   some corpus passage whose title matches the gold paragraph's title
          contains a 6-token span copied from the gold paragraph. Strict: a
          different Wikipedia revision can reword the sentence and fail this.
  SAME-ARTICLE ANSWER   some passage whose title matches the gold paragraph's
          title contains the hop's answer as a phrase. Looser: the fact is
          probably there, though the passage may state something else.

Then: was a present passage actually retrieved for the hop's sub-question, at
k = 10, 20 and 100? rows.jsonl stores the corpus row id of every retrieved
passage, so this is an id match, not a text match.
"""
import json, re, sqlite3, sys, math
sys.path.insert(0, "src")
from btp.data import musique
from btp.decompose.canonical import is_comparison_question

def wilson(k, n, z=1.96):
    if n == 0: return (0., 0.)
    p = k/n; d = 1+z*z/n; c = (p+z*z/(2*n))/d
    h = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return (max(0., c-h), min(1., c+h))
fmt = lambda k, n: f"{k:>3}/{n} = {k/n:.3f} [{wilson(k,n)[0]:.3f}, {wilson(k,n)[1]:.3f}]"

items = [it for it in musique.load("data/musique_ans_v1.0_dev.jsonl", n_hops=2, limit=None)
         if not is_comparison_question(it.question) and it.supporting_paragraph(0) and it.supporting_paragraph(1)][:300]
rows = {json.loads(l)["key"]: json.loads(l) for l in open("runs/h2_judge_n300/rows.jsonl")}
db = sqlite3.connect("data/wiki/psgs_fts5.db"); cur = db.cursor()
tok = lambda s: re.findall(r"[A-Za-z0-9]+", s)
q = lambda s: '"' + s.replace('"', '""') + '"'

def article(title_tokens):
    """All passages of the article with this title: one title-column phrase lookup."""
    if not title_tokens: return []
    try:
        cur.execute("SELECT rowid, title, text FROM psgs WHERE psgs MATCH ? LIMIT 2000",
                    ("title : " + q(" ".join(title_tokens)),))
        want = " ".join(title_tokens).lower()
        return [(rid, tx) for rid, ti, tx in cur.fetchall() if " ".join(tok(ti)).lower() == want]
    except sqlite3.OperationalError:
        return []

def contains(hay, needle):
    n = len(needle)
    return n > 0 and any(hay[i:i+n] == needle for i in range(len(hay) - n + 1))

res = {"exact": 0, "article": 0, "either": 0, "n": 0, "article_found": 0}
ret = {k: {"exact": 0, "either": 0} for k in (10, 20, 100)}
per = []
for i, it in enumerate(items):
    for h in (0, 1):
        gp = it.supporting_paragraph(h); ans = it.hops[h].answer
        key = f"{it.qid}|{h}"
        g = [w.lower() for w in tok(gp.text)]
        spans = [g[s:s+6] for s in dict.fromkeys((0, max(0, len(g)//2 - 3), max(0, len(g) - 6)))] if len(g) >= 6 else []
        a = [w.lower() for w in tok(ans)]
        exact_rows, art_rows = set(), set()
        psg = article(tok(gp.title))
        res["article_found"] += bool(psg)
        for rid, tx in psg:
            t = [w.lower() for w in tok(tx)]
            if any(contains(t, sp) for sp in spans): exact_rows.add(rid)
            if contains(t, a): art_rows.add(rid)
        res["n"] += 1
        res["exact"] += bool(exact_rows); res["article"] += bool(art_rows); res["either"] += bool(exact_rows or art_rows)
        retrieved = [int(p["row"]) for p in rows[key]["passages"]]
        for k in (10, 20, 100):
            top = set(retrieved[:k])
            ret[k]["exact"] += bool(exact_rows & top)
            ret[k]["either"] += bool((exact_rows | art_rows) & top)
        per.append({"key": key, "exact": sorted(exact_rows)[:5], "article": sorted(art_rows)[:5]})
    if (i + 1) % 50 == 0: print(f"  {i+1}/300 questions", flush=True)

n = res["n"]
print(f"{n} hops (300 questions x 2); gold article title found in corpus for {res['article_found']}/{n}\n")
print("IS THE GOLD EVIDENCE IN THE 21M-PASSAGE CORPUS?")
print(f"  exact text of the gold paragraph found            {fmt(res['exact'], n)}")
print(f"  answer found in the gold paragraph's article      {fmt(res['article'], n)}")
print(f"  either                                            {fmt(res['either'], n)}")
print("\nDID BM25 RETRIEVE IT FOR THE SUB-QUESTION?")
for k in (10, 20, 100):
    print(f"  k={k:<3}  exact gold passage retrieved   {fmt(ret[k]['exact'], n)}   either {fmt(ret[k]['either'], n)}")
pres = res["either"]
print(f"\n  among hops where the evidence IS present ({pres}): retrieved at k=10 {ret[10]['either']}/{pres} = "
      f"{ret[10]['either']/max(pres,1):.3f}, at k=100 {ret[100]['either']}/{pres} = {ret[100]['either']/max(pres,1):.3f}")
json.dump({"presence": res, "retrieved": ret, "per_hop": per}, open("results/h2/n2_gold_in_corpus.json", "w"), indent=1)
print("-> results/h2/n2_gold_in_corpus.json")
