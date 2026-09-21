#!/usr/bin/env bash
# Run on the LOGIN node (compute nodes may have no internet).
# Pre-downloads models and data to scratch so jobs can run with HF_HUB_OFFLINE=1.
set -euo pipefail
source "$(dirname "$0")/env.sh"

cd "$BTP_SCRATCH/data"

echo "=== MuSiQue ==="
# MuSiQue is distributed as a zip from the AllenAI release. If this URL has
# moved, get the current one from github.com/StonyBrookNLP/musique and put
# musique_ans_v1.0_dev.jsonl in $BTP_SCRATCH/data/.
if [[ ! -f musique_ans_v1.0_dev.jsonl ]]; then
  echo "MuSiQue not found at $BTP_SCRATCH/data/musique_ans_v1.0_dev.jsonl"
  echo "Download it manually from github.com/StonyBrookNLP/musique and place it here."
  echo "Then run the schema check below. NOT downloading automatically: the"
  echo "release URL has changed before and a silent 404 would look like an"
  echo "empty dataset."
else
  echo "found. checking schema:"
  python -m btp.data.musique --check musique_ans_v1.0_dev.jsonl
fi

echo
echo "=== Models ==="
python - <<'PY'
from huggingface_hub import snapshot_download
for repo in ["google/flan-t5-xl",
             "BAAI/bge-large-en-v1.5",
             "cross-encoder/ms-marco-MiniLM-L-6-v2"]:
    print("fetching", repo)
    snapshot_download(repo)
print("done")
PY
echo
echo "Set HF_HUB_OFFLINE=1 in jobs now that caches are warm."
