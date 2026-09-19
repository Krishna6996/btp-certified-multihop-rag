"""Backbone interface.

Every model goes behind this so swapping flan-t5 for Qwen or an API model does
not touch pipeline code.

The important method is `yes_no`. prof_baseline.py implemented it as
    "yes" in generate(prompt, max_new_tokens=5)[0].lower()
which is a substring match over a short decode. That is wrong in two ways: it
returns True for "yes, but no", and it throws away the margin, so every critic
judgment is a hard boolean with no confidence. `yes_no_logit` compares the
log-probability of the "yes" and "no" continuations instead and returns the
margin alongside the decision.

We keep the boolean in the record AND the margin. The boolean preserves the
cached-boolean property that makes weight sweeps free; the margin lets us tell
"saturated critic" apart from "confident critic" in the diagnostic.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List


@dataclass
class YesNo:
    decision: bool
    margin: float  # logprob(yes) - logprob(no); >0 means yes


class Backbone(ABC):
    name: str
    call_count: int = 0

    def reset_calls(self) -> None:
        self.call_count = 0

    @abstractmethod
    def generate(self, prompt: str, max_new_tokens: int = 32, **kwargs) -> List[str]:
        ...

    @abstractmethod
    def yes_no_logit(self, prompt: str) -> YesNo:
        ...

    @abstractmethod
    def count_tokens(self, text: str) -> int:
        ...

    def yes_no(self, prompt: str) -> bool:
        return self.yes_no_logit(prompt).decision
