# IITD PADUM notes

PADUM uses **PBS (qsub), not SLURM**. Earlier scripts in this repo were SLURM
and were wrong; they have been replaced.

## Facts that shape every job

| Thing | Value | Consequence |
|---|---|---|
| Scheduler | PBS Pro | `qsub`, `#PBS` directives, `$PBS_O_WORKDIR` |
| Project code | **required** | `qsub -P <project>` or the job is rejected |
| `$HOME` | 30 GB | HuggingFace caches will blow it. Everything goes to scratch |
| `$SCRATCH` | 200 TB, **auto-deletes** | models must be re-downloadable, results copied back |
| Queues | default, plus `-q high` | `high` needs a funded-project allocation |
| GPU request | `-l select=1:ncpus=8:ngpus=1:mem=48G` | |
| Phase-2 nodes | add `:centos=skylake` | |

## The GPU question, which you must settle before anything else

PADUM has K40 nodes as well as newer ones. **K40 is compute capability 3.5.**
Modern PyTorch does not support it and it has no fp16 tensor cores, so a job
landing on one will either refuse to run or run in fp32 at unusable speed.

`00_setup.sh` prints the capability and shouts if it is below 7.0. Run it first
and read the output. If you get K40s, `:centos=skylake` is not optional.

## Order of operations

```bash
# 1. interactive node
PROJECT=<your-project> bash scripts/hpc/interactive.sh

# 2. once, on that node
bash scripts/hpc/00_setup.sh          # venv, deps, and the GPU capability check

# 3. on the LOGIN node (compute nodes may have no outbound network)
bash scripts/hpc/01_fetch_data.sh     # warms model caches, checks MuSiQue schema

# 4. the week-1 gate
qsub -P <your-project> scripts/hpc/ea1.pbs
```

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
