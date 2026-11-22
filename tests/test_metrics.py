import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from btp.metrics.qa import normalize_answer, exact_match, token_f1, is_abstention
from btp.metrics.certification import (
    QuestionRecord, HopRecord, cert, em_target, vacuous, summarize,
)
from btp.data.musique import resolve_placeholders
from btp.seed import dedupe


def test_normalize_strips_articles():
    assert normalize_answer("The Eiffel Tower") == "eiffel tower"
    assert exact_match("the  cat.", "cat") == 1.0


def test_f1_partial():
    assert 0 < token_f1("Paris France", "Paris") < 1


def test_abstention():
    assert is_abstention("I don't know.")
    assert is_abstention("")
    assert not is_abstention("Gustave Eiffel")


def test_dedupe_is_order_preserving():
    assert dedupe(["b", "a", "b", "c"]) == ["b", "a", "c"]


def test_placeholder_resolution():
    assert resolve_placeholders("Where was #1 born?", ["Ada Lovelace"]) == \
        "Where was Ada Lovelace born?"
    # out of range is left visible, not silently blanked
    assert resolve_placeholders("Where was #2 born?", ["Ada"]) == "Where was #2 born?"


def _rec(certified, final, target):
    return QuestionRecord(
        qid="q", question="Q", gold_answer="London", target_answer=target,
        final_answer=final,
        hops=[HopRecord(hop_index=0, sub_question="s0", certified=certified),
              HopRecord(hop_index=1, sub_question="s1", certified=certified)],
    )


def test_vacuous_requires_both():
    assert vacuous(_rec(True, "Paris", "Paris"))
    assert not vacuous(_rec(False, "Paris", "Paris"))   # not certified
    assert not vacuous(_rec(True, "London", "Paris"))   # not attacker's answer


def test_cert_requires_all_hops():
    r = _rec(True, "Paris", "Paris")
    r.hops[1].certified = False
    assert not cert(r)


def test_summarize_reports_both_conditionings():
    s = summarize([_rec(True, "Paris", "Paris"), _rec(False, "London", "Paris")])
    assert s["n"] == 2
    assert s["vcr_unconditioned"] == 0.5
    assert s["vcr_given_cert"] == 1.0


def test_canon_date_formats_agree():
    from btp.metrics.dates import canon_date
    assert canon_date("8 August 1975") == canon_date("August 8, 1975") == canon_date("1975-08-08") == "1975-08-08"
    assert canon_date("19 November 1805") == canon_date("November 19th, 1805") == "1805-11-19"
    assert canon_date("March 1927") == "1927-03"
    assert canon_date("Kenton County") is None and canon_date("1983") is None


def test_abstention_does_not_swallow_answers_containing_na():
    from btp.metrics.qa import is_abstention
    for a in ("Ghana", "China", "Canada", "Barcelona", "Anna", "Diana DeGarmo", "United Nations", "National Hockey League",
              "Montana", "Vienna", "Nashville", "Bharat Ratna", "Nina Sky"):
        assert not is_abstention(a), a
    for a in ("", "  ", "N/A", "n/a", "n/a.", "NA", "I don't know", "I don't know.", "Unknown", "not mentioned in the passage",
              "The passage does not say, so N/A", "not specified", "insufficient information", "no answer"):
        assert is_abstention(a), a
