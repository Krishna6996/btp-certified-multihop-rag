"""N12: hand-validation of the support judge. Makes the labelling sheet, and scores filled sheets.

The judge (Claude Opus 5) decided whether each of the top-20 passages of 600 hops
supports the gold answer: 1,503 yes, 10,497 no. Its recall on MuSiQue's own gold
paragraphs is 0.80; its precision was never measured. This draws a seeded sample
of 75 judged-yes and 75 judged-no passages, hides the judge's verdict, and asks a
human the judge's own question. Scoring re-weights the two strata to the
population (1,503 : 10,497) before computing precision and recall.

    python3 experiments/n12_judge_sheet.py make                 # writes docs/judge_validation/sheet.csv
    python3 experiments/n12_judge_sheet.py score A.csv [B.csv]  # judge vs human; kappa if two labellers
"""
import csv, json, random, sys, collections

ROWS = "runs/h2_judge_n300/rows.jsonl"
SHEET = "docs/judge_validation/sheet.csv"
SEED, PER_STRATUM = 20260924, 75


def population():
    pop = {True: [], False: []}
    for line in open(ROWS):
        r = json.loads(line)
        for p in r["passages"]:
            if p.get("judge") is not None:
                pop[bool(p["judge"])].append((r, p))
    return pop


def make():
    pop = population()
    rng = random.Random(SEED)
    sample = rng.sample(pop[True], PER_STRATUM) + rng.sample(pop[False], PER_STRATUM)
    rng.shuffle(sample)                                   # strata mixed, verdict hidden
    with open(SHEET, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "question", "proposed_answer", "passage_title", "passage_text", "label_yes_no_unsure", "notes"])
        for r, p in sample:
            w.writerow([f"{r['key']}#{p['rank']}", r["sub_q"], r["gold"][0], p["title"], p["text"], "", ""])
    print(f"wrote {SHEET}: {len(sample)} passages ({PER_STRATUM} judged yes, {PER_STRATUM} judged no, shuffled); "
          f"population {len(pop[True])} yes / {len(pop[False])} no")


def read(path):
    out = {}
    for row in csv.DictReader(open(path)):
        v = row["label_yes_no_unsure"].strip().lower()
        if v in ("yes", "y", "no", "n"):
            out[row["id"]] = v.startswith("y")
    return out


def score(paths):
    pop = population()
    judge = {f"{r['key']}#{p['rank']}": bool(p["judge"]) for s in pop.values() for r, p in s}
    humans = [read(p) for p in paths]
    h = humans[0]
    ids = [i for i in h if i in judge]
    tab = collections.Counter((judge[i], h[i]) for i in ids)
    n_yes, n_no = tab[(True, True)] + tab[(True, False)], tab[(False, True)] + tab[(False, False)]
    prec = tab[(True, True)] / n_yes if n_yes else float("nan")                 # P(human yes | judge yes)
    miss = tab[(False, True)] / n_no if n_no else float("nan")                 # P(human yes | judge no)
    N1, N0 = len(pop[True]), len(pop[False])
    recall = (N1 * prec) / (N1 * prec + N0 * miss) if (N1 * prec + N0 * miss) else float("nan")
    print(f"labelled {len(ids)} (judge yes {n_yes}, judge no {n_no}); unsure or blank rows are skipped")
    print(f"precision (human agrees with judge's yes): {prec:.3f}")
    print(f"human yes among judge's no: {miss:.3f}  ->  population recall, re-weighted {N1}:{N0}: {recall:.3f}")
    if len(humans) == 2:
        a, b = humans
        both = [i for i in a if i in b]
        po = sum(a[i] == b[i] for i in both) / len(both)
        pa, pb = sum(a[i] for i in both) / len(both), sum(b[i] for i in both) / len(both)
        pe = pa * pb + (1 - pa) * (1 - pb)
        print(f"two labellers on {len(both)} passages: agreement {po:.3f}, Cohen's kappa {(po - pe) / (1 - pe):.3f}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["make"]:
        make()
    elif sys.argv[1:2] == ["score"] and len(sys.argv) >= 3:
        score(sys.argv[2:4])
    else:
        print(__doc__)
