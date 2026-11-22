"""A3: numbers in the abstract, introduction and conclusion must equal a table cell.

The paper prints results through \\val{name}, which build_main.py generates from saved outputs.
These tests read the generated files, so they fail if a claim drifts from the tables.
"""
import glob, os, re

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ACL = os.path.join(ROOT, "docs", "paper", "acl")
MAIN = os.path.join(ACL, "main.tex")

pytestmark = pytest.mark.skipif(not os.path.exists(os.path.join(ACL, "generated", "values.tex")), reason="the paper has not been built")


def values():
    out = {}
    for m in re.finditer(r"\\csname val@(\w+)\\endcsname\{(.*)\}", open(os.path.join(ACL, "generated", "values.tex")).read()):
        out[m.group(1)] = m.group(2).replace("\\%", "%").replace("\\_", "_")
    return out


def table_cells():
    cells = set()
    for f in glob.glob(os.path.join(ACL, "generated", "tab_*.tex")):
        body = "\n".join(l for l in open(f) if not l.startswith("%"))
        for tok in re.findall(r"\d[\d,]*(?:\.\d+)?", body):
            cells.add(tok)
            cells.add(tok.replace(",", ""))
    return cells


def part(src, start, end):
    i = src.index(start)
    return src[i: src.index(end, i)]


def front_and_back():
    src = open(MAIN).read()
    return {"abstract": part(src, r"\begin{abstract}", r"\end{abstract}"),
            "introduction": part(src, r"\section{Introduction}", r"\section{Background"),
            "conclusion": part(src, r"\section{Conclusion}", r"\section*{Limitations}")}


def test_every_value_in_abstract_intro_conclusion_is_a_table_cell():
    v, cells = values(), table_cells()
    missing = []
    for name, text in front_and_back().items():
        for key in re.findall(r"\\val\{(\w+)\}", text):
            x = v[key].rstrip("%")
            if x not in cells and x.replace(",", "") not in cells:
                missing.append((name, key, v[key]))
    assert not missing, missing


def test_no_typed_percentages_in_abstract_intro_conclusion():
    for name, text in front_and_back().items():
        bare = re.sub(r"\\val\{\w+\}", "", text)
        assert not re.search(r"\d\s*\\%", bare), f"a percentage is typed by hand in the {name}"


def test_every_value_used_is_defined():
    v = values()
    src = open(MAIN).read()
    assert not [k for k in re.findall(r"\\val\{(\w+)\}", src) if k not in v]


def test_no_em_or_en_dashes():
    src = open(MAIN).read()
    assert "\u2014" not in src and "\u2013" not in src
    assert not re.search(r"(?<!-)--(?!-)", re.sub(r"(?m)^%.*$", "", src))


def test_submission_is_anonymous():
    src = open(MAIN).read()
    for word in ("Krishna", "Goel", "2023EE", "Mukherjea", "Naman", "IIT", "Delhi", "Krishna6996"):
        assert word not in src, word
    assert r"\usepackage[review]{acl}" in src
