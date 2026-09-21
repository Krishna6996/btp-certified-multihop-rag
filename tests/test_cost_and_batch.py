"""Logic tests for cost estimation and batch bookkeeping. No API calls."""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from btp.cost import estimate, preflight, Ledger, PRICES, BATCH_DISCOUNT
from btp import batch as B


def test_batch_is_exactly_half():
    std = estimate("claude-sonnet-5", 1000, 1000, 100, batch=False)
    bat = estimate("claude-sonnet-5", 1000, 1000, 100, batch=True)
    assert abs(bat.total_usd - std.total_usd * BATCH_DISCOUNT) < 1e-9


def test_estimate_matches_hand_arithmetic():
    # 1M input tokens, 0 output, sonnet-5 at $2/1M, standard pricing
    e = estimate("claude-sonnet-5", 1_000_000, 1, 0, batch=False)
    assert abs(e.input_usd - 2.00) < 1e-9
    assert e.output_usd == 0.0


def test_unknown_model_raises_rather_than_guessing():
    try:
        estimate("claude-made-up-9", 10, 10, 10)
    except KeyError as e:
        assert "no cached price" in str(e)
    else:
        raise AssertionError("should have raised")


def test_preflight_blocks_over_cap():
    e = estimate("claude-opus-5", 10_000_000, 100, 100, batch=False)
    try:
        preflight(e, cap_usd=1.0)
    except RuntimeError as err:
        assert "EXCEEDS CAP" in str(err)
    else:
        raise AssertionError("preflight should have refused")


def test_preflight_allows_override():
    e = estimate("claude-opus-5", 10_000_000, 100, 100, batch=False)
    preflight(e, cap_usd=1.0, override=True)   # must not raise


def test_ledger_accumulates_and_reports():
    with tempfile.TemporaryDirectory() as d:
        led = Ledger(os.path.join(d, "spend.jsonl"))
        usage = {"input_tokens": 1_000_000, "output_tokens": 0,
                 "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}
        led.record("claude-sonnet-5", usage, tag="ea1", batch=False)
        assert abs(led.total() - 2.00) < 1e-9
        led.record("claude-sonnet-5", usage, tag="ea1", batch=True)
        assert abs(led.total() - 3.00) < 1e-9   # second call at half price
        assert "ea1" in led.report()


def test_ledger_prices_cache_reads_at_a_tenth():
    with tempfile.TemporaryDirectory() as d:
        led = Ledger(os.path.join(d, "s.jsonl"))
        led.record("claude-sonnet-5",
                   {"input_tokens": 0, "output_tokens": 0,
                    "cache_read_input_tokens": 1_000_000,
                    "cache_creation_input_tokens": 0},
                   tag="c", batch=False)
        assert abs(led.total() - 0.20) < 1e-9


# ------------------------------- batch ----------------------------------

def test_chunk_covers_without_overlap():
    calls = [B.BatchCall(f"id{i}", "p") for i in range(250)]
    chunks = list(B.chunk(calls, size=100))
    assert [len(c) for c in chunks] == [100, 100, 50]
    ids = [c.custom_id for ch in chunks for c in ch]
    assert len(set(ids)) == 250


def test_failure_report_refuses_to_hide_failures():
    outs = {
        "a": B.BatchOutcome("a", "ok", "succeeded"),
        "b": B.BatchOutcome("b", None, "errored", error="invalid_request"),
        "c": B.BatchOutcome("c", None, "expired"),
    }
    rep = B.failure_report(outs)
    assert "2/3" in rep
    assert "Do not score them as abstentions" in rep

    clean = {"a": B.BatchOutcome("a", "ok", "succeeded")}
    assert "all 1 requests succeeded" in B.failure_report(clean)


def test_save_and_load_roundtrip_keyed_by_custom_id():
    outs = {
        "x|1|0|3|clean": B.BatchOutcome("x|1|0|3|clean", "Paris", "succeeded"),
        "x|1|1|0|clean": B.BatchOutcome("x|1|1|0|clean", None, "errored", error="e"),
    }
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "b.jsonl")
        B.save(p, outs)
        back = B.load(p)
        assert set(back) == set(outs)
        assert back["x|1|0|3|clean"].text == "Paris"
        assert back["x|1|1|0|clean"].text is None    # failure stays None, not ""
