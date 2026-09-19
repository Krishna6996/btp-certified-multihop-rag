#!/usr/bin/env bash
# One-time environment setup on HPC. Adjust module names to your cluster:
# `module avail` and `module spider cuda` will tell you what exists.
set -euo pipefail

module purge
module load python/3.10 || echo "WARN: adjust module name"
module load cuda/12.1   || echo "WARN: adjust module name"

PROJ="${PROJ:-$HOME/btp}"
cd "$PROJ"

python -m venv .venv
source .venv/bin/activate
pip install -U pip wheel
pip install -r requirements.txt
pip install -e .

# Put HF caches on scratch, not home. Home quotas are small and model
# downloads are large; this is the single most common cause of a failed
# first job on a shared cluster.
echo "export HF_HOME=$SCRATCH/hf" >> .venv/bin/activate
echo "export HF_DATASETS_CACHE=$SCRATCH/hf/datasets" >> .venv/bin/activate
echo "export TOKENIZERS_PARALLELISM=false" >> .venv/bin/activate

python -c "import torch; print('torch', torch.__version__, 'cuda', torch.cuda.is_available())"
python -c "import faiss; print('faiss ok')"
