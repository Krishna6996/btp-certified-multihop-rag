"""ARM-E: gold decomposition from the dataset. The reference arm.

No model call, so no attack surface. Used by EA1 and EA3 so the existence
check does not depend on a decomposer working first.
"""
from typing import List, Optional

from .base import Decomposer
from ..data.musique import resolve_placeholders


class GoldDecomposer(Decomposer):
    arm = "ARM-E"

    def __init__(self, gold_sub_questions: List[str]):
        self.gold = gold_sub_questions

    def next_sub_question(self, question, hop_index, prior_sub_questions,
                          prior_answers, prior_passages=None) -> str:
        if hop_index >= len(self.gold):
            raise IndexError(f"hop {hop_index} beyond gold decomposition")
        return resolve_placeholders(self.gold[hop_index], prior_answers)
