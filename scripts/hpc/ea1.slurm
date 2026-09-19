#!/usr/bin/env bash
#SBATCH --job-name=btp-ea1
#SBATCH --output=slurm-%x-%j.out
#SBATCH --error=slurm-%x-%j.out
#SBATCH --time=04:00:00
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
# Adjust --partition / --account to your cluster before first submit.
# #SBATCH --partition=gpu
# #SBATCH --account=

set -euo pipefail
cd "${PROJ:-$HOME/btp}"
source .venv/bin/activate
nvidia-smi

python experiments/ea1_abstention_probe.py \
  --musique "${MUSIQUE:-$SCRATCH/data/musique_ans_v1.0_dev.jsonl}" \
  --model "${MODEL:-google/flan-t5-xl}" \
  --n "${N:-100}" \
  --k "${K:-10}" \
  --out "runs/ea1_${SLURM_JOB_ID:-local}"
