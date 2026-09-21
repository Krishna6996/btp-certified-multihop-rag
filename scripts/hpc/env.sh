#!/usr/bin/env bash
# Shared environment for every PBS job. Source this, do not run it.
#
# IITD PADUM specifics that matter:
#   $HOME    is 30GB. HuggingFace caches WILL blow it. Everything goes to scratch.
#   $SCRATCH is 200TB but AUTO-DELETES. Models must be re-downloadable, and
#            anything you care about gets copied back to $HOME or a repo.
#   Compute nodes may have no internet. Pre-download on the login node.

set -euo pipefail

export BTP_ROOT="${BTP_ROOT:-$HOME/btp}"
export BTP_SCRATCH="${SCRATCH:-$HOME/scratch}/btp"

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

module load apps/anaconda/3 2>/dev/null || echo "WARN: anaconda module not found, check 'module avail'"

if [[ -f "$BTP_ROOT/.venv/bin/activate" ]]; then
  source "$BTP_ROOT/.venv/bin/activate"
else
  echo "FATAL: no venv at $BTP_ROOT/.venv. Run scripts/hpc/00_setup.sh first." >&2
  exit 1
fi

export PYTHONPATH="$BTP_ROOT/src:${PYTHONPATH:-}"
