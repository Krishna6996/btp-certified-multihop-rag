"""C3: validate the census judge against people, and count near-duplicate articles once.

Preregistered in logs/RESEARCH_LOG.md (C3-PREREG).

    sheet   a blind sheet of 200 (hop, passage) pairs for two annotators, stratified by the judge's
            decision and dataset: 50 of each of the four cells. The decisions stay in runs/c3/key.json.
    dedup   the census counts again with near-duplicate supporting articles counted once.
    score   after both annotators finish: precision, recall re-weighted to all verdicts, agreement.

    PYTHONPATH=src .venv-api/bin/python experiments/c3_census_validation.py sheet
    PYTHONPATH=src .venv-api/bin/python experiments/c3_census_validation.py dedup
    PYTHONPATH=src .venv-api/bin/python experiments/c3_census_validation.py score A.csv B.csv
"""
import argparse, csv, hashlib, json, math, os, random, re, sqlite3, sys
sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import t2_census_read as R

OUT = "runs/c3"
SHEET = "docs/judge_validation/census_sheet.csv"
SEED = 20261122
N_CELL = 50
TAU, SHINGLE = 0.5, 5
TOK = re.compile(r"[a-z0-9]+")


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def cmd_sheet(a):
    os.makedirs(OUT, exist_ok=True)
    recs = {(r["dataset"], r["key"]): r for r in map(json.loads, open(f"{R.OUT}/candidates_v3.jsonl"))}
    verdicts = R.load_verdicts()
    con = sqlite3.connect(f"file:{R.DB}?mode=ro", uri=True)
    rng = random.Random(SEED)
    picks, sizes = [], {}
    for name in R.NAMES:
        for v in (True, False):
            pool = sorted(k for k, x in verdicts.items() if k[0] == name and x is v)
            sizes[f"{name}|{v}"] = len(pool)
            picks += [(k, v) for k in rng.sample(pool, N_CELL)]
    rng.shuffle(picks)
    key = {}
    with open(SHEET, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "question", "proposed_answer", "passage_title", "passage_text", "label_yes_no_unsure", "notes"])
        for (name, hop, row), v in picks:
            rec = recs[(name, hop)]
            title, text = con.execute("SELECT title, text FROM psgs WHERE rowid = ?", (row,)).fetchone()
            i = hashlib.sha256(f"{SEED}|{name}|{hop}|{row}".encode()).hexdigest()[:12]
            key[i] = {"dataset": name, "key": hop, "row": row, "judge": v}
            w.writerow([i, rec["sub_q"], rec["golds"][0], title, text, "", ""])
    json.dump({"items": key, "population": sizes}, open(f"{OUT}/key.json", "w"), indent=1)
    print(f"{len(picks)} rows -> {SHEET}; population {sizes}")


def shingles(text):
    t = TOK.findall(text.lower())
    return {tuple(t[i:i + SHINGLE]) for i in range(max(1, len(t) - SHINGLE + 1))}


