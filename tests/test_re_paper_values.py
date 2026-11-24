"""The RE1, RE2 and N1F-EXT numbers the paper prints, recomputed here straight from the result files.

paper_values.py builds them with its own helpers; this file sums the raw cells again so a change to either side shows up.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "docs", "paper"))


def load(name):
    return json.load(open(os.path.join(ROOT, "results", "h2", name)))


def pct(c, n):
    return f"{100 * c / n:.1f}%"


def V():
    import paper_values
    return paper_values.V


def test_re2_min_max_pooled():
    R, v = load("re2_one_chunk.json"), V()
    cells = [R[r][f"{d}|mm|passage|k10"] for r in ("ministral", "qwen") for d in ("MuSiQue", "2WikiMultihopQA", "NQ")]
    c, n = sum(x["changed"] for x in cells), sum(x["n"] for x in cells)
    assert v["re2_mm10"] == pct(c, n) and v["re2_mm10_c"] == f"{c:,}" and v["re2_mm10_n"] == f"{n:,}"
    assert v["re2_mm10_min"] == f"{100 * min(x['rate'] for x in cells):.1f}%"
    assert v["re2_mm10_max"] == f"{100 * max(x['rate'] for x in cells):.1f}%"


def test_re2_fixed_constants_change_nothing():
    R, v = load("re2_one_chunk.json"), V()
    cells = [c for r in ("ministral", "qwen") for k, c in R[r].items() if k.split("|")[1] == "sf"]
    assert len(cells) == 36 and sum(c["changed"] for c in cells) == 0
    assert v["re2_sf_n"] == f"{sum(c['n'] for c in cells):,}"


def test_re1_keyword_and_decoding_on_nq():
    R, v = load("re1_released.json"), V()
    for method, tag in (("keyword", "kw"), ("decoding-paper", "dp"), ("plurality", "pl")):
        for m in (5, 10):
            cs = [R[f"{method}|{r}|A-NQ|passage"][f"m{m}"] for r in ("ministral", "qwen")]
            assert v[f"re1_{tag}_anq{m}"] == pct(sum(c["changed"] for c in cs), sum(c["n"] for c in cs))


def test_re1_nq_rows_in_the_pipeline_table():
    import acl_tables
    R, tab = load("re1_released.json"), acl_tables.tab_pipelines()
    for r, name in (("ministral", "Ministral"), ("qwen", "Qwen")):
        x = R[f"plurality|{r}|A-NQ|passage"]
        row = [l for l in tab.splitlines() if l.startswith("NQ & ") and name in l]
        assert len(row) == 1
        cells = [c.strip() for c in row[0].rstrip(" \\").split("&")]
        assert cells[2] == f"{100 * x['found']:.1f}" and cells[3] == f"{100 * x['accuracy']:.1f}" and cells[4] == str(x["certified"])
        assert cells[8] == f"{100 * x['m10']['certified_attacker'] / x['certified']:.1f}"


def test_frontier_room_includes_the_fusion_pipelines():
    F, v = load("n1_frontier.json"), V()
    assert len(F) == 36
    for k in (10, 20):
        room = max(z["frontier_q"] - z["plurality_q"] for key, z in F.items() if key.endswith(f"|k{k}"))
        assert v[f"fr_room_{k}"] == f"{100 * room:.1f}"
