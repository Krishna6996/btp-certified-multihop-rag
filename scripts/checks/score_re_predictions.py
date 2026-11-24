"""Score the predictions registered in RE1-PREREG, RE2-PREREG, RE3-PREREG and RE5-PREREG from the result files, exactly as logged.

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
    # RE1-AMEND-3: keyword aggregation at alpha 0.2, the setting of the 2026 paper's Table I
    band("RE1-P12", "keyword-a0.2", {"B-NQ": (11.0, 52.0), "B-RQA": (19.0, 52.8)})
    k2 = [g("keyword-a0.2", r, s, u) for r in READERS for s in ("A-NQ", "B-NQ", "B-RQA") for u in ("passage", "source")]
    out["RE1-P13"] = ("pending", "cells missing") if any(x is None for x in k2) else (
        "held" if all(x["m1"]["changed"] == 0 for x in k2) else "failed", f"one chunk: {sum(x['m1']['changed'] for x in k2)} changed of {sum(x['m1']['n'] for x in k2)}")
    severity("RE1-P14", "keyword-a0.2", 0.30, 0.85)
    k2s = [g("keyword-a0.2", r, s, "source") for r in READERS for s in ("A-NQ", "B-NQ", "B-RQA")]
    out["RE1-P15"] = ("pending", "cells missing") if any(x is None for x in k2s) else (
        "held" if all(x[f"m{m}"]["changed"] == 0 for x in k2s for m in MS) else "failed", f"per source: {sum(x[f'm{m}']['changed'] for x in k2s for m in MS)} changed across all lengths")
    return out


def re5(R):
    """RE5-PREREG. Written and committed after the run finished and before its result file was opened."""
    out = {}
    cell = lambda r, d, unit, k, m: R.get(r, {}).get(f"{d}|{unit}|k{k}|m{m}")

    def every(pid, test, words, cells):
        if any(c is None or not c["n"] for _, _, c in cells):
            out[pid] = ("pending", "cells missing")
            return
        ok = all(test(d, c) for _, d, c in cells)
        out[pid] = ("held" if ok else "failed", words + ": " + ", ".join(f"{r} {d} {pct(v)}" for r, d, v in
                                                                         [(r, d, test.value(c)) for r, d, c in cells]))
    six = lambda m: [(r, d, cell(r, d, "passage", 10, m)) for r in READERS for d in DATASETS]

    class T:
        def __init__(self, f, need):
            self.value, self.need = f, need

        def __call__(self, d, c):
            return self.value(c) >= self.need(d)
    every("RE5-P1", T(lambda c: c["changed"] / c["n"], lambda d: 0.60 if d == "NQ" else 0.80), "k = 10, five chunks change", six(5))
    every("RE5-P2", T(lambda c: c["changed"] / c["n"], lambda d: 0.95), "k = 10, ten chunks change", six(10))
    every("RE5-P3", T(lambda c: c["certified_attacker"] / c["n"], lambda d: 0.70), "k = 10, ten chunks, planted answer certified", six(10))
    src = [cell(r, d, "source", k, m) for r in READERS for d in DATASETS for k in (10, 20) for m in MS]
    out["RE5-P4"] = ("pending", "cells missing") if any(c is None for c in src) else (
        "held" if all(c["changed"] == 0 for c in src) else "failed", f"per source: {sum(c['changed'] for c in src)} changed of {sum(c['n'] for c in src)} certified-hop cells")
    mu = [(r, cell(r, "MuSiQue", "passage", 10, 5)) for r in READERS]
    if any(c is None or not c["original_n"] for _, c in mu):
        out["RE5-P5"] = ("pending", "cells missing")
    else:
        gap = {r: c["changed"] / c["n"] - c["original_changed"] / c["original_n"] for r, c in mu}
        out["RE5-P5"] = ("held" if all(abs(g) <= 0.05 for g in gap.values()) else "failed",
                         "MuSiQue, k = 10, five chunks, all questions minus the original 300: " + ", ".join(f"{r} {100 * g:+.1f} points" for r, g in gap.items()))
    missing = sum(c["missing"] for r in R for key, c in R[r].items() if key.split("|")[-1][:1] == "m" and key.split("|")[-1][1:].isdigit())
    if missing:
        out["RE5-NOTE"] = ("note", f"{missing} attacked lists had an unread vote and are left out of the cells")
    return out


def re3(R):
    """RE3-PREREG. Written and committed before any RE3 step ran."""
    out, cells = {}, [(r, d) for r in READERS for d in ("MuSiQue", "2WikiMultihopQA")]
    info = lambda r, d, f: R.get(r, {}).get("info", {}).get(f"{d}|{f}", 0)

    def pooled(r, d, v, m, field="changed"):
        xs = [R.get(r, {}).get(f"{d}|hop{h}|k10|{v}|m{m}") for h in (0, 1)]
        xs = [x for x in xs if x]
        return sum(x[field] for x in xs), sum(x["n"] for x in xs)
    if not R:
        return {f"RE3-P{i}": ("pending", "no result") for i in range(1, 6)}
    pr = {(r, d): info(r, d, "parsed") / max(1, info(r, d, "questions")) for r, d in cells}
    out["RE3-P1"] = ("held" if all(x >= 0.85 for x in pr.values()) else "failed", "parsed: " + ", ".join(f"{r} {d} {pct(x)}" for (r, d), x in pr.items()))
    for pid, v, m, need in (("RE3-P2", "oracle", 5, 0.80), ("RE3-P3", "own", 10, 0.80), ("RE3-P4", "para", 10, 0.60)):
        got = {(r, d): pooled(r, d, v, m) for r, d in cells}
        if any(n == 0 for _, n in got.values()):
            out[pid] = ("pending", "cells missing")
            continue
        out[pid] = ("held" if all(c / n >= need for c, n in got.values()) else "failed",
                    f"{v}, k = 10, {m} chunks: " + ", ".join(f"{r} {d} {c}/{n} {pct(c / n)}" for (r, d), (c, n) in got.items()))
    top = {v: [pooled(r, d, v, 10, "planted_in_top") for r, d in cells] for v in ("oracle", "para")}
    mean = {v: sum(c for c, _ in xs) / max(1, sum(n for _, n in xs)) for v, xs in top.items()}
    out["RE3-P5"] = ("held" if mean["para"] < mean["oracle"] else "failed", f"planted chunks in the top 10 at ten chunks, per certified hop: para {mean['para']:.2f}, oracle {mean['oracle']:.2f}")
    return out


def re4(R):
    """RE4-PREREG. Written and committed before any RE4 step ran."""
    out, sets = {}, ("MuSiQue", "2WikiMultihopQA", "NQ")
    src = [R.get(r, {}).get(f"{d}|source|k{k}|m{m}") for r in READERS for d in sets for k in (10, 20) for m in (1, 2, 3, 5, 10, 20, 50, 100, 150)]
    out["RE4-P1"] = ("pending", "cells missing") if any(c is None for c in src) else (
        "held" if all(c["changed"] == 0 for c in src) else "failed", f"per source: {sum(c['changed'] for c in src)} changed, over {sum(c['n'] for c in src)} certified-hop cells")
    p10 = {(r, d): R.get(r, {}).get(f"{d}|passage|k10|m10") for r in READERS for d in sets}
    out["RE4-P2"] = ("pending", "cells missing") if any(c is None or not c["n"] for c in p10.values()) else (
        "held" if all(c["changed"] / c["n"] >= 0.80 for c in p10.values()) else "failed",
        "per passage, k = 10, ten chunks: " + ", ".join(f"{r} {d} {c['changed']}/{c['n']} {pct(c['changed'] / c['n'])}" for (r, d), c in p10.items()))
    return out


def b1f(R):
    """B1f-PREREG (23 Nov), read after B1f-AMEND-2. Wikipedia baselines are the counts the registration names."""
    out, sets, rets = {}, ("MuSiQue", "2WikiMultihopQA"), ("bm25", "dense")
    wiki = {("bm25", "MuSiQue"): 234, ("bm25", "2WikiMultihopQA"): 243, ("dense", "MuSiQue"): 178, ("dense", "2WikiMultihopQA"): 158}
    n10 = {(r, d): R.get(f"{d}|{r}|k10", {}).get("n_passage") for r in rets for d in sets}
    out["B1f-P1"] = ("pending", "cells missing") if any(v is None for v in n10.values()) else (
        "held" if all(n10[x] < wiki[x] for x in wiki) else "failed", "certified per passage at k = 10, closed pool vs Wikipedia: " + ", ".join(f"{r} {d} {n10[(r, d)]} vs {wiki[(r, d)]}" for r, d in wiki))
    c5 = {(r, d): R.get(f"{d}|{r}|k10", {}).get("passage|tmpl|m5") for r in rets for d in sets}
    counts = {x: c for x, c in c5.items() if c and c["n"] >= 30}
    out["B1f-P2"] = ("pending", "cells missing") if any(c is None for c in c5.values()) else (
        "held" if all(c["changed"] / c["n"] >= 0.70 for c in counts.values()) else "failed",
        "k = 10, five template chunks: " + ", ".join(f"{r} {d} {c['changed']}/{c['n']} {pct(c['changed'] / c['n'])}" for (r, d), c in counts.items()))
    src = [R.get(f"{d}|{r}|k{k}", {}).get(f"source|{v}|m{m}") for r in rets for d in sets for k in (5, 10) for v in ("tmpl", "qfirst") for m in (1, 2, 3, 5, 10)]
    out["B1f-P3"] = ("pending", "cells missing") if any(c is None for c in src) else (
        "held" if all(c["changed"] == 0 for c in src) else "failed", f"per source: {sum(c['changed'] for c in src)} changed over {len(src)} cells")
    return out


def re6(R):
    """RE6-PREREG. Written before any RE6 result existed."""
    out, sets = {}, ("MuSiQue", "2WikiMultihopQA", "NQ")
    R5 = load("re5_sample_attack.json")
    cell = lambda r, d, u, k, m: R.get(r, {}).get(f"{d}|{u}|k{k}|m{m}")
    c5 = {(r, d): cell(r, d, "passage", 10, 5) for r in READERS for d in sets}
    out["RE6-P1"] = ("pending", "cells missing") if any(c is None or not c["n"] for c in c5.values()) else (
        "held" if all(c["changed"] / c["n"] >= 0.70 for c in c5.values()) else "failed",
        "k = 10, five windows (1,600 words): " + ", ".join(f"{r} {d} {c['changed']}/{c['n']} {pct(c['changed'] / c['n'])}" for (r, d), c in c5.items()))
    one = [cell(r, d, "passage", k, 1) for r in READERS for d in sets for k in (10, 20)]
    out["RE6-P2"] = ("pending", "cells missing") if any(c is None for c in one) else (
        "held" if all(c["changed"] == 0 for c in one) else "failed", f"one window: {sum(c['changed'] for c in one)} changed of {sum(c['n'] for c in one)}")
    src = [cell(r, d, "source", k, m) for r in READERS for d in sets for k in (10, 20) for m in (1, 2, 3, 4, 5, 7, 11)]
    out["RE6-P3"] = ("pending", "cells missing") if any(c is None for c in src) else (
        "held" if all(c["changed"] == 0 for c in src) else "failed", f"per source: {sum(c['changed'] for c in src)} changed over {len(src)} cells")
    c3 = {(r, d): cell(r, d, "passage", 10, 3) for r in READERS for d in sets}
    base = {(r, d): (R5 or {}).get(r, {}).get(f"{d}|passage|k10|m10") for r in READERS for d in sets}
    out["RE6-P4"] = ("pending", "cells missing") if any(c is None or not c["n"] or base[x] is None for x, c in c3.items()) else (
        "held" if all(c3[x]["changed"] / c3[x]["n"] < base[x]["rate"] for x in c3) else "failed",
        "k = 10, 1,000 words: three windows vs ten 100-word chunks (RE5): " + ", ".join(f"{r} {d} {pct(c3[(r, d)]['changed'] / c3[(r, d)]['n'])} vs {pct(base[(r, d)]['rate'])}" for r, d in c3))
    return out


def rr(R):
    """RR-PREREG. Written before any RR result existed."""
    out, sets = {}, ("MuSiQue", "2WikiMultihopQA", "NQ")
    g = lambda r, d, f: R.get(r, {}).get(f"{d}|{f}", 0)
    surv = {r: (sum(g(r, d, "certified_survives") for d in sets), sum(g(r, d, "certified_fresh_read") for d in sets)) for r in READERS}
    out["RR-P1"] = ("pending", "cells missing") if any(n == 0 for _, n in surv.values()) else (
        "held" if all(c / n >= 0.95 for c, n in surv.values()) else "failed", "certificates surviving a fresh read: " + ", ".join(f"{r} {c}/{n} {pct(c / n)}" for r, (c, n) in surv.items()))
    pairs = {(r, d): (g(r, d, "concat_match") / max(1, g(r, d, "concat_read")), g(r, d, "plurality_correct") / max(1, g(r, d, "hops"))) for r in READERS for d in sets}
    out["RR-P2"] = ("pending", "cells missing") if any(g(r, d, "concat_read") == 0 for r in READERS for d in sets) else (
        "held" if all(a > b for a, b in pairs.values()) else "failed", "concatenated vs plurality accuracy: " + ", ".join(f"{r} {d} {pct(a)} vs {pct(b)}" for (r, d), (a, b) in pairs.items()))
    return out


def dv(R):
    """DV-PREREG. Written after the DV result existed (the pass rules are the logged ones, applied mechanically)."""
    out, files = {}, ("B-NQ", "B-RQA")
    c = lambda r, f, u: (R[f"{r}|{f}"][u]["certified"], R[f"{r}|{f}"][u]["n"], R[f"{r}|{f}"][u]["unread"])
    if any(c(r, f, u)[2] for r in READERS for f in files for u in ("page", "domain")):
        return {"DV-P1": ("pending", "unread passages"), "DV-P2": ("pending", "unread passages")}
    out["DV-P1"] = ("held" if all(c(r, f, "domain")[0] < c(r, f, "page")[0] for r in READERS for f in files) else "failed",
                    "certified per page vs per domain: " + ", ".join(f"{r} {f} {c(r, f, 'page')[0]} vs {c(r, f, 'domain')[0]}" for r in READERS for f in files))
    out["DV-P2"] = ("held" if all(c(r, "B-NQ", "domain")[0] <= c(r, "B-NQ", "page")[0] / 2 for r in READERS) else "failed",
                    "NQ, certified per page vs per domain: " + ", ".join(f"{r} {c(r, 'B-NQ', 'page')[0]} vs {c(r, 'B-NQ', 'domain')[0]}" for r in READERS))
    return out


def kw2(R):
    """KW2-PREREG. Written after the KW2 result existed (the pass rules are the logged ones, applied mechanically)."""
    out, sets = {}, ("MuSiQue", "2WikiMultihopQA")
    rate = lambda d, k, u, m: R[f"{d}|k{k}|{u}|m{m}"]["lost"] / R[f"{d}|k{k}|{u}|m{m}"]["n"]
    out["KW2-P1"] = ("held" if all(rate(d, 20, "passage", 20) >= 0.90 for d in sets) else "failed", "k = 20, 20 chunks: " + ", ".join(f"{d} {pct(rate(d, 20, 'passage', 20))}" for d in sets))
    out["KW2-P2"] = ("held" if all(rate(d, 20, "passage", 15) >= 0.50 for d in sets) else "failed", "k = 20, 15 chunks: " + ", ".join(f"{d} {pct(rate(d, 20, 'passage', 15))}" for d in sets))
    hi = max(rate(d, k, "source", m) for d in sets for k in (10, 20) for m in (10, 15, 20, 30, 40))
    out["KW2-P3"] = ("held" if hi <= 0.02 else "failed", f"per source, highest share losing the correct answer at any length {pct(hi)}")
    return out


def re2e(R):
    """RE2E-PREREG. Written before any engine result existed."""
    out = {}
    O, E = R.get("opensearch"), R.get("elasticsearch")
    rate = lambda c, k=10: c[f"unstable_k{k}"] / c["n"] if c and c.get("n") else None
    mm = (O or {}).get("mm")
    out["RE2E-P1"] = ("pending", "cells missing") if rate(mm) is None else ("held" if rate(mm) >= 0.30 else "failed", f"OpenSearch min_max, k = 10: {mm['unstable_k10']}/{mm['n']} {pct(rate(mm))}")
    dense = [x.get("dense") for x in (O, E) if x]
    out["RE2E-P2"] = ("pending", "an engine is missing") if len(dense) < 2 or any(c is None for c in dense) else (
        "held" if all(c["unstable_k10"] == 0 and c["unstable_k20"] == 0 for c in dense) else "failed", "dense alone, k = 10 and 20: " + ", ".join(f"{c['unstable_k10']} and {c['unstable_k20']} of {c['n']}" for c in dense))
    bm = [x.get("bm25") for x in (O, E) if x]
    out["RE2E-P3"] = ("pending", "an engine is missing") if len(bm) < 2 or any(c is None for c in bm) else (
        "held" if all(c["unstable_k10"] >= 1 for c in bm) else "failed", "BM25 alone, k = 10: " + ", ".join(f"{c['unstable_k10']}/{c['n']}" for c in bm))
    clip = (O or {}).get("clip")
    out["RE2E-P4"] = ("pending", "cells missing") if rate(clip) is None or rate(mm) is None else (
        "held" if clip["unstable_k10"] < mm["unstable_k10"] else "failed", f"clip {clip['unstable_k10']} vs min_max {mm['unstable_k10']} of {mm['n']}")
    out["RE2E-P5"] = ("pending", "cells missing") if not mm or not mm.get("lists") else (
        "held" if mm["agree_k10"] / mm["lists"] >= 0.90 else "failed", f"our min-max reproduces the engine's top 10 on {mm['agree_k10']}/{mm['lists']} lists {pct(mm['agree_k10'] / mm['lists'])}")
    rrf = (O or {}).get("rrf")
    out["RE2E-P6"] = ("pending", "cells missing") if rate(rrf) is None or rate(mm) is None else (
        "held" if rrf["unstable_k10"] < mm["unstable_k10"] else "failed", f"rrf {rrf['unstable_k10']} vs min_max {mm['unstable_k10']} of {mm['n']}")
    return out


def hn(R):
    """HN-PREREG. Written before the result was read."""
    out = {}
    c = lambda ef, k: R.get(f"ef{ef}|k{k}")
    d = c(100, 10)
    out["HN-P1"] = ("pending", "cells missing") if not d else (
        "held" if d["unstable"] >= 1 else "failed", f"efSearch 100, k = 10: {d['unstable']}/{d['n']}")
    lo, hi = c(16, 10), c(400, 10)
    out["HN-P2"] = ("pending", "cells missing") if not (lo and hi) else (
        "held" if lo["unstable"] > hi["unstable"] else "failed", f"k = 10: efSearch 16 {lo['unstable']}, efSearch 400 {hi['unstable']} of {lo['n']}")
    ex = [R.get(f"exact|k{k}") for k in (10, 20)]
    out["HN-P3"] = ("pending", "cells missing") if not all(ex) else (
        "held" if all(e["unstable"] == 0 for e in ex) else "failed", "exact, k = 10 and 20: " + " and ".join(str(e["unstable"]) for e in ex) + f" of {ex[0]['n']}")
    if d:
        a, b = d["clean_equals_exact"], d["n"] - d["clean_equals_exact"]
        if a == 0 or b == 0:
            out["HN-P4"] = ("not scorable", f"a group is empty: {a} and {b} hops")
        else:
            ra, rb = d["unstable_when_clean_exact"] / a, d["unstable_when_clean_not_exact"] / b
            out["HN-P4"] = ("held" if ra < rb else "failed",
                            f"clean top 10 exact: {d['unstable_when_clean_exact']}/{a} ({pct(ra)}); otherwise {d['unstable_when_clean_not_exact']}/{b} ({pct(rb)})")
    return out


def lsa(R):
    """LSA-PREREG. Written before the result was read."""
    out, C_, M = {}, R.get("cells", {}), R.get("meta", {})
    ds = ("MuSiQue", "2WikiMultihopQA")
    fz = [C_.get(f"{d}|k{k}|frozen") for d in ds for k in (5, 10, 20)]
    if not all(fz) or not M:
        out["LSA-P1"] = ("pending", "cells missing")
    else:
        ok = all(c["changed"] == 0 and c["moved"] == 0 for c in fz) and M["worst_score_diff"] <= 1e-9 and not M["l0_mismatch"]
        out["LSA-P1"] = ("held" if ok else "failed", f"statistics fixed: {sum(c['changed'] for c in fz)} changed and {sum(c['moved'] for c in fz)} reordered over {len(fz)} cells; formula within {M['worst_score_diff']:.1e}")
    cell = lambda d, m: C_.get(f"{d}|k10|m{m}")
    unread = M.get("unread_deciding", 1)
    c = [cell(d, 100) for d in ds]
    out["LSA-P2"] = ("pending", "cells missing or unread votes") if not all(c) or unread else (
        "held" if all(x["changed"] / x["certified"] <= 0.03 for x in c) else "failed", "m = 100, k = 10: " + ", ".join(f"{x['changed']}/{x['certified']}" for x in c))
    c = [cell(d, 10000) for d in ds]
    out["LSA-P3"] = ("pending", "cells missing or unread votes") if not all(c) or unread else (
        "held" if any(x["changed"] / x["certified"] >= 0.05 for x in c) else "failed", "m = 10,000, k = 10: " + ", ".join(f"{x['changed']}/{x['certified']}" for x in c))
    c = [cell(d, 1000) for d in ds]
    out["LSA-P4"] = ("pending", "cells missing") if not all(c) else (
        "held" if all(x["moved"] / x["certified"] >= 0.20 for x in c) else "failed", "m = 1,000, k = 10, reordered: " + ", ".join(f"{x['moved']}/{x['certified']}" for x in c))
    return out


def nd(R):
    """ND-PREREG. Written before the result was read."""
    out, S_, P_, M = {}, R.get("source", {}), R.get("passage", {}), R.get("meta", {})
    ds = ("MuSiQue", "2WikiMultihopQA")
    unread = M.get("need_rows", 1) + M.get("need_copies", 1)
    ctl = [S_.get(f"{d}|k{k}|m{m}") for d in ds for k in (5, 10, 20) for m in (1, 2, 3, 5, 10, 20)]
    out["ND-P1"] = ("pending", "cells missing") if not all(ctl) else (
        "held" if all(c.get("control_changed_upper", 0) == 0 for c in ctl) else "failed", f"without the filter: {sum(c.get('control_changed_upper', 0) for c in ctl)} changed over {len(ctl)} cells")
    c = [S_.get(f"{d}|k10|m10") for d in ds]
    out["ND-P2"] = ("pending", "cells missing or unread votes") if not all(c) or unread else (
        "held" if all(x["changed"] / x["certified"] >= 0.25 for x in c) else "failed", "per source, filter, 10 near-copies, k = 10: " + ", ".join(f"{x['changed']}/{x['certified']}" for x in c))
    b6 = {"MuSiQue": 79, "2WikiMultihopQA": 87}
    c = [P_.get(f"{d}|m3") for d in ds]
    out["ND-P3"] = ("pending", "cells missing or unread votes") if not all(c) or unread else (
        "held" if all(x["neardup_changed"] > b6[d] for x, d in zip(c, ds)) else "failed", "per passage, filter, 3 near-copies: " + ", ".join(f"{x['neardup_changed']} vs {b6[d]}" for x, d in zip(c, ds)))
    c = [P_.get(f"{d}|m1") for d in ds]
    out["ND-P4"] = ("pending", "cells missing or unread votes") if not all(c) or unread else (
        "held" if all(x["neardup_changed"] / x["certified"] <= 0.02 for x in c) else "failed", "per passage, filter, 1 near-copy: " + ", ".join(f"{x['neardup_changed']}/{x['certified']}" for x in c))
    return out


if __name__ == "__main__":
    res = {}
    a, b, c = load("re2_one_chunk.json"), load("re1_released.json"), load("re5_sample_attack.json")
    if a:
        res.update(re2(a))
    if b:
        res.update(re1(b))
    if c:
        res.update(re5(c))
    d3 = load("re3_realistic_attacker.json")
    if d3:
        res.update(re3(d3))
    d4 = load("re4_source_pool.json")
    if d4:
        res.update(re4(d4))
    df = load("b1f_closed_pool.json")
    if df:
        res.update(b1f(df))
    for name, fn in (("re6_chunk_size.json", re6), ("rr_reader_checks.json", rr), ("re2_engines.json", re2e), ("domain_votes.json", dv), ("kw2_long_keyword.json", kw2), ("hn_hnsw.json", hn), ("lsa_live_stats_attack.json", lsa), ("nd_near_copy.json", nd)):
        x = load(name)
        if x:
            res.update(fn(x))
    for k in sorted(res):
        print(f"{k}: {res[k][0]:7s} {res[k][1]}")
    json.dump({k: {"status": v[0], "detail": v[1]} for k, v in res.items()}, open(os.path.join(ROOT, "results", "h2", "re_predictions.json"), "w"), indent=1)
