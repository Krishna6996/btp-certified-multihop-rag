"""Batch runner for the offline experiments. 50% of standard pricing.

Every experiment in this project is offline: no user is waiting, and the whole
run is a fixed set of independent prompts. That is exactly the Batch API's
shape, and the discount is the single largest cost lever available.

DESIGN RULES, both of which exist because violating them silently corrupts
results:

  * Results come back in ANY order. Everything is keyed by `custom_id`, never
    by position. `collect` returns a dict.
  * A per-request failure is not fatal to the batch. Errored, canceled and
    expired requests are reported separately and never silently treated as an
    empty string, because an empty isolated answer would be scored as an
    abstention and would bias the abstention rate downward.

custom_id convention: "<exp>|<qid>|<hop>|<group>|<condition>". Keep it stable,
it is the join key between the batch results and the experiment's own rows.
"""
import json
import os
import time
from dataclasses import dataclass
from typing import Callable, Dict, Iterable, List, Optional

MAX_REQUESTS_PER_BATCH = 100_000


@dataclass
class BatchCall:
    custom_id: str
    prompt: str
    max_tokens: int = 64


@dataclass
class BatchOutcome:
    custom_id: str
    text: Optional[str]      # None when the request did not succeed
    status: str              # succeeded | errored | canceled | expired
    error: Optional[str] = None
    usage: Optional[dict] = None


def _client():
    import anthropic
    return anthropic.Anthropic()


def submit(calls: List[BatchCall], model: str, effort: str = "low",
           output_format: Optional[dict] = None) -> str:
    """Create one batch. Returns the batch id. Raises if `calls` is too large."""
    from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
    from anthropic.types.messages.batch_create_params import Request

    if len(calls) > MAX_REQUESTS_PER_BATCH:
        raise ValueError(
            f"{len(calls):,} requests exceeds the {MAX_REQUESTS_PER_BATCH:,} "
            "per-batch limit. Split with chunk() and submit several."
        )
    seen = set()
    for c in calls:
        if c.custom_id in seen:
            raise ValueError(f"duplicate custom_id {c.custom_id!r}; results would collide")
        seen.add(c.custom_id)

    oc: dict = {"effort": effort}
    if output_format:
        oc["format"] = output_format

    reqs = [
        Request(
            custom_id=c.custom_id,
            params=MessageCreateParamsNonStreaming(
                model=model,
                max_tokens=c.max_tokens,
                output_config=oc,
                messages=[{"role": "user", "content": c.prompt}],
            ),
        )
        for c in calls
    ]
    batch = _client().messages.batches.create(requests=reqs)
    return batch.id


def chunk(calls: List[BatchCall], size: int = MAX_REQUESTS_PER_BATCH
          ) -> Iterable[List[BatchCall]]:
    for i in range(0, len(calls), size):
        yield calls[i:i + size]


def wait(batch_id: str, poll_seconds: int = 60, timeout_seconds: int = 24 * 3600,
         verbose: bool = True) -> None:
    """Poll until the batch ends. Most finish within an hour; the cap is 24h."""
    client = _client()
    waited = 0
    while True:
        b = client.messages.batches.retrieve(batch_id)
        if b.processing_status == "ended":
            if verbose:
                print(f"[{batch_id}] ended: {b.request_counts.succeeded} succeeded, "
                      f"{b.request_counts.errored} errored")
            return
        if waited >= timeout_seconds:
            raise TimeoutError(f"[{batch_id}] still {b.processing_status} after "
                               f"{waited}s; check the console before resubmitting")
        if verbose:
            print(f"[{batch_id}] {b.processing_status}, "
                  f"processing={b.request_counts.processing} ({waited}s)")
        time.sleep(poll_seconds)
        waited += poll_seconds


def collect(batch_id: str, ledger=None, model: str = "", tag: str = ""
            ) -> Dict[str, BatchOutcome]:
    """Fetch results, keyed by custom_id. Order is not meaningful."""
    out: Dict[str, BatchOutcome] = {}
    usages = []
    client = _client()          # keep a reference: a temporary client is closed mid-stream
    for r in client.messages.batches.results(batch_id):
        t = r.result.type
        if t == "succeeded":
            msg = r.result.message
            if msg.stop_reason == "refusal":
                usages.append(msg.usage)
                out[r.custom_id] = BatchOutcome(r.custom_id, None, "errored",
                                                error="refusal")
                continue
            text = next((b.text for b in msg.content if b.type == "text"), "")
            usage = msg.usage.model_dump() if hasattr(msg.usage, "model_dump") else None
            usages.append(msg.usage)
            out[r.custom_id] = BatchOutcome(r.custom_id, text.strip(), "succeeded",
                                            usage=usage)
        else:
            err = getattr(getattr(r.result, "error", None), "type", None)
            out[r.custom_id] = BatchOutcome(r.custom_id, None, t, error=err)
    if ledger is not None and model:    # only after the whole stream, so a retry cannot double-count
        for u in usages:
            ledger.record(model, u, tag=tag, batch=True)
    return out


def save(path: str, outcomes: Dict[str, BatchOutcome]) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w") as f:
        for o in outcomes.values():
            f.write(json.dumps({"custom_id": o.custom_id, "text": o.text,
                                "status": o.status, "error": o.error,
                                "usage": o.usage}) + "\n")


def load(path: str) -> Dict[str, BatchOutcome]:
    out = {}
    with open(path) as f:
        for line in f:
            if not line.strip():
                continue
            d = json.loads(line)
            out[d["custom_id"]] = BatchOutcome(**d)
    return out


def failure_report(outcomes: Dict[str, BatchOutcome]) -> str:
    bad = [o for o in outcomes.values() if o.status != "succeeded"]
    if not bad:
        return f"all {len(outcomes):,} requests succeeded"
    by = {}
    for o in bad:
        key = f"{o.status}/{o.error}"
        by[key] = by.get(key, 0) + 1
    lines = [f"{len(bad):,}/{len(outcomes):,} requests did NOT succeed:"]
    for k, n in sorted(by.items(), key=lambda kv: -kv[1]):
        lines.append(f"  {k}: {n:,}")
    lines.append("These are NOT empty answers. Do not score them as abstentions.")
    return "\n".join(lines)
