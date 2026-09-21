"""Cost estimation and a spend ledger for API-backed experiments.

Two jobs:
  1. PREFLIGHT. Estimate what a run will cost BEFORE spending, from real token
     counts via the count_tokens endpoint, and refuse to proceed past a cap.
  2. LEDGER. Append every call's actual usage to a JSONL so spend is auditable
     after the fact rather than inferred from a dashboard.

Prices below are Anthropic first-party API rates, USD per million tokens, as
documented on 2026-06-24. THEY ARE A CACHED SNAPSHOT. Re-verify before relying
on a budget plan; a price change invalidates every estimate in this file.

Batch API is 50% of standard on all token usage.
Cache reads are ~0.1x input, cache writes ~1.25x input.

NOTE ON CACHING AND ISOLATION. Prompt caching does NOT help the isolated
generation calls, and that is not an oversight. Isolate-then-aggregate requires
each group to see only its own passages; a cached prefix containing all
retrieved passages would put them all in the model's context and destroy the
security property the certificate rests on. So isolation is inherently
cache-hostile and pays k-fold inference cost. RAGSentinel criticises RobustRAG
on exactly this axis. Worth a sentence in the paper.
"""
import json
import os
from dataclasses import dataclass, asdict
from typing import Dict, Optional

# USD per 1M tokens: (input, output)
PRICES: Dict[str, tuple] = {
    "claude-fable-5-1": (10.00, 50.00),
    "claude-opus-5": (5.00, 25.00),
    "claude-opus-4-8": (5.00, 25.00),
    "claude-sonnet-5": (2.00, 10.00),
    "claude-sonnet-4-6": (3.00, 15.00),
    "claude-haiku-4-5": (1.00, 5.00),
}

BATCH_DISCOUNT = 0.5
CACHE_READ_MULT = 0.1
CACHE_WRITE_MULT = 1.25


@dataclass
class Estimate:
    model: str
    n_calls: int
    input_tokens_per_call: int
    output_tokens_per_call: int
    batch: bool
    input_usd: float
    output_usd: float
    total_usd: float

    def pretty(self) -> str:
        mode = "batch (50% off)" if self.batch else "standard"
        return (
            f"{self.model}, {mode}\n"
            f"  calls              : {self.n_calls:,}\n"
            f"  tokens/call        : {self.input_tokens_per_call} in, "
            f"{self.output_tokens_per_call} out\n"
            f"  total tokens       : {self.n_calls * self.input_tokens_per_call:,} in, "
            f"{self.n_calls * self.output_tokens_per_call:,} out\n"
            f"  cost               : ${self.input_usd:.2f} in + "
            f"${self.output_usd:.2f} out = ${self.total_usd:.2f}"
        )


def estimate(model: str, n_calls: int, input_tokens_per_call: int,
             output_tokens_per_call: int, batch: bool = True) -> Estimate:
    if model not in PRICES:
        raise KeyError(
            f"no cached price for {model!r}. Known: {sorted(PRICES)}. "
            "Look the price up rather than guessing, then add it here."
        )
    pin, pout = PRICES[model]
    mult = BATCH_DISCOUNT if batch else 1.0
    iu = (n_calls * input_tokens_per_call / 1e6) * pin * mult
    ou = (n_calls * output_tokens_per_call / 1e6) * pout * mult
    return Estimate(model, n_calls, input_tokens_per_call, output_tokens_per_call,
                    batch, iu, ou, iu + ou)


def preflight(est: Estimate, cap_usd: float, override: bool = False) -> None:
    """Refuse to spend past `cap_usd` unless explicitly overridden.

    Raises RuntimeError rather than warning, because a warning in a batch script
    is a warning nobody reads until the credits are gone.
    """
    print(est.pretty())
    if est.total_usd <= cap_usd:
        print(f"  within cap of ${cap_usd:.2f}. proceeding.")
        return
    msg = (f"\nESTIMATE ${est.total_usd:.2f} EXCEEDS CAP ${cap_usd:.2f}.\n"
           f"Options: lower --n, use a cheaper model, enable --batch, or pass\n"
           f"--i-accept-the-cost to override. Not spending.")
    if not override:
        raise RuntimeError(msg)
    print(msg.replace("Not spending.", "Override set. Spending anyway."))


class Ledger:
    """Append-only record of actual usage. Spend is measured, never assumed."""

    def __init__(self, path: str):
        self.path = path
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)

    def record(self, model: str, usage, tag: str = "", batch: bool = False) -> float:
        """`usage` is a response.usage object or a dict with the same fields."""
        g = (lambda k: getattr(usage, k, None)) if not isinstance(usage, dict) \
            else (lambda k: usage.get(k))
        inp = g("input_tokens") or 0
        out = g("output_tokens") or 0
        cr = g("cache_read_input_tokens") or 0
        cw = g("cache_creation_input_tokens") or 0

        pin, pout = PRICES.get(model, (0.0, 0.0))
        mult = BATCH_DISCOUNT if batch else 1.0
        usd = mult * (
            (inp / 1e6) * pin
            + (out / 1e6) * pout
            + (cr / 1e6) * pin * CACHE_READ_MULT
            + (cw / 1e6) * pin * CACHE_WRITE_MULT
        )
        row = {"tag": tag, "model": model, "batch": batch,
               "input_tokens": inp, "output_tokens": out,
               "cache_read": cr, "cache_write": cw, "usd": usd}
        with open(self.path, "a") as f:
            f.write(json.dumps(row) + "\n")
        return usd

    def total(self) -> float:
        if not os.path.exists(self.path):
            return 0.0
        with open(self.path) as f:
            return sum(json.loads(l)["usd"] for l in f if l.strip())

    def report(self) -> str:
        if not os.path.exists(self.path):
            return "no spend recorded"
        by_tag: Dict[str, float] = {}
        n = 0
        with open(self.path) as f:
            for line in f:
                if not line.strip():
                    continue
                r = json.loads(line)
                by_tag[r["tag"]] = by_tag.get(r["tag"], 0.0) + r["usd"]
                n += 1
        lines = [f"{n:,} calls, ${sum(by_tag.values()):.2f} total"]
        for tag, usd in sorted(by_tag.items(), key=lambda kv: -kv[1]):
            lines.append(f"  {tag or '(untagged)':<28} ${usd:.2f}")
        return "\n".join(lines)
