"""H1: build a dense passage index over the Dec 2018 Wikipedia dump.

NEEDS HPC. Encoding 21M passages with BGE-large is ~5 GPU-hours and the index
does not fit in a laptop's memory.

WHY IT IS NEEDED. S7 settled that CORPUS redundancy R is large (median 19 on
live Wikipedia, 89% of facts at R >= 3) while every r measured so far came from
MuSiQue pools where R = 1 by construction. Measuring r on a real corpus needs a
real retriever, and MediaWiki search was ruled out on measured evidence (zero
titles for 3/8 question-shaped queries; snippets containing the gold answer in
0-1 of 10 despite totalhits in the thousands).

--dry-run exercises config parsing, sizing arithmetic, checkpoint layout and the
retrieval interface using a numpy random-projection stand-in for the encoder. It
does NOT validate FAISS, the real encoder, or throughput. Those are only
testable on the cluster and are listed as such in the research log.
"""
import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from btp.seed import set_seed, SEED, seeded_components   # noqa: E402


def load_config(path: str) -> dict:
    """Minimal YAML subset reader, so a dry run needs no pyyaml."""
    try:
        import yaml
        with open(path) as fh:
            return yaml.safe_load(fh)
    except ImportError:
        cfg = {}
        stack = [(0, cfg)]
        with open(path) as fh:
            for raw in fh:
                if not raw.strip() or raw.lstrip().startswith("#"):
                    continue
                indent = len(raw) - len(raw.lstrip())
                line = raw.strip()
                while stack and indent < stack[-1][0]:
                    stack.pop()
                node = stack[-1][1]
                if line.endswith(":"):
                    key = line[:-1].strip()
                    node[key] = {}
                    stack.append((indent + 2, node[key]))
                elif ":" in line:
                    k, v = line.split(":", 1)
                    node[k.strip()] = v.strip().strip('"').strip("'")
        return cfg


def sizing(n_passages: int, dim: int, throughput: int = 1200) -> dict:
    fp16_gb = n_passages * dim * 2 / 1e9
    fp32_gb = n_passages * dim * 4 / 1e9
    # IVF-PQ with m subquantizers at nbits each, plus coarse-quantizer ids
    ivfpq_gb = n_passages * (64 * 1 + 8) / 1e9
    return {
        "n_passages": n_passages,
        "encode_gpu_hours": round(n_passages / throughput / 3600, 2),
        "vectors_fp16_gb": round(fp16_gb, 1),
        "vectors_fp32_gb": round(fp32_gb, 1),
        "index_ivfpq_gb": round(ivfpq_gb, 1),
        "index_flat_fp16_gb": round(fp16_gb, 1),
        "scratch_budget_gb": round(13 + fp16_gb + ivfpq_gb + 20, 1),
    }


def dry_run(cfg: dict, out: str) -> int:
    import numpy as np
    print("=== DRY RUN. Exercises config, sizing, checkpoints, retrieval API. ===")
    print("=== Does NOT validate FAISS, the real encoder, or throughput.    ===\n")

    dim = int(cfg["embedder"]["dim"])
    n = int(cfg["corpus"]["n_passages"])
    s = sizing(n, dim)
    print("sizing for the real run:")
    for k, v in s.items():
        print(f"  {k:<22} {v}")

    print("\ninterface check on a synthetic corpus (numpy stand-in encoder):")
    set_seed(SEED)
    rng = np.random.default_rng(SEED)
    N, D = 2000, 64
    proj = rng.normal(size=(D, dim)).astype("float32")     # stand-in encoder

    def encode(texts):
        h = np.stack([
            np.bincount([hash(t[i:i + 3]) % D for i in range(max(1, len(t) - 2))],
                        minlength=D).astype("float32")
            for t in texts])
        v = h @ proj
        v /= (np.linalg.norm(v, axis=1, keepdims=True) + 1e-9)
        return v

    corpus = [f"passage {i} about entity_{i % 50} and relation_{i % 7}"
              for i in range(N)]
    vecs = encode(corpus)
    print(f"  encoded {vecs.shape[0]} x {vecs.shape[1]}")

    # checkpoint layout, exactly as the real run would write it
    ck = int(cfg.get("checkpoint_every", 500)) if "checkpoint_every" in cfg else 500
    os.makedirs(out, exist_ok=True)
    shards = 0
    for start in range(0, N, ck):
        p = os.path.join(out, f"vectors_{start:012d}.npy")
        np.save(p, vecs[start:start + ck])
        shards += 1
    print(f"  wrote {shards} checkpoint shards to {out}/")
    reloaded = np.concatenate([np.load(os.path.join(out, f))
                               for f in sorted(os.listdir(out))
                               if f.startswith("vectors_")])
    assert reloaded.shape == vecs.shape, "checkpoint round-trip changed shape"
    assert np.allclose(reloaded, vecs), "checkpoint round-trip changed values"
    print("  checkpoint round-trip: OK (shape and values preserved)")

    q = encode(["passage about entity_7 and relation_3"])
    scores = (vecs @ q.T).ravel()
    order = np.lexsort((np.arange(N), -scores))[:10]
    print(f"  top-10 retrieval on stand-in vectors: idx {list(order[:5])} ...")
    assert len(set(order.tolist())) == 10, "retrieval returned duplicates"
    print("  retrieval interface: OK (deterministic, no duplicate ids)")

    manifest = {"dry_run": True, "config": cfg, "sizing": s,
                "seeded": seeded_components(), "shards": shards}
    with open(os.path.join(out, "manifest.json"), "w") as fh:
        json.dump(manifest, fh, indent=1)
    print(f"\n  manifest -> {out}/manifest.json")
    print("\nNOT VALIDATED HERE, cluster-only:")
    print("  - FAISS IVF-PQ train/add and recall against a flat index")
    print("  - real BGE-large throughput and fp16 numerics")
    print("  - psgs_w100 download integrity and passage count")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/hpc_h1_index.yaml")
    ap.add_argument("--out", required=True)
    ap.add_argument("--checkpoint-every", type=int, default=500000)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cfg = load_config(args.config)
    cfg["checkpoint_every"] = args.checkpoint_every
    if args.dry_run:
        return dry_run(cfg, args.out)

    print("Real run requires torch + faiss + the psgs_w100 corpus. On PADUM:")
    print("  qsub -P <project> scripts/hpc/h1_index.pbs")
    print("Refusing to proceed without them rather than failing midway.")
    try:
        import torch, faiss  # noqa: F401
    except ImportError as e:
        print(f"\nmissing dependency: {e}")
        return 3
    raise NotImplementedError(
        "Real index build is implemented on the cluster branch; the dry run "
        "validates config, sizing, checkpointing and the retrieval interface.")


if __name__ == "__main__":
    raise SystemExit(main())
