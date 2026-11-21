# IITD PADUM notes

PADUM uses **PBS (qsub), not SLURM**. Earlier scripts in this repo were SLURM
and were wrong; they have been replaced.

## Facts that shape every job

| Thing | Value | Consequence |
|---|---|---|
| Scheduler | PBS Pro | `qsub`, `#PBS` directives, `$PBS_O_WORKDIR` |
| Project code | **required** | `qsub -P <project>` or the job is rejected |
| `$HOME` | 100 GB | Caches still go to scratch |
| `$SCRATCH` | 50 TB quota, **auto-deletes** | models must be re-copyable, results copied back |
| Queues | default, plus `-q high` | `high` needs a funded-project allocation |
| GPU request | `-l select=1:ncpus=8:ngpus=1:mem=48G` | |
| Phase-2 nodes | add `:centos=skylake` | |

## Checked on the cluster, 22 November 2026

- **Login**: `ssh ee3230213@hpc.iitd.ac.in`, only from the IITD network or VPN. The
  login nodes' host keys were replaced after the user's last login; the current
  ED25519 key is `SHA256:C1JhCX8XSx7r3gu2OluIUnpFx6wwR9EViKLQysqId0A`.
- **System**: RHEL 9.6, glibc 2.34, system Python 3.11 (no pip), PBS Pro.
- **Storage**: `$HOME` = `/home/ee/btech/ee3230213`, 100 GB. `$SCRATCH` =
  `/scratch/ee/btech/ee3230213`, 50 TB, old files are auto-deleted.
- **Project**: `-P ee` is rejected ("project with ee is not found"). `amgr login`
  then `amgr ls project` lists one project for this account:
  `col7341.ee3230213.course`, balance 500. It is a course allocation, so research
  jobs need the user's decision, or a project from the BTP supervisor.
- **Charges** (IITD users, per GPU card-hour): standard queue Rs 1 on PADUM, Rs 1.5 on
  PARAM Pragya; high queue Rs 5.
- **GPU nodes** (`centos=` selector): `amdepyc` 3 nodes x 8 GPUs, `icelake` 16 x 2 (A100
  40 GB), `skylake` 15 x 1 and 20 x 2 (V100 32 GB), `haswell` many (K40, too old).
  The `debug` queue allows up to 30 minutes.
- **Internet**: none from login or compute nodes without the IITD proxy (pypi.org and
  huggingface.co both fail). Wheels and model weights come from the Mac through
  `scripts/hpc/sync_to_padum.sh`.
- **Software**: the site's PyTorch modules are 1.x, too old for current models, so we
  bring a Python 3.11 environment.

## The GPU question, which you must settle before anything else

PADUM has K40 nodes as well as newer ones. **K40 is compute capability 3.5.**
Modern PyTorch does not support it and it has no fp16 tensor cores, so a job
landing on one will either refuse to run or run in fp32 at unusable speed.

`00_setup.sh` prints the capability and shouts if it is below 7.0. Run it first
and read the output. If you get K40s, `:centos=skylake` is not optional.

## Order of operations (H1 -> H2, the decisive measurement)

```bash
# 0. get the repo and MuSiQue onto the cluster
git clone <repo> ~/btp && cd ~/btp
mkdir -p $SCRATCH/btp/data && cp data/musique_ans_v1.0_dev.jsonl $SCRATCH/btp/data/

# 1. interactive node
PROJECT=<your-project> bash scripts/hpc/interactive.sh

# 2. once, on that node
bash scripts/hpc/00_setup.sh          # venv, deps, and the GPU capability check

# 3. on the LOGIN node (compute nodes may have no outbound network)
bash scripts/hpc/01_fetch_data.sh     # psgs_w100 (13 GB, line-count verified), models, MuSiQue schema

# 4. ten-minute smoke: proves the real pipeline on this node type. READ ITS OUTPUT.
qsub -P <project> scripts/hpc/h1_smoke.pbs
#    -> prints implied passages/s and projected hours for 21M; recall@20 vs exact

# 5. the index (~5 GPU-hours encode, checkpointed and resumable; 24h walltime)
qsub -P <project> scripts/hpc/h1_index.pbs
#    -> $SCRATCH/btp/index/h1_wiki_bge/{index.faiss,manifest.json,vectors_*.npy}

# 6. the measurement (H0, H1). Needs ANTHROPIC_API_KEY exported before qsub.
export ANTHROPIC_API_KEY=...
qsub -P <project> -v INDEX=$SCRATCH/btp/index/h1_wiki_bge scripts/hpc/h2_measure_r.pbs
#    If GPU nodes have no outbound network: edit the job to add --no-llm, then run
#    the API stage from anywhere with:
#    python experiments/h2_measure_r.py --from-rows runs/h2_<jobid>/rows.jsonl --oracle ... 

# 7. copy results back (scratch auto-deletes)
cp runs/h2_*/rows.jsonl results/  &&  git add results/ && git commit
```

Every script above was exercised end to end on a laptop with a stand-in
encoder and a 5,735-passage smoke corpus (`scripts/make_smoke_corpus.py`),
including the two-stage `--from-rows` path against the live API. What was NOT
exercised off-cluster: the BGE encoder, fp16 numerics, IVF-PQ recall at 21M,
and the 13 GB grep. `h1_smoke.pbs` covers the first three in ten minutes.

MuSiQue is not downloaded automatically. The release URL has moved before and a
silent 404 looks exactly like an empty dataset, which would make EA1 report a
green gate on zero questions. Fetch it by hand from
`github.com/StonyBrookNLP/musique`, drop it in `$SCRATCH/btp/data/`, and run the
schema check, which verifies `paragraph_support_idx` exists. That field is the
per-hop annotation the whole project depends on.

## Other things that bite

- **No internet on compute nodes.** `01_fetch_data.sh` warms the caches; jobs
  then set `HF_HUB_OFFLINE=1`.
- **Small jobs get deprioritised.** Every job here is single-GPU. Request
  walltime honestly; over-requesting delays scheduling.
- **Scratch auto-deletes.** Copy anything you care about back into the repo.
  `runs/` is gitignored, so promote real results into `results/`.
- **Checkpoint long runs.** EA1 at n=100 will not need it. The n=1000 baseline
  will.
