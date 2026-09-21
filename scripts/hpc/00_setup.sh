#!/usr/bin/env bash
# Run ONCE, on an interactive node (not the login node if heavy work is barred):
#   qsub -I -P <your-project> -l select=1:ncpus=8:ngpus=1:mem=32G -l walltime=02:00:00
#   bash scripts/hpc/00_setup.sh
set -euo pipefail

BTP_ROOT="${BTP_ROOT:-$HOME/btp}"
BTP_SCRATCH="${SCRATCH:-$HOME/scratch}/btp"
cd "$BTP_ROOT"

module load apps/anaconda/3 2>/dev/null || true
mkdir -p "$BTP_SCRATCH"/{hf,data,torch}

python -m venv .venv
source .venv/bin/activate
pip install -U pip wheel
pip install -r requirements.txt
pip install -e .

echo
echo "=== GPU CHECK. Read this carefully. ==="
nvidia-smi --query-gpu=name,memory.total,compute_cap --format=csv || echo "no nvidia-smi"
python - <<'PY'
import torch
print("torch", torch.__version__, "| cuda available:", torch.cuda.is_available())
if torch.cuda.is_available():
    cap = torch.cuda.get_device_capability(0)
    name = torch.cuda.get_device_name(0)
    mem = torch.cuda.get_device_properties(0).total_memory / 1e9
    print(f"device: {name}  capability: {cap[0]}.{cap[1]}  memory: {mem:.1f} GB")
    if cap[0] < 7:
        print("\n*** BLOCKER ***")
        print("Compute capability below 7.0. PADUM has K40 nodes (capability 3.5)")
        print("which modern PyTorch does not support, and which have no fp16")
        print("tensor cores. Request V100 or newer explicitly, e.g. add")
        print("  :centos=skylake  to the select directive.")
    elif mem < 20:
        print("\nNOTE: under 20GB. flan-t5-xl fp16 (~6GB) is fine; a 7-8B model is not.")
PY
python -c "import faiss; print('faiss ok')"
echo
echo "Next: bash scripts/hpc/01_fetch_data.sh"
