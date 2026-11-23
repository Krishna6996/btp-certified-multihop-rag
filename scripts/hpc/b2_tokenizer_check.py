#!/usr/bin/env python3
"""Check how a reader's tokenizer encodes the exact B2 prompts, before any GPU time is spent.

    python scripts/hpc/b2_tokenizer_check.py DIR_WITH_TOKENIZER      # from ~/btp

Uses one prompt in every 167, about a thousand spread over the whole export, and the same
encode() as the B2 run. It prints what the template adds around our prompt, so a vendor
instruction would be visible. It fails if the prompt text changes, if a control token is
spelled out as ordinary text, if the start token is missing or repeated, if a prompt is
over the length limit, or if a padded answer does not decode cleanly.
"""
import collections, gzip, json, statistics, sys, unicodedata

sys.path.insert(0, "experiments")
from b2_open_reader import MAX_INPUT_TOKENS, PROMPTS, encode
from transformers import AutoTokenizer

MARKERS = ("[INST]", "[/INST]", "[SYSTEM_PROMPT]", "<s>", "</s>", "<|im_start|>", "<|im_end|>")
MAX_WRAPPER = 80            # characters the template may add before our prompt; a vendor system prompt is far longer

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
ids = [encode(tok, p) for p in rows]

fails, before, after, changed, spelled, nfc = [], collections.Counter(), collections.Counter(), 0, 0, 0
for p, x in zip(rows, ids):
    q, kept, plain = p.strip(), tok.decode(x, skip_special_tokens=False), tok.decode(x, skip_special_tokens=True)
    spelled += any(m in plain and m not in p for m in MARKERS)
    if q not in kept and unicodedata.normalize("NFC", q) in kept:      # Qwen's tokenizer composes accents (e + combining mark = é): the same text
        q = unicodedata.normalize("NFC", q)
        nfc += 1
    if q not in kept:
        changed += 1
        continue
    i = kept.index(q)
    before[kept[:i]] += 1
    after[kept[i + len(q):]] += 1
print(f"prompts checked: {len(rows):,}, text changed: {changed}, accents composed only: {nfc}, control tokens spelled out as text: {spelled}")
print("added before the prompt:", [(k[:400], v) for k, v in before.most_common(3)])
print("added after the prompt: ", [(k[:200], v) for k, v in after.most_common(3)])
if changed:
    fails.append(f"{changed} prompts changed by encoding")
if spelled:
    fails.append(f"{spelled} prompts have control tokens as ordinary text")
if len(before) != 1 or len(after) != 1:
    fails.append("the text around the prompt is not the same for every prompt")
if before and max(len(k) for k in before) > MAX_WRAPPER:
    fails.append("the template adds a long text before the prompt, probably a vendor instruction")

print("first tokens:", tok.convert_ids_to_tokens(ids[0][:3]), "| last tokens:", tok.convert_ids_to_tokens(ids[0][-3:]))
if tok.bos_token_id is not None and any(x[0] != tok.bos_token_id or x.count(tok.bos_token_id) != 1 for x in ids):
    fails.append("the start token is missing or repeated")

lens = [len(x) for x in ids]
over = sum(n > MAX_INPUT_TOKENS for n in lens)
print(f"tokens per prompt: median {statistics.median(lens):.0f}, max {max(lens)}, over {MAX_INPUT_TOKENS}: {over}")
if over:
    fails.append(f"{over} prompts are over the limit")

text = "The answer is Paris."
ans = tok.encode(text, add_special_tokens=False)
got = tok.batch_decode([ans + [tok.eos_token_id, tok.pad_token_id, tok.pad_token_id]], skip_special_tokens=True)[0].strip()
print("padded answer decodes to:", repr(got))
if got != text:
    fails.append("a padded answer does not decode cleanly")

print("PASS" if not fails else "FAIL: " + "; ".join(fails))
sys.exit(1 if fails else 0)
