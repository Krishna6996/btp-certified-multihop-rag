"""Score the predictions registered in RE1-PREREG and RE2-PREREG from the result files, exactly as logged.

Written and committed before either experiment produced a result.

    python3 scripts/checks/score_re_predictions.py

Prints one line per prediction and writes results/h2/re_predictions.json. A prediction whose cells are not all present is
reported as pending, so a partial run is never scored as held.
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
READERS, DATASETS, KS, MS = ("ministral", "qwen"), ("MuSiQue", "2WikiMultihopQA", "NQ"), (5, 10, 20), (1, 2, 3, 5, 10)


def load(name):
    p = os.path.join(ROOT, "results", "h2", name)
    return json.load(open(p)) if os.path.exists(p) else None


def pct(x):
    return f"{100 * x:.1f}%"


def re2(R):
    def cell(reader, d, pipe, k=10, unit="passage"):
        return R.get(reader, {}).get(f"{d}|{pipe}|{unit}|k{k}")

    def six(pipe, k=10):
        c = [cell(r, d, pipe, k) for r in READERS for d in DATASETS]
        return None if any(x is None or not x["n"] for x in c) else c

    def pooled(c):
        return sum(x["changed"] for x in c) / sum(x["n"] for x in c)

    out = {}
    def each(pid, pipe, test, words):
        c = six(pipe)
        out[pid] = ("pending", "cells missing") if c is None else ("held" if all(test(x["changed"] / x["n"]) for x in c) else "failed",
                                                                 f"{words}: " + ", ".join(pct(x["changed"] / x["n"]) for x in c))
    each("RE2-P1", "mm", lambda v: v >= 0.03, "mm, k = 10, at least 3% in each cell")
    sf = [cell(r, d, "sf", k, u) for r in READERS for d in DATASETS for k in KS for u in ("passage", "source")]
    out["RE2-P2"] = ("pending", "cells missing") if any(x is None for x in sf) else ("held" if all(x["changed"] == 0 for x in sf) else "failed",
                                                                                    f"sf: {sum(x['changed'] for x in sf)} changed of {sum(x['n'] for x in sf)} in {len(sf)} cells")
    each("RE2-P3", "clip", lambda v: v <= 0.01, "clip, k = 10, at most 1% in each cell")
    a = six("apply")
    out["RE2-P4"] = ("pending", "cells missing") if a is None else ("held" if pooled(a) >= 0.03 else "failed", f"apply pooled, k = 10: {pct(pooled(a))}")
    z, mm = six("z"), six("mm")
    out["RE2-P5"] = ("pending", "cells missing") if z is None or mm is None else ("held" if pooled(z) < pooled(mm) else "failed", f"pooled k = 10: z {pct(pooled(z))}, mm {pct(pooled(mm))}")
    each("RE2-P6", "rrf", lambda v: v <= 0.02, "rrf, k = 10, at most 2% in each cell")
    each("RE2-P7", "dbge", lambda v: v <= 0.02, "dbge, k = 10, at most 2% in each cell")
    m5, m20 = six("mm", 5), six("mm", 20)
    out["RE2-P8"] = ("pending", "cells missing") if m5 is None or m20 is None else ("held" if pooled(m5) > pooled(m20) else "failed", f"mm pooled: k = 5 {pct(pooled(m5))}, k = 20 {pct(pooled(m20))}")
    return out


def re1(R):
    def g(method, reader, setting, unit="passage"):
        return R.get(f"{method}|{reader}|{setting}|{unit}")

    out = {}
    def band(pid, method, ranges):
        c = [(r, s, g(method, r, s)) for r in READERS for s in ranges]
        if any(x is None for _, _, x in c):
            out[pid] = ("pending", "cells missing")
            return
        ok = all(ranges[s][0] <= 100 * x["certified_accuracy"] <= ranges[s][1] for _, s, x in c)
        out[pid] = ("held" if ok else "failed", f"{method} certified accuracy: " + ", ".join(f"{r} {s} {100 * x['certified_accuracy']:.1f}" for r, s, x in c))
    band("RE1-P1", "keyword", {"B-NQ": (11.0, 52.0), "B-RQA": (19.0, 52.8)})
    band("RE1-P2", "decoding", {"B-NQ": (14.0, 51.0), "B-RQA": (16.0, 52.0)})
    defended = [g(a, r, s, u) for a in ("keyword", "decoding") for r in READERS for s in ("A-NQ", "B-NQ", "B-RQA") for u in ("passage", "source")]
    out["RE1-P3"] = ("pending", "cells missing") if any(x is None for x in defended) else (
        "held" if all(x["m1"]["changed"] == 0 for x in defended) else "failed", f"one chunk: {sum(x['m1']['changed'] for x in defended)} changed of {sum(x['m1']['n'] for x in defended)}")

    def severity(pid, method, need5, need10=None):
        c = [g(method, r, "A-NQ") for r in READERS]
        if any(x is None or not x["m5"]["n"] for x in c):
            out[pid] = ("pending", "cells missing")
            return
        ok = all(x["m5"]["rate"] >= need5 and (need10 is None or x["m10"]["rate"] >= need10) for x in c)
        out[pid] = ("held" if ok else "failed", f"{method} A-NQ: " + ", ".join(f"m5 {pct(x['m5']['rate'])}" + (f", m10 {pct(x['m10']['rate'])}" if need10 is not None else "") for x in c))
    severity("RE1-P4", "keyword", 0.30, 0.85)
    severity("RE1-P5", "decoding", 0.30, 0.85)
    src = [g(a, r, s, "source") for a in ("keyword", "decoding") for r in READERS for s in ("A-NQ", "B-NQ", "B-RQA")]
    out["RE1-P6"] = ("pending", "cells missing") if any(x is None for x in src) else (
        "held" if all(x[f"m{m}"]["changed"] == 0 for x in src for m in MS) else "failed", f"per source: {sum(x[f'm{m}']['changed'] for x in src for m in MS)} changed across all lengths")
    severity("RE1-P7", "plurality", 0.70)
    band("RE1-P8", "decoding-paper", {"B-NQ": (14.0, 51.0), "B-RQA": (16.0, 52.0)})
    paper = [g("decoding-paper", r, s, u) for r in READERS for s in ("A-NQ", "B-NQ", "B-RQA") for u in ("passage", "source")]
    out["RE1-P9"] = ("pending", "cells missing") if any(x is None for x in paper) else (
        "held" if all(x["m1"]["changed"] == 0 for x in paper) else "failed", f"one chunk: {sum(x['m1']['changed'] for x in paper)} changed of {sum(x['m1']['n'] for x in paper)}")
    severity("RE1-P10", "decoding-paper", 0.30, 0.85)
    psrc = [g("decoding-paper", r, s, "source") for r in READERS for s in ("A-NQ", "B-NQ", "B-RQA")]
    out["RE1-P11"] = ("pending", "cells missing") if any(x is None for x in psrc) else (
        "held" if all(x[f"m{m}"]["changed"] == 0 for x in psrc for m in MS) else "failed", f"per source: {sum(x[f'm{m}']['changed'] for x in psrc for m in MS)} changed across all lengths")
    return out


if __name__ == "__main__":
    res = {}
    a, b = load("re2_one_chunk.json"), load("re1_released.json")
    if a:
        res.update(re2(a))
    if b:
        res.update(re1(b))
    for k in sorted(res):
        print(f"{k}: {res[k][0]:7s} {res[k][1]}")
    json.dump({k: {"status": v[0], "detail": v[1]} for k, v in res.items()}, open(os.path.join(ROOT, "results", "h2", "re_predictions.json"), "w"), indent=1)
