"""How much of the known evidence the census candidate rule finds, on every hop (no API calls).

The first calibration used a random 240 hops and predates the abstention fix (AUDIT-1).
This one uses all 1,200 hops and the corrected labels. For each hop it checks, in the FTS5
index, whether the census query matches
    votes     every saved top-100 passage the reader answers correctly
    accepted  every MuSiQue top-20 passage the independent judge accepts

    PYTHONPATH=src .venv-api/bin/python experiments/t2_census_calibration.py
"""
import json, sqlite3, sys
sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import t2_census_read as T

recs, DS, saved, judged = T.load()
con = sqlite3.connect(f"file:{T.DB}?mode=ro", uri=True)
res = {n: {"votes": 0, "votes_found": 0, "accepted": 0, "accepted_found": 0} for n in T.NAMES}
for rec in recs:
    k = (rec["dataset"], rec["key"])
    gold = {row for row, (_, lab) in saved[k].items() if lab == "GOLD"}
    acc = {row for row, ok in judged.get(k, {}).items() if ok}
    found = set()
    if rec["query"]:
        for row in gold | acc:
            if con.execute("SELECT 1 FROM psgs WHERE psgs MATCH ? AND rowid = ?", (rec["query"], row)).fetchone():
                found.add(row)
    r = res[rec["dataset"]]
    r["votes"] += len(gold); r["votes_found"] += len(gold & found)
    r["accepted"] += len(acc); r["accepted_found"] += len(acc & found)
tot = {f: sum(r[f] for r in res.values()) for f in ("votes", "votes_found", "accepted", "accepted_found")}
res["all"] = tot
for n, r in res.items():
    print(f"{n:16s} correct votes found {r['votes_found']:,} of {r['votes']:,} = {r['votes_found'] / max(1, r['votes']):.3f}; "
          f"judge-accepted passages found {r['accepted_found']:,} of {r['accepted']:,} = {r['accepted_found'] / max(1, r['accepted']):.3f}")
json.dump(res, open("results/h2/t2_census_calibration.json", "w"), indent=1)
