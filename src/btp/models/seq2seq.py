"""Seq2seq backbone (flan-t5 family)."""
from typing import List

import torch
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

from .base import Backbone, YesNo

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


class Seq2SeqBackbone(Backbone):
    def __init__(self, model_name: str = "google/flan-t5-xl", device: str = DEVICE):
        self.name = model_name
        self.device = device
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        self.model = AutoModelForSeq2SeqLM.from_pretrained(
            model_name,
            torch_dtype=torch.float16 if device == "cuda" else torch.float32,
        ).to(device)
        self.model.eval()
        self.call_count = 0
        self._yes_id = self._first_token("yes")
        self._no_id = self._first_token("no")

    def _first_token(self, word: str) -> int:
        ids = self.tokenizer(word, add_special_tokens=False).input_ids
        return ids[0]

    @torch.no_grad()
    def generate(self, prompt: str, max_new_tokens: int = 32, **kwargs) -> List[str]:
        self.call_count += 1
        inputs = self.tokenizer(
            prompt, return_tensors="pt", truncation=True, max_length=2048
        ).to(self.device)
        out = self.model.generate(**inputs, max_new_tokens=max_new_tokens, **kwargs)
        return [self.tokenizer.decode(o, skip_special_tokens=True).strip() for o in out]

    @torch.no_grad()
    def yes_no_logit(self, prompt: str) -> YesNo:
        """Compare logits of the 'yes' and 'no' first decoder tokens.

        One forward pass, no sampling, fully deterministic.
        """
        self.call_count += 1
        inputs = self.tokenizer(
            prompt, return_tensors="pt", truncation=True, max_length=2048
        ).to(self.device)
        dec = torch.tensor([[self.model.config.decoder_start_token_id]]).to(self.device)
        logits = self.model(**inputs, decoder_input_ids=dec).logits[0, -1]
        logprobs = torch.log_softmax(logits.float(), dim=-1)
        margin = (logprobs[self._yes_id] - logprobs[self._no_id]).item()
        return YesNo(decision=margin > 0.0, margin=margin)

    def count_tokens(self, text: str) -> int:
        return len(self.tokenizer.encode(text))
