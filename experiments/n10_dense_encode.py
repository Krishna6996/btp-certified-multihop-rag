"""N10, step 1: dense scores for every saved BM25 top-100 passage (no API calls).

Pre-registered in logs/RESEARCH_LOG.md (N10-PREREG). Scores each hop query and
each whole question against its own saved top-100 passages with
BAAI/bge-small-en-v1.5 from the local Hugging Face cache (CLS pooling,
normalized, BGE's query instruction). The local transformers install cannot
import BERT (a missing dependency), so the forward pass is written here in
plain torch and checked against torch.nn.TransformerEncoderLayer before use.

Runs with a Python that has torch, tokenizers and safetensors (the Anaconda
app interpreter on this machine):

    ~/anaconda3/python.app/Contents/MacOS/python experiments/n10_dense_encode.py

Writes runs/n10_dense/scores.jsonl: {"key", "scores": [one per saved rank]}.
Step 2 (certification) is experiments/n10_dense_rerank.py.
"""
import argparse, glob, json, math, os, time
import torch
import torch.nn.functional as F
from safetensors.torch import load_file
from tokenizers import Tokenizer

torch.manual_seed(0)
SNAP = glob.glob(os.path.expanduser("~/.cache/huggingface/hub/models--BAAI--bge-small-en-v1.5/snapshots/*/"))[0]
CFG = json.load(open(SNAP + "config.json"))
H, L, NH, EPS = CFG["hidden_size"], CFG["num_hidden_layers"], CFG["num_attention_heads"], CFG["layer_norm_eps"]
DH = H // NH
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
DEV = "mps" if torch.backends.mps.is_available() else "cpu"
_ap = argparse.ArgumentParser()
_ap.add_argument("--lists", nargs="+", default=["runs/h2_judge_n300/rows.jsonl", "runs/n5_undecomposed/rows_top100.jsonl"],
                 help="rows files: one ranked list per line with key, sub_q and passages")
_ap.add_argument("--out", default="runs/n10_dense/scores.jsonl")
_args = _ap.parse_args()
OUT = os.path.dirname(_args.out); os.makedirs(OUT, exist_ok=True)

W = load_file(SNAP + "model.safetensors")
PRE = "" if "embeddings.word_embeddings.weight" in W else "bert."
W = {k: v.to(DEV) for k, v in W.items()}
TOK = Tokenizer.from_file(SNAP + "tokenizer.json")
TOK.enable_truncation(max_length=256)
TOK.enable_padding(pad_id=0, pad_token="[PAD]")


def embed_inputs(ids):
    T = ids.shape[1]
    pos = torch.arange(T, device=ids.device).unsqueeze(0)
    x = (W[PRE + "embeddings.word_embeddings.weight"][ids] + W[PRE + "embeddings.position_embeddings.weight"][pos]
         + W[PRE + "embeddings.token_type_embeddings.weight"][0])
    return F.layer_norm(x, (H,), W[PRE + "embeddings.LayerNorm.weight"], W[PRE + "embeddings.LayerNorm.bias"], EPS)


def encode_manual(ids, mask):
    """BERT encoder, post-LN, exact GELU, as in the original BERT."""
    B, T = ids.shape
    x = embed_inputs(ids)
    bias = (1.0 - mask[:, None, None, :].float()) * -1e9
    for l in range(L):
        p = f"{PRE}encoder.layer.{l}."
        lin = lambda t, n: t @ W[p + n + ".weight"].T + W[p + n + ".bias"]
        q = lin(x, "attention.self.query").view(B, T, NH, DH).transpose(1, 2)
        k = lin(x, "attention.self.key").view(B, T, NH, DH).transpose(1, 2)
        v = lin(x, "attention.self.value").view(B, T, NH, DH).transpose(1, 2)
        a = torch.softmax(q @ k.transpose(-1, -2) / math.sqrt(DH) + bias, dim=-1)
        ctx = (a @ v).transpose(1, 2).reshape(B, T, H)
        x = F.layer_norm(x + lin(ctx, "attention.output.dense"), (H,), W[p + "attention.output.LayerNorm.weight"],
                         W[p + "attention.output.LayerNorm.bias"], EPS)
        h = F.gelu(lin(x, "intermediate.dense"))
        x = F.layer_norm(x + lin(h, "output.dense"), (H,), W[p + "output.LayerNorm.weight"], W[p + "output.LayerNorm.bias"], EPS)
    return F.normalize(x[:, 0], dim=-1)


