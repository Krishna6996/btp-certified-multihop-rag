"""Decomposer interface. The conditioning architecture is the INDEPENDENT
VARIABLE of this project, so each arm is a separate class and they must share
this interface exactly.

  ARM-A  SelfAskDecomposer     raw retrieved text enters the decoder context
  ARM-B  TemplateDecomposer    sub-questions up front, answers filled into slots
  ARM-C  QuestionOnlyDecomposer no retrieved text reaches the decomposer
  ARM-E  GoldDecomposer        dataset gold decomposition, the reference arm
"""
from abc import ABC, abstractmethod
from typing import List, Optional


class Decomposer(ABC):
    arm: str

    @abstractmethod
    def next_sub_question(
        self,
        question: str,
        hop_index: int,
        prior_sub_questions: List[str],
        prior_answers: List[str],
        prior_passages: Optional[List[str]] = None,
    ) -> str:
        """Produce the sub-question for `hop_index`.

        `prior_passages` is the attack channel. ARM-A passes it to the model.
        ARM-C must ignore it. ARM-B uses only `prior_answers`.
        """
        ...
