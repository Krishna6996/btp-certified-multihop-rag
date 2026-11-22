#!/usr/bin/env bash
# Set up PARAM Pragya from this Mac, over an SSH connection the user has already opened:
#   ssh -o ControlMaster=auto -o ControlPath=~/.ssh/cm-%r@%h:%p -o ControlPersist=12h ee3230213@pragya.iitd.ac.in
#
# Copies the committed code to ~/btp, keeps run outputs on fast storage (~/flash/btp/runs),
# and builds ~/btp/.venv on the site's PyTorch 2.9.1 + CUDA 13 environment from wheels in
# runs/b2_open/wheels, because Pragya's nodes have no internet. Safe to run again.
#
#   bash scripts/hpc/pragya_setup.sh
set -euo pipefail
cd "$(dirname "$0")/../.."
U="${HPC_USER:-ee3230213}"; H="pragya.iitd.ac.in"
SSH=(ssh -o BatchMode=yes -o ServerAliveInterval=30 -o "ControlPath=$HOME/.ssh/cm-$U@$H:22" "$U@$H")
"${SSH[@]}" true || { echo "No open SSH connection to $H. Open one first (see the top of this file)." >&2; exit 1; }

echo "== code -> ~/btp"
git archive --format=tar HEAD | "${SSH[@]}" 'mkdir -p ~/btp ~/flash/btp/runs ~/flash/btp/models && tar -x -C ~/btp && cd ~/btp && { [ -L runs ] || ln -s ~/flash/btp/runs runs; }'

echo "== wheels -> ~/flash/btp/wheels"
tar -C runs/b2_open -cf - wheels | "${SSH[@]}" 'tar -x -C ~/flash/btp'

echo "== environment"
"${SSH[@]}" 'set -e
[ -x ~/btp/.venv/bin/python ] || /apps/anaconda3/2025.06/envs/pytorch-gpu-2.9.1/bin/python -m venv --system-site-packages ~/btp/.venv
~/btp/.venv/bin/pip install -q --no-index --find-links ~/flash/btp/wheels "transformers>=4.57" safetensors tokenizers sentencepiece protobuf mistral-common 2>&1 | tail -3
~/btp/.venv/bin/python -c "import torch, transformers, tokenizers, safetensors, numpy; print(\"env ok: torch\", torch.__version__, \"transformers\", transformers.__version__, \"numpy\", numpy.__version__)"'
echo "== done"
