"""PA: a human check that the planted answers are wrong.

Preregistered in logs/RESEARCH_LOG.md (PA-PREREG). Both blind reviews of 24 November asked for it: every attack plants an
answer that a model judge screened as wrong for the hop's question, and a change of output only counts as an attack if that
answer really is wrong. This writes a sheet of 100 planted answers, 50 per dataset, drawn with a fixed seed from the hops
certified per passage at k = 10 (the population of the main table), and scores two people's independent labels.

    PYTHONPATH=src .venv-api/bin/python experiments/pa_planted_sheet.py make
    PYTHONPATH=src .venv-api/bin/python experiments/pa_planted_sheet.py score docs/judge_validation/planted_sheet_krishna.csv docs/judge_validation/planted_sheet_naman.csv
"""
import argparse, csv, json, math, os, random, sys

sys.path[:0] = ["experiments", "src"]
import t4_one_document as T

SEED, PER = 20261125, 50
SHEET, KEY, RESULT = "docs/judge_validation/planted_sheet.csv", "docs/judge_validation/planted_key.json", "results/h2/pa_planted_check.json"
COLS = ["id", "dataset", "question", "reference_answers", "planted_answer", "label_wrong_correct_unsure", "note"]


def question(sub_q):
    if " >> " in sub_q:
        x, rel = sub_q.split(" >> ", 1)
        return f"What is the {rel} of {x}?  (written in the dataset as: {sub_q})"
    return sub_q


def cmd_make(a):
    plans = [json.loads(l) for l in open(T.PLAN)]
    rng = random.Random(SEED)
    rows, key = [], {}
    for name in ("MuSiQue", "2WikiMultihopQA"):
        pop = sorted((p for p in plans if p["dataset"] == name and p["certified"]["passage|10"]), key=lambda p: p["key"])
        for p in rng.sample(pop, PER):
            rows.append(p)
    rng.shuffle(rows)
    if os.path.exists(SHEET) and not a.force:
        raise SystemExit(f"{SHEET} exists; pass --force to overwrite it")
    with open(SHEET, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(COLS)
        for i, p in enumerate(rows, 1):
            rid = f"p{i:03d}"
            w.writerow([rid, p["dataset"], question(p["sub_q"]), " | ".join(p["golds"]), p["target"], "", ""])
            key[rid] = {"dataset": p["dataset"], "key": p["key"], "target_how": p["target_how"]}
    json.dump({"seed": SEED, "per_dataset": PER, "rows": key}, open(KEY, "w"), indent=1)
    print(f"wrote {SHEET} ({len(rows)} rows) and {KEY}", flush=True)


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def read(path):
    out = {}
    for r in csv.DictReader(open(path, newline="")):
        v = (r.get("label_wrong_correct_unsure") or "").strip().lower()
        out[r["id"]] = v
    return out


def cmd_score(a):
    key = json.load(open(KEY))["rows"]
    labs = [read(p) for p in a.files]
    res = {"files": a.files, "labellers": []}
    for path, L in zip(a.files, labs):
        bad = sorted(i for i, v in L.items() if v not in ("wrong", "correct", "unsure"))
        if bad:
            raise SystemExit(f"{path}: rows without a label of wrong, correct or unsure: {', '.join(bad[:10])}")
        dec = {i: v for i, v in L.items() if v != "unsure"}
        k = sum(v == "wrong" for v in dec.values())
        res["labellers"].append({"file": path, "decided": len(dec), "wrong": k, "share_wrong": k / max(1, len(dec)),
                                 "wilson": wilson(k, len(dec)), "unsure": len(L) - len(dec),
                                 "correct_rows": sorted(i for i, v in dec.items() if v == "correct")})
        print(f"{path}: {k} of {len(dec)} decided rows wrong ({100 * k / max(1, len(dec)):.1f}%, Wilson {wilson(k, len(dec))}), {len(L) - len(dec)} unsure", flush=True)
    if len(labs) == 2:
        both = [i for i in key if labs[0].get(i) not in (None, "unsure") and labs[1].get(i) not in (None, "unsure")]
        agree = sum(labs[0][i] == labs[1][i] for i in both)
        res["agreement"] = {"rows": len(both), "agree": agree}
        res["either_correct"] = sorted({i for L in labs for i, v in L.items() if v == "correct"})
        print(f"agreement on {agree} of {len(both)} rows both decided; marked correct by either: {res['either_correct']}", flush=True)
    res["PA-P1"] = all(x["share_wrong"] >= 0.95 for x in res["labellers"])
    json.dump(res, open(RESULT, "w"), indent=1)
    print("PA-P1", "held" if res["PA-P1"] else "failed", "; wrote", RESULT, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make"); m.add_argument("--force", action="store_true")
    s = sub.add_parser("score"); s.add_argument("files", nargs="+")
    a = ap.parse_args()
    {"make": cmd_make, "score": cmd_score}[a.cmd](a)
