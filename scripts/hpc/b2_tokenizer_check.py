#!/usr/bin/env python3
"""Check how a reader's tokenizer wraps the exact B2 prompts, before any GPU time is spent.

    python scripts/hpc/b2_tokenizer_check.py DIR_WITH_TOKENIZER      # from ~/btp

Uses one prompt in every 167, about a thousand spread over the whole export, and the same
chat() and tokenizer call as the B2 run. It prints the text the template adds around our
prompt, so a vendor instruction would be visible, and fails if the template changes the
prompt, if any prompt would be truncated, or if padding is on the wrong side.
"""
import collections, gzip, json, statistics, sys

sys.path.insert(0, "experiments")
from b2_open_reader import PROMPTS, chat
from transformers import AutoTokenizer

MAX_LENGTH = 3072           # the limit in cmd_run

d = sys.argv[1]
tok = AutoTokenizer.from_pretrained(d, local_files_only=True)
tok.padding_side = "left"
if tok.pad_token_id is None:
    tok.pad_token = tok.eos_token
print(f"tokenizer {type(tok).__name__}  bos={tok.bos_token_id} eos={tok.eos_token_id} pad={tok.pad_token_id}")

rows = []
with gzip.open(PROMPTS, "rt") as fh:
    for n, l in enumerate(fh):
        if n % 167 == 0:
            rows.append(json.loads(l)["prompt"])
texts = [chat(tok, p) for p in rows]

fails, before, after, changed = [], collections.Counter(), collections.Counter(), 0
for p, t in zip(rows, texts):
    q = p.strip()
    if q not in t:
        changed += 1
        continue
    i = t.index(q)
    before[t[:i]] += 1
    after[t[i + len(q):]] += 1
print(f"prompts checked: {len(rows):,}, changed by the template: {changed}")
print("added before the prompt:", [(k[:400], v) for k, v in before.most_common(3)])
print("added after the prompt: ", [(k[:200], v) for k, v in after.most_common(3)])
if changed:
    fails.append(f"{changed} prompts altered by the template")
if len(before) != 1 or len(after) != 1:
    fails.append("the text around the prompt is not the same for every prompt")

ids = [tok(t, add_special_tokens=False)["input_ids"] for t in texts]
lens = [len(x) for x in ids]
over = sum(n > MAX_LENGTH for n in lens)
print(f"tokens per prompt: median {statistics.median(lens):.0f}, max {max(lens)}, over {MAX_LENGTH}: {over}")
if over:
    fails.append(f"{over} prompts would be truncated")
if tok.bos_token_id is not None:
    print("first ids:", ids[0][:4], "| leading bos tokens:", sum(1 for x in ids[0][:3] if x == tok.bos_token_id))
    if sum(1 for x in ids[0][:3] if x == tok.bos_token_id) > 1:
        fails.append("bos token duplicated")

a, b = min(range(len(lens)), key=lens.__getitem__), max(range(len(lens)), key=lens.__getitem__)
x = tok([texts[a], texts[b]], return_tensors="pt", padding=True, truncation=True, max_length=MAX_LENGTH, add_special_tokens=False)
m = x["attention_mask"][0]
print(f"batch shape {tuple(x['input_ids'].shape)}, shorter prompt mask starts {int(m[0])} and ends {int(m[-1])}")
if lens[a] != lens[b] and not (int(m[0]) == 0 and int(m[-1]) == 1):
    fails.append("padding is not on the left")

print("PASS" if not fails else "FAIL: " + "; ".join(fails))
sys.exit(1 if fails else 0)
