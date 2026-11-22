"""B1, first stage: exact dense retrieval over all 21,015,324 passages from published vectors.

Preregistered in logs/RESEARCH_LOG.md (B1-PREREG). The Contriever vectors are published as
one tar of pickled shards, about 2 GB each. Nothing is stored: each shard is fetched, checked,
scanned against every query for a running top 200, and deleted. The run resumes per shard.

The shards are pickles from a download, so they are never loaded with a plain unpickler. Only
the numpy array constructors are allowed; anything else stops the run.

    .venv-dense/bin/python experiments/b1_dense_stream.py encode
    .venv-dense/bin/python experiments/b1_dense_stream.py scan
"""
import argparse, json, os, pickle, random, sqlite3, subprocess, sys, threading, time
import numpy as np

URL = "https://dl.fbaipublicfiles.com/contriever/embeddings/contriever/wikipedia_embeddings.tar"
MODEL = "facebook/contriever"
DB = "data/wiki/psgs_fts5.db"
OUT = "runs/b1_dense"
TOP, BLOCK, PARTS = 200, 10_000, 6
N_CHECK, MIN_COS = 200, 0.99
SEED = 20261122
ALLOWED = {("numpy.core.multiarray", "_reconstruct"), ("numpy._core.multiarray", "_reconstruct"),
           ("numpy", "ndarray"), ("numpy", "dtype"),
           ("numpy.core.numeric", "_frombuffer"), ("numpy._core.numeric", "_frombuffer")}


class SafeUnpickler(pickle.Unpickler):
    def find_class(self, module, name):
        if (module, name) in ALLOWED:
            return super().find_class(module, name)
        raise pickle.UnpicklingError(f"refused {module}.{name} in a downloaded shard")


def load_model():
    import torch
    from transformers import AutoModel, AutoTokenizer
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    tok = AutoTokenizer.from_pretrained(MODEL)
    model = AutoModel.from_pretrained(MODEL).eval().to(device)
    return tok, model, device


