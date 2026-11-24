"""For every logged prediction: the first commit holding it, and whether that precedes its result.

The research log has a prediction entry and a result entry per experiment. A prediction counts as
committed before its result only if the prediction's commit is a strict ancestor of the commit
that first holds the result entry. Written to results/h2/prediction_commits.json.

    python3 scripts/prediction_commits.py
"""
import json, os, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = "logs/RESEARCH_LOG.md"
GROUPS = [
    (["T1-P1", "T1-P2", "T1-P3", "T1-P4"], "T1-PREREG", "T1-RESULT"),
    (["T2-P1", "T2-P2", "T2-P3", "T2-P4", "T2-P5"], "T2-PREREG", "T2-RESULT"),
    (["T2-P6"], "T2-AMEND-2", "T2-RESULT"),
    (["T2-P7"], "T2-AMEND-3", "T2-FINAL"),
    (["T4-P1", "T4-P2", "T4-P3", "T4-P4", "T4-P5", "T4-P6"], "T4-PREREG", "T4-RESULT"),
    (["T4-P7"], "T4c-PREREG", "T4c-RESULT"),
    (["T4-P8", "T4-P9", "T4-P10", "T4-P11", "T4-P12"], "T4b-PREREG", "T4b-RESULT"),
    (["A1-P1", "A1-P2", "A1-P3"], "A1-PREREG", "A1-RESULT"),
    (["A2-P1", "A2-P2", "A2-P3"], "A2-PREREG", "A2-RESULT"),
    (["B1-P1", "B1-P2", "B1-P3", "B1-P4"], "B1-PREREG", "B1-RESULT"),
    (["B6-P1", "B6-P2", "B6-P3"], "B6-PREREG", "B6-RESULT"),
    (["B7-P1", "B7-P2"], "B7-PREREG", "B7-RESULT"),
    (["C2-P1", "C2-P2"], "C2-PREREG", "C2-RESULT"),
    (["C2b-P1", "C2b-P2"], "C2b-PREREG", "C2-RESULT"),
    (["C3-P4"], "C3-PREREG", "C3-DEDUP-RESULT"),
    (["C4-P1", "C4-P2", "C4-P3"], "C4-PREREG", "C4-RESULT"),
    (["B1c-P1", "B1c-P2", "B1c-P3", "B1c-P4"], "B1c-PREREG", "B1c-RESULT"),
    (["B1d-P1", "B1d-P2", "B1d-P3", "B1d-P4"], "B1c-AMEND-1 and B1d-PREREG", "B1d-RESULT"),
    (["B2-P1", "B2-P2", "B2-P3"], "B2-PREREG", "B2-RESULT-MINISTRAL"),
    (["N4-P1", "N4-P2", "N4-P3"], "N4-LEVELS-PREREG", "N4-LEVELS-RESULT"),
    (["G1-P1"], "G1-PREREG", "G1-RESULT"),
    (["N1F-P1", "N1F-P2"], "N1F-PREREG", "N1F-RESULT"),
    (["B1e-P1", "B1e-P2", "B1e-P3", "B1e-P4"], "B1e-PREREG", "B1e-RESULT"),
    (["B1g-P1", "B1g-P2"], "B1g-PREREG", "B1g-RESULT"),
    (["N1F-P3", "N1F-P4"], "N1F-EXT-PREREG", "N1F-EXT-RESULT"),
    ([f"RE1-P{i}" for i in range(1, 8)], "RE1-PREREG", "RE1-RESULT"),
    ([f"RE1-P{i}" for i in range(8, 12)], "RE1-AMEND-1", "RE1-RESULT"),
    ([f"RE1-P{i}" for i in range(12, 16)], "RE1-AMEND-3", "RE1-A02-RESULT"),
    ([f"RE2-P{i}" for i in range(1, 9)], "RE2-PREREG", "RE2-INTERIM"),        # the interim entry is where any result was first seen
    ([f"RE5-P{i}" for i in range(1, 6)], "RE5-PREREG", "RE5-RESULT"),
    (["RE4-P1", "RE4-P2"], "RE4-PREREG", "RE4-RESULT"),
    ([f"RE3-P{i}" for i in range(1, 6)], "RE3-PREREG", "RE3-RESULT"),
    (["B1f-P1", "B1f-P2", "B1f-P3"], "B1f-PREREG", "B1f-RESULT"),
    (["RR-P1", "RR-P2"], "RR-PREREG", "RR-RESULT"),
    (["DV-P1", "DV-P2"], "DV-PREREG", "DV-RESULT"),
    (["KW2-P1", "KW2-P2", "KW2-P3"], "KW2-PREREG", "KW2-RESULT"),
    ([f"RE6-P{i}" for i in range(1, 5)], "RE6-PREREG", "RE6-RESULT"),
    ([f"RE2E-P{i}" for i in range(1, 7)], "RE2E-PREREG", "RE2E-RESULT"),
    ([f"HN-P{i}" for i in range(1, 5)], "HN-PREREG", "HN-RESULT"),
    ([f"LSA-P{i}" for i in range(1, 5)], "LSA-PREREG", "LSA-RESULT"),
    ([f"ND-P{i}" for i in range(1, 5)], "ND-PREREG", "ND-RESULT"),
]


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True)


def first(marker):
    out = git("log", "--format=%H %cI", "-S", f"## {marker} |", "--", LOG).stdout.strip().splitlines()
    return out[-1].split() if out else None


def main():
    res = {}
    for ids, pre, post in GROUPS:
        p, r = first(pre), first(post)
        before = None
        if p and r:
            before = p[0] != r[0] and git("merge-base", "--is-ancestor", p[0], r[0]).returncode == 0
        for i in ids:
            res[i] = {"entry": pre, "commit": p[0][:7] if p else None, "date": p[1][:10] if p else None,
                      "result_entry": post, "result_commit": r[0][:7] if r else None, "committed_before_result": before}
    json.dump(res, open(os.path.join(ROOT, "results/h2/prediction_commits.json"), "w"), indent=1)
    done = [v for v in res.values() if v["committed_before_result"] is not None]
    print(f"{len(res)} predictions; {len(done)} with results; committed first: {sum(v['committed_before_result'] for v in done)}; "
          f"same commit as the result: {sum(not v['committed_before_result'] for v in done)}")


if __name__ == "__main__":
    main()
