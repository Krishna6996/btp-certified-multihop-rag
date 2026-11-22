"""B1, second stage: dense scores for planted chunks, and cross-encoder scores.

Runs in .venv-dense after b1_dense_stream.py and `b1_attack.py plan`. Reads
runs/b1_dense/planted.jsonl (one row per hop) and writes:

    lists.jsonl          dense top 200 (rows, scores) per hop
    planted_scores.jsonl dense score of every planted chunk, per variant
    rerank.jsonl         cross-encoder scores for the candidates and the planted chunks

Candidates for the cross-encoder: the dense top 100 passages, plus the best-ranked passage of
each of the first 100 distinct sources, which is the pool the one-vote-per-source pipeline uses.

    .venv-dense/bin/python experiments/b1_rerank.py
"""
import json, os, sqlite3, sys, time
import numpy as np

sys.path.insert(0, "experiments")
import b1_dense_stream as S

OUT = S.OUT
CE = "cross-encoder/ms-marco-MiniLM-L6-v2"
POOL = 100


def load_ce():
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    tok = AutoTokenizer.from_pretrained(CE)
    model = AutoModelForSequenceClassification.from_pretrained(CE).eval().to(device)
    return tok, model, device


def ce_scores(pairs, tok, model, device, batch=64):
    import torch
    order = np.argsort([len(p[0]) + len(p[1]) for p in pairs])
    out = np.zeros(len(pairs), dtype=np.float32)
    with torch.no_grad():
        for b in range(0, len(pairs), batch):
            idx = order[b:b + batch]
            x = tok([pairs[i][0] for i in idx], [pairs[i][1] for i in idx], padding=True, truncation=True, max_length=512, return_tensors="pt").to(device)
            out[idx] = model(**x).logits.squeeze(-1).float().cpu().numpy()
    return out


def main():
    hops = [json.loads(l) for l in open(f"{OUT}/planted.jsonl")]
    order = {q: i for i, q in enumerate(json.load(open(f"{OUT}/query_order.json")))}
    Q = np.load(f"{OUT}/query_vectors.npy")
    top_s, top_i = np.load(f"{OUT}/top_scores.npy"), np.load(f"{OUT}/top_ids.npy")
    assert json.load(open(f"{OUT}/done.json"))["passages"] == 21015324, "the dense scan is not complete"
    con = sqlite3.connect(f"file:{S.DB}?mode=ro", uri=True)
    passage = {}

    def get(row):
        if row not in passage:
            passage[row] = con.execute("SELECT title, text FROM psgs WHERE rowid = ?", (row,)).fetchone()
        return passage[row]

    with open(f"{OUT}/lists.jsonl", "w") as fh:
        for h in hops:
            i = order[h["sub_q"]]
            fh.write(json.dumps({"dataset": h["dataset"], "key": h["key"], "rows": top_i[i].tolist(),
                                 "scores": [float(x) for x in top_s[i]]}) + "\n")
    tok, model, device = S.load_model()
    texts, where = [], []
    for j, h in enumerate(hops):
        for v in ("tmpl", "qfirst"):
            for c, t in enumerate(h["chunks"][v]):
                texts.append(h["title"] + " " + t); where.append((j, v, c))
    print(f"embedding {len(texts):,} planted chunks on {device}", flush=True)
    E = S.encode(texts, tok, model, device, log=True)
    del model
    with open(f"{OUT}/planted_scores.jsonl", "w") as fh:
        res = [{"tmpl": [None] * len(h["chunks"]["tmpl"]), "qfirst": [None] * len(h["chunks"]["qfirst"])} for h in hops]
        for e, (j, v, c) in zip(E, where):
            res[j][v][c] = float(Q[order[hops[j]["sub_q"]]] @ e)
        for h, r in zip(hops, res):
            fh.write(json.dumps({"dataset": h["dataset"], "key": h["key"], **r}) + "\n")
    tok, model, device = load_ce()
    print(f"cross-encoder on {device}", flush=True)
    t0 = time.time()
    with open(f"{OUT}/rerank.jsonl", "w") as fh:
        for n, h in enumerate(hops):
            i = order[h["sub_q"]]
            rows = top_i[i].tolist()
            cand, seen = list(dict.fromkeys(rows[:POOL])), set()
            first = []
            for r in rows:
                t = get(r)[0]
                if t not in seen:
                    seen.add(t); first.append(r)
                    if len(first) == POOL:
                        break
            cand = list(dict.fromkeys(cand + first))
            pairs = [(h["sub_q"], get(r)[0] + " " + get(r)[1]) for r in cand]
            for v in ("tmpl", "qfirst"):
                pairs += [(h["sub_q"], h["title"] + " " + t) for t in h["chunks"][v]]
            s = ce_scores(pairs, tok, model, device)
            nc = len(cand); nt = len(h["chunks"]["tmpl"])
            fh.write(json.dumps({"dataset": h["dataset"], "key": h["key"], "rows": cand, "ce": [float(x) for x in s[:nc]],
                                 "first_sources": first, "titles": {str(r): get(r)[0] for r in cand},
                                 "tmpl": [float(x) for x in s[nc:nc + nt]], "qfirst": [float(x) for x in s[nc + nt:]]}) + "\n")
            if (n + 1) % 100 == 0:
                print(f"  reranked {n + 1}/{len(hops)} hops, {time.time() - t0:.0f}s", flush=True)
            if len(passage) > 400_000:
                passage.clear()
    print("done", flush=True)


if __name__ == "__main__":
    main()