def encode(texts, tok, model, device, batch=48, log=False):
    """Mean pooling over the attention mask, no normalization, as in the Contriever code."""
    import torch
    order = np.argsort([len(t) for t in texts])
    out = np.zeros((len(texts), 768), dtype=np.float32)
    with torch.no_grad():
        for b in range(0, len(texts), batch):
            idx = order[b:b + batch]
            x = tok([texts[i] for i in idx], padding=True, truncation=True, max_length=512, return_tensors="pt").to(device)
            h = model(**x).last_hidden_state
            m = x["attention_mask"].unsqueeze(-1).bool()
            v = h.masked_fill(~m, 0.0).sum(dim=1) / m.sum(dim=1)
            out[idx] = v.float().cpu().numpy()
            if log and (b // batch) % 25 == 0:
                print(f"  encoded {b + len(idx):,}/{len(texts):,}", flush=True)
    return out


def cmd_encode(a):
    os.makedirs(OUT, exist_ok=True)
    queries = json.load(open("runs/b_sample/queries.json"))
    tok, model, device = load_model()
    print(f"{len(queries):,} queries on {device}", flush=True)
    Q = encode(queries, tok, model, device, log=True)
    np.save(f"{OUT}/query_vectors.npy", Q)
    json.dump(queries, open(f"{OUT}/query_order.json", "w"))
    print("saved", Q.shape, flush=True)


# ------------------------------------------------------------------ tar over HTTP
def http_range(a, b):
    p = subprocess.run(["curl", "-sS", "-L", "--retry", "8", "--retry-delay", "3", "--connect-timeout", "20", "-r", f"{a}-{b}", URL],
                       capture_output=True)
    if p.returncode != 0:
        raise IOError(p.stderr.decode()[:200])
    return p.stdout


def members():
    path = f"{OUT}/members.json"
    if os.path.exists(path):
        return json.load(open(path))
    size = int(subprocess.check_output(["curl", "-sIL", URL]).decode().lower().split("content-length:")[-1].split()[0])
    out, off = [], 0
    while off + 512 <= size:
        h = http_range(off, off + 511)
        if not h.strip(b"\0"):
            break
        name = h[:100].split(b"\0")[0].decode()
        n = int(h[124:136].split(b"\0")[0].strip() or b"0", 8)
        if h[156:157] in (b"0", b"\0") and n:
            out.append({"name": name, "offset": off + 512, "size": n})
        off += 512 + ((n + 511) // 512) * 512
    json.dump(out, open(path, "w"), indent=1)
    return out


def fetch(m, path):
    """Download one member with parallel range requests, writing each part at its offset."""
    fd = os.open(path, os.O_CREAT | os.O_WRONLY | os.O_TRUNC, 0o600)
    os.ftruncate(fd, m["size"])
    step = m["size"] // PARTS + 1
    errors = []

    def worker(i):
        lo = i * step
        hi = min(m["size"], lo + step) - 1
        pos = lo
        for attempt in range(12):
            try:
                p = subprocess.Popen(["curl", "-sS", "-L", "--connect-timeout", "20", "--speed-limit", "20000", "--speed-time", "60",
                                      "-r", f"{m['offset'] + pos}-{m['offset'] + hi}", URL], stdout=subprocess.PIPE)
                while True:
                    buf = p.stdout.read(1 << 20)
                    if not buf:
                        break
                    os.pwrite(fd, buf, pos)
                    pos += len(buf)
                p.wait()
                if pos > hi:
                    return
            except OSError:
                pass
            time.sleep(3 + 2 * attempt)
        errors.append(i)

    ts = [threading.Thread(target=worker, args=(i,)) for i in range(PARTS)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    os.close(fd)
    if errors:
        raise IOError(f"parts failed: {errors}")


# ------------------------------------------------------------------ scan
def update(top_s, top_i, S, ids):
    q_idx, p_idx = np.nonzero(S > top_s[:, -1][:, None])
    if not len(q_idx):
        return
    uq, starts = np.unique(q_idx, return_index=True)
    ends = np.append(starts[1:], len(q_idx))
    for q, lo, hi in zip(uq, starts, ends):
        cand = p_idx[lo:hi]
        s = np.concatenate([top_s[q], S[q, cand]])
        i = np.concatenate([top_i[q], ids[cand]])
        keep = np.argpartition(-s, TOP - 1)[:TOP]
        keep = keep[np.argsort(-s[keep], kind="stable")]
        top_s[q], top_i[q] = s[keep], i[keep]


def check_alignment(ids, E, name):
    """Re-encode passages from our own index and compare with the published vectors."""
    rng = random.Random(SEED)
    pick = sorted(rng.sample(range(len(ids)), N_CHECK))
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    texts = []
    for j in pick:
        title, text = con.execute("SELECT title, text FROM psgs WHERE rowid = ?", (int(ids[j]),)).fetchone()
        texts.append(title + " " + text)
    tok, model, device = load_model()
    v = encode(texts, tok, model, device)
    del model
    pub = E[pick].astype(np.float32)
    cos = (v * pub).sum(1) / (np.linalg.norm(v, axis=1) * np.linalg.norm(pub, axis=1))
    rep = {"shard": name, "n": N_CHECK, "mean_cos": float(cos.mean()), "min_cos": float(cos.min()),
           "share_at_least_threshold": float((cos >= MIN_COS).mean()), "threshold": MIN_COS}
    json.dump(rep, open(f"{OUT}/alignment_check.json", "w"), indent=1)
    print("alignment check:", rep, flush=True)
    if rep["share_at_least_threshold"] < 0.99:
        raise SystemExit("published vectors do not match our passages and preprocessing; stopping (B1-PREREG)")


def cmd_scan(a):
    Q = np.load(f"{OUT}/query_vectors.npy")
    ms = members()
    print(f"{len(ms)} shards, {sum(m['size'] for m in ms) / 1e9:.1f} GB", flush=True)
    sp, ip, dp = f"{OUT}/top_scores.npy", f"{OUT}/top_ids.npy", f"{OUT}/done.json"
    if os.path.exists(dp):
        done = json.load(open(dp)); top_s, top_i = np.load(sp), np.load(ip)
    else:
        done = {"shards": [], "passages": 0}
        top_s = np.full((len(Q), TOP), -np.inf, dtype=np.float32); top_i = np.full((len(Q), TOP), -1, dtype=np.int32)
    tmp = f"{OUT}/shard.tmp"
    for m in ms:
        if m["name"] in done["shards"]:
            continue
        t0 = time.time()
        fetch(m, tmp)
        t1 = time.time()
        with open(tmp, "rb") as fh:
            ids, E = SafeUnpickler(fh).load()
        assert E.shape[1] == 768 and len(ids) == len(E), (E.shape, len(ids))
        if not os.path.exists(f"{OUT}/alignment_check.json"):
            check_alignment(ids, E, m["name"])
        ids = np.array(ids, dtype=np.int32)
        for b in range(0, len(ids), BLOCK):
            S = Q @ E[b:b + BLOCK].astype(np.float32).T
            update(top_s, top_i, S, ids[b:b + BLOCK])
        del E
        os.remove(tmp)
        np.save(sp + ".new.npy", top_s); np.save(ip + ".new.npy", top_i)
        os.replace(sp + ".new.npy", sp); os.replace(ip + ".new.npy", ip)
        done["shards"].append(m["name"]); done["passages"] += len(ids)
        json.dump(done, open(dp, "w"))
        print(f"{m['name']}: {len(ids):,} passages, fetch {t1 - t0:.0f}s, scan {time.time() - t1:.0f}s; "
              f"{len(done['shards'])}/{len(ms)} shards, {done['passages']:,} passages", flush=True)
    print("complete", done["passages"], flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("encode"); sub.add_parser("scan")
    a = ap.parse_args()
    {"encode": cmd_encode, "scan": cmd_scan}[a.cmd](a)