def encode_reference(ids, mask):
    """Independent path: the same weights loaded into torch's own TransformerEncoderLayer."""
    x = embed_inputs(ids)
    for l in range(L):
        p = f"{PRE}encoder.layer.{l}."
        layer = torch.nn.TransformerEncoderLayer(d_model=H, nhead=NH, dim_feedforward=CFG["intermediate_size"], dropout=0.0,
                                                 activation="gelu", layer_norm_eps=EPS, batch_first=True, norm_first=False).to(DEV).eval()
        with torch.no_grad():
            layer.self_attn.in_proj_weight.copy_(torch.cat([W[p + f"attention.self.{n}.weight"] for n in ("query", "key", "value")]))
            layer.self_attn.in_proj_bias.copy_(torch.cat([W[p + f"attention.self.{n}.bias"] for n in ("query", "key", "value")]))
            layer.self_attn.out_proj.weight.copy_(W[p + "attention.output.dense.weight"]); layer.self_attn.out_proj.bias.copy_(W[p + "attention.output.dense.bias"])
            layer.linear1.weight.copy_(W[p + "intermediate.dense.weight"]); layer.linear1.bias.copy_(W[p + "intermediate.dense.bias"])
            layer.linear2.weight.copy_(W[p + "output.dense.weight"]); layer.linear2.bias.copy_(W[p + "output.dense.bias"])
            layer.norm1.weight.copy_(W[p + "attention.output.LayerNorm.weight"]); layer.norm1.bias.copy_(W[p + "attention.output.LayerNorm.bias"])
            layer.norm2.weight.copy_(W[p + "output.LayerNorm.weight"]); layer.norm2.bias.copy_(W[p + "output.LayerNorm.bias"])
            x = layer(x, src_key_padding_mask=(mask == 0))
    return F.normalize(x[:, 0], dim=-1)


def batch(texts):
    enc = TOK.encode_batch(texts)
    ids = torch.tensor([e.ids for e in enc], device=DEV)
    mask = torch.tensor([e.attention_mask for e in enc], device=DEV)
    return ids, mask


# ---- 1. cross-check the two implementations, and a plain sanity check ----
probe = [QUERY_PREFIX + "Who performed the album Green?", "Green is the second studio album by Steve Hillage, released in 1978.",
         "Green Bay is a city in Wisconsin with a famous football team.", "Steve Hillage >> spouse"]
with torch.no_grad():
    ids, mask = batch(probe)
    a, b = encode_manual(ids, mask), encode_reference(ids, mask)
diff = (a - b).abs().max().item()
sims = (a[1:3] @ a[0]).tolist()
print(f"cross-check max |manual - reference| = {diff:.2e}; similarity to the Green query: album {sims[0]:.3f}, Green Bay {sims[1]:.3f}")
if diff > 1e-3 or not sims[0] > sims[1]:
    raise SystemExit("encoder check failed; not scoring")

# ---- 2. score every saved top-100 list ----
lists = []
for fn in _args.lists:
    for line in open(fn):
        r = json.loads(line)
        lists.append((r["key"], r["sub_q"], [(p["row"], p["title"], p["text"]) for p in r["passages"]]))
passages = {}
for _, _, ps in lists:
    for row, title, text in ps:
        passages.setdefault(row, f"{title}\n{text}")
print(f"{len(lists)} ranked lists, {len(passages)} distinct passages, device {DEV}", flush=True)

rows_sorted = sorted(passages, key=lambda r: len(passages[r]))           # length-sorted batches waste less padding
emb = {}
t0 = time.time()
with torch.no_grad():
    for i in range(0, len(rows_sorted), 32):
        chunk = rows_sorted[i:i + 32]
        e = encode_manual(*batch([passages[r] for r in chunk])).float().cpu()
        emb.update(zip(chunk, e))
        if (i // 32) % 200 == 0:
            print(f"  passages {i + len(chunk)}/{len(rows_sorted)} ({time.time() - t0:.0f}s)", flush=True)
    qs = [QUERY_PREFIX + q for _, q, _ in lists]
    qemb = torch.cat([encode_manual(*batch(qs[i:i + 64])).float().cpu() for i in range(0, len(qs), 64)])

with open(_args.out, "w") as fh:
    for (key, q, ps), qe in zip(lists, qemb):
        fh.write(json.dumps({"key": key, "scores": [round(float(emb[row] @ qe), 6) for row, _, _ in ps]}) + "\n")
print(f"wrote {_args.out} for {len(lists)} lists in {time.time() - t0:.0f}s")
