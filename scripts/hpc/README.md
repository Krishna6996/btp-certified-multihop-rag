# HPC notes

Run these in order on first login.

1. `bash scripts/hpc/setup_env.sh` (interactive node, not the login node if the
   cluster forbids heavy work there).
2. Download MuSiQue to scratch and **check the schema before anything else**:
   ```
   python -m btp.data.musique --check $SCRATCH/data/musique_ans_v1.0_dev.jsonl
   ```
   If `has paragraph_support_idx: False`, stop. That field is the per-hop
   annotation the whole project depends on, and the loader assumes it exists.
3. `sbatch scripts/hpc/ea1.slurm`

## Things that bite on shared clusters

- **Home quota.** HuggingFace caches default to `~/.cache` and model downloads
  are tens of GB. `setup_env.sh` redirects to `$SCRATCH`. Check `$SCRATCH` is
  actually set on your cluster; some sites use `$SCRATCH_DIR` or similar.
- **No internet on compute nodes** is common. If so, download models on the
  login node first (`huggingface-cli download google/flan-t5-xl`) and set
  `HF_HUB_OFFLINE=1` in the job.
- **Small jobs get deprioritized.** Every job here is single-GPU. Expect queue
  time and use `--time` honestly; over-requesting walltime delays scheduling.
- **Checkpoint.** Any run longer than the walltime limit must resume. EA1 at
  n=100 will not need it; the n=1000 baseline will.

## Sizing, as of 2026-09-19

- flan-t5-xl fp16: ~6GB. Fits anywhere.
- A modern 7-8B open model fp16: ~16GB weights plus KV cache, so 24GB minimum
  and 40GB comfortable.
- The realistic-corpus experiment (21M passages) is a separate sizing problem:
  a flat FAISS index at 1024 dims is ~86GB, so either a high-memory node or an
  IVF-PQ index at ~8GB with a recall cost. Do not attempt before the week-1
  gates pass.
