#!/usr/bin/env bash
# Shared environment for every PBS job. Source this, do not run it.
#
# IITD PADUM specifics that matter (checked on the cluster, November 2026):
#   $HOME    has a 100 GB quota. Model and dataset caches go to scratch.
#   $SCRATCH (/scratch/ee/btech/$USER) has a 50 TB quota and AUTO-DELETES old files:
#            models must be re-copyable, and results are copied back to the Mac.
#   No internet on login or compute nodes without the IITD proxy. Wheels and model
#            weights are prepared on the Mac and copied with sync_to_padum.sh.

set -euo pipefail

export BTP_ROOT="${BTP_ROOT:-$HOME/btp}"
export BTP_SCRATCH="${SCRATCH:-/scratch/ee/btech/$USER}/btp"

# Caches: all on scratch, never in $HOME.
export HF_HOME="$BTP_SCRATCH/hf"
export HF_DATASETS_CACHE="$BTP_SCRATCH/hf/datasets"
export TORCH_HOME="$BTP_SCRATCH/torch"
export SENTENCE_TRANSFORMERS_HOME="$BTP_SCRATCH/hf/sbert"
export TOKENIZERS_PARALLELISM=false
export OMP_NUM_THREADS="${PBS_NCPUS:-8}"

# Set HF_HUB_OFFLINE=1 in the job if compute nodes have no outbound network.
export HF_HUB_OFFLINE="${HF_HUB_OFFLINE:-0}"

mkdir -p "$HF_HOME" "$HF_DATASETS_CACHE" "$TORCH_HOME" "$BTP_SCRATCH/data" "$BTP_ROOT/runs" "$BTP_ROOT/logs"

# The site's PyTorch modules are 1.x, so we use our own Python 3.11 venv and load no module.

if [[ -f "$BTP_ROOT/.venv/bin/activate" ]]; then
  source "$BTP_ROOT/.venv/bin/activate"
else
  echo "FATAL: no venv at $BTP_ROOT/.venv. Run scripts/hpc/00_setup.sh first." >&2
  exit 1
fi

export PYTHONPATH="$BTP_ROOT/src:${PYTHONPATH:-}"
