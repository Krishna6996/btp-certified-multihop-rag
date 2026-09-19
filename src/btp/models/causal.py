"""Decoder-only backbone (Qwen, Llama, etc).

NOT YET VALIDATED. Written so the interface exists; run it against a known
prompt and compare with Seq2SeqBackbone before trusting any number from it.
The chat template handling in particular needs checking per model.
"""
from typing import List

import torch
from transformers import AutoTokenizer, AutoModelForCausalLM

from .base import Backbone, YesNo

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


class CausalBackbone(Backbone):
    def __init__(self, model_name: str, device: str = DEVICE, use_chat_template: bool = True):
        self.name = model_name
        self.device = device
        self.use_chat_template = use_chat_template
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        self.model = AutoModelForCausalLM.from_pretrained(
            model_name,
            torch_dtype=torch.float16 if device == "cuda" else torch.float32,
            device_map=device,
        )
        self.model.eval()
        self.call_count = 0
        self._yes_id = self.tokenizer(" yes", add_special_tokens=False).input_ids[-1]
        self._no_id = self.tokenizer(" no", add_special_tokens=False).input_ids[-1]

    def _render(self, prompt: str) -> str:
        if self.use_chat_template and self.tokenizer.chat_template:
            return self.tokenizer.apply_chat_template(
                [{"role": "user", "content": prompt}],
                tokenize=False,
                add_generation_prompt=True,
            )
        return prompt

    @torch.no_grad()
    def generate(self, prompt: str, max_new_tokens: int = 32, **kwargs) -> List[str]:
        self.call_count += 1
        text = self._render(prompt)
        inputs = self.tokenizer(text, return_tensors="pt", truncation=True,
                                max_length=4096).to(self.device)
        out = self.model.generate(**inputs, max_new_tokens=max_new_tokens,
                                  pad_token_id=self.tokenizer.eos_token_id, **kwargs)
        gen = out[:, inputs.input_ids.shape[1]:]
        return [self.tokenizer.decode(o, skip_special_tokens=True).strip() for o in gen]

    @torch.no_grad()
    def yes_no_logit(self, prompt: str) -> YesNo:
        self.call_count += 1
        text = self._render(prompt)
        inputs = self.tokenizer(text, return_tensors="pt", truncation=True,
                                max_length=4096).to(self.device)
        logits = self.model(**inputs).logits[0, -1]
        logprobs = torch.log_softmax(logits.float(), dim=-1)
        margin = (logprobs[self._yes_id] - logprobs[self._no_id]).item()
        return YesNo(decision=margin > 0.0, margin=margin)

    def count_tokens(self, text: str) -> int:
        return len(self.tokenizer.encode(text))