def clusters(items):
    """Number of groups when articles whose passages are near-duplicates are joined."""
    parent = list(range(len(items)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for i in range(len(items)):
        for j in range(i):
            u, v = items[i], items[j]
            if len(u & v) / max(1, len(u | v)) >= TAU:
                parent[find(i)] = find(j)
    return len({find(i) for i in range(len(items))})


def cmd_dedup(a):
    recs, DS, saved, judged = R.load()
    answers, verdicts = R.load_answers(), R.load_verdicts()
    con = sqlite3.connect(f"file:{R.DB}?mode=ro", uri=True)
    cache = {}

    def sh(row):
        if row not in cache:
            cache[row] = shingles(con.execute("SELECT text FROM psgs WHERE rowid = ?", (row,)).fetchone()[0])
        return cache[row]

    hop = {}
    for rec in recs:
        k = (rec["dataset"], rec["key"])
        votes = R.hop_votes(rec, saved, answers)
        known = dict(judged.get(k, {}))
        known.update({row: verdicts[(k[0], k[1], row)] for row, _, _ in votes if (k[0], k[1], row) in verdicts})
        vote, ground = {}, {}
        for row, t, lab in votes:
            if lab == "GOLD":
                vote.setdefault(t, row)
                if known.get(row):
                    ground.setdefault(t, row)
        hop[k] = {"A_vote": len(vote), "A_ground": len(ground),
                  "C_vote": clusters([sh(r) for r in vote.values()]) if len(vote) >= 2 else len(vote),
                  "C_ground": clusters([sh(r) for r in ground.values()]) if len(ground) >= 2 else len(ground)}
    census = json.load(open("results/h2/t2_census.json"))["summary"]
    res = {}
    for name in R.NAMES:
        ds = DS[name]; qs = ds["qids"]; n = len(qs)
        chain = lambda f: sum(all(f(hop[(name, x)]) for x in ds["chain"][q]) for q in qs)
        s = res[name] = {"questions": n}
        for lab, a_, c_ in (("vote", "A_vote", "C_vote"), ("grounded", "A_ground", "C_ground")):
            for t in (2, 3):
                raw, dd = chain(lambda h: h[a_] >= t), chain(lambda h: h[c_] >= t)
                assert abs(raw / n - census[name][f"{lab}_chain_ge{t}"]) < 1e-12, (name, lab, t)
                s[f"{lab}_ge{t}"] = raw / n; s[f"{lab}_ge{t}_dedup"] = dd / n; s[f"{lab}_ge{t}_dedup_ci"] = wilson(dd, n)
        s["hops_with_a_merged_article"] = sum(h["C_vote"] < h["A_vote"] for (d, _), h in hop.items() if d == name)
        print(name, json.dumps({x: round(v, 3) for x, v in s.items() if isinstance(v, float)}), "hops with a merged article:", s["hops_with_a_merged_article"], flush=True)
    json.dump(res, open("results/h2/c3_census_dedup.json", "w"), indent=1)


def cmd_score(a):
    K = json.load(open(f"{OUT}/key.json"))
    read = lambda p: {r["id"]: r["label_yes_no_unsure"].strip().lower() for r in csv.DictReader(open(p, newline=""))}
    A, B = read(a.a), read(a.b)
    assert set(A) == set(B) == set(K["items"]), "both sheets must hold every id"
    both = [i for i in A if A[i] in ("yes", "no") and B[i] in ("yes", "no")]
    agree = [i for i in both if A[i] == B[i]]
    po = len(agree) / len(both)
    pa, pb = sum(A[i] == "yes" for i in both) / len(both), sum(B[i] == "yes" for i in both) / len(both)
    pe = pa * pb + (1 - pa) * (1 - pb)
    res = {"labelled_by_both": len(both), "agreed": len(agree), "kappa": (po - pe) / (1 - pe), "by_dataset": {}}
    for name in R.NAMES:
        it = [i for i in agree if K["items"][i]["dataset"] == name]
        yy = sum(K["items"][i]["judge"] and A[i] == "yes" for i in it); yn = sum(K["items"][i]["judge"] and A[i] == "no" for i in it)
        ny = sum(not K["items"][i]["judge"] and A[i] == "yes" for i in it); nn = sum(not K["items"][i]["judge"] and A[i] == "no" for i in it)
        Ny, Nn = K["population"][f"{name}|True"], K["population"][f"{name}|False"]
        prec = yy / max(1, yy + yn)
        miss = ny / max(1, ny + nn)                 # share of the judge's "no" that people call "yes"
        rec_w = prec * Ny / max(1e-9, prec * Ny + miss * Nn)
        res["by_dataset"][name] = {"precision": prec, "precision_ci": wilson(yy, yy + yn), "no_verdicts_people_call_yes": miss,
                                   "no_verdicts_ci": wilson(ny, ny + nn), "recall_reweighted": rec_w, "counts": [yy, yn, ny, nn]}
    json.dump(res, open("results/h2/c3_judge_validation.json", "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("sheet"); sub.add_parser("dedup")
    sc = sub.add_parser("score"); sc.add_argument("a"); sc.add_argument("b")
    a = ap.parse_args()
    {"sheet": cmd_sheet, "dedup": cmd_dedup, "score": cmd_score}[a.cmd](a)
