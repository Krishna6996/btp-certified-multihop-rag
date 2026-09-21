"""Claude API backbone, implementing the same Backbone interface as the local
models so the pipeline code does not change.

THREE THINGS THAT COST MONEY IF YOU GET THEM WRONG.

1. THINKING TOKENS BILL AS OUTPUT. On Claude Opus 5 thinking is ON by default
   (adaptive). These experiments make hundreds of thousands of tiny calls whose
   useful output is ~15 tokens. If adaptive thinking adds 200 thinking tokens
   per call, the output bill goes up by more than an order of magnitude. So this
   backbone sets `output_config={"effort": "low"}` by default for bulk calls and
   RECORDS actual output_tokens in the ledger, so the first small run tells you
   the real number instead of you assuming it.

2. THERE ARE NO LOGITS. `yes_no_logit` cannot compute a real margin over an API
   model. It returns the boolean via structured output and margin=nan. The
   boolean is what the cached-boolean design needs; the margin is only available
   on local models, so any margin-based analysis is local-model-only. Do not
   silently compare margins across backbones.

3. CACHING DOES NOT HELP THE ISOLATED CALLS. A cached prefix holding all
   retrieved passages would put them all in context and destroy isolation. See
   the note in btp/cost.py.

For the real experiments use the BATCH path in btp/batch.py: 50% cheaper and
these workloads are entirely offline. This synchronous backbone is for
debugging and for small interactive runs.
"""
import math
import os
from typing import List, Optional

from .base import Backbone, YesNo

_YESNO_SCHEMA = {
    "type": "object",
    "properties": {"answer": {"type": "boolean"}},
    "required": ["answer"],
    "additionalProperties": False,
}


class AnthropicBackbone(Backbone):
    def __init__(
        self,
        model: str = "claude-opus-5",
        effort: str = "low",
        max_new_tokens: int = 64,
        ledger=None,
        tag: str = "",
    ):
        import anthropic  # imported lazily so local-only runs need no dependency

        self.name = model
        self.model = model
        self.effort = effort
        self.max_new_tokens = max_new_tokens
        self.ledger = ledger
        self.tag = tag
        self.call_count = 0
        self._client = anthropic.Anthropic()

    def _record(self, resp) -> None:
        if self.ledger is not None:
            self.ledger.record(self.model, resp.usage, tag=self.tag, batch=False)

    def generate(self, prompt: str, max_new_tokens: Optional[int] = None,
                 **kwargs) -> List[str]:
        self.call_count += 1
        resp = self._client.messages.create(
            model=self.model,
            max_tokens=max_new_tokens or self.max_new_tokens,
            output_config={"effort": self.effort},
            messages=[{"role": "user", "content": prompt}],
        )
        self._record(resp)
        if resp.stop_reason == "refusal":
            # Surfaces as a normal 200. Do not read content without checking.
            return [""]
        text = next((b.text for b in resp.content if b.type == "text"), "")
        return [text.strip()]

    def yes_no_logit(self, prompt: str) -> YesNo:
        """Boolean via structured output. margin is nan: the API exposes no logits."""
        self.call_count += 1
        resp = self._client.messages.create(
            model=self.model,
            max_tokens=self.max_new_tokens,
            output_config={
                "effort": self.effort,
                "format": {"type": "json_schema", "schema": _YESNO_SCHEMA},
            },
            messages=[{"role": "user", "content": prompt}],
        )
        self._record(resp)
        if resp.stop_reason == "refusal":
            return YesNo(decision=False, margin=float("nan"))
        import json
        text = next((b.text for b in resp.content if b.type == "text"), "{}")
        try:
            decision = bool(json.loads(text).get("answer", False))
        except json.JSONDecodeError:
            decision = False
        return YesNo(decision=decision, margin=float("nan"))

    def count_tokens(self, text: str) -> int:
        """Real token count from the API, not a tiktoken approximation."""
        r = self._client.messages.count_tokens(
            model=self.model, messages=[{"role": "user", "content": text}]
        )
        return r.input_tokens
