#!/usr/bin/env bash
# Copy committed code and job inputs from this Mac to the cluster (PADUM, or Pragya with HPC_HOST) over an SSH connection
# that is already open (it reuses that connection, so it never asks for a password).
#
# Open the connection once, typing your password yourself:
#   ssh -o ControlMaster=auto -o ControlPath=~/.ssh/cm-%r@%h:%p -o ControlPersist=12h ee3230213@hpc.iitd.ac.in
# then, from the repository root:
#   bash scripts/hpc/sync_to_padum.sh                  # committed code only
#   bash scripts/hpc/sync_to_padum.sh --prompts        # also the T3 prompts
#   bash scripts/hpc/sync_to_padum.sh DIR [DIR ...]    # also copy these local dirs to $SCRATCH/btp/models
set -euo pipefail
U="${HPC_USER:-ee3230213}"; H="${HPC_HOST:-hpc.iitd.ac.in}"       # HPC_HOST=pragya.iitd.ac.in for PARAM Pragya
CP="$HOME/.ssh/cm-$U@$H:22"
SSH=(ssh -o "ControlPath=$CP" -o BatchMode=yes)
"${SSH[@]}" -O check "$U@$H" 2>/dev/null || { echo "No open SSH connection to $H. Open one first (see the top of this file)." >&2; exit 1; }

SCR="/scratch/ee/btech/$U/btp"
echo "== committed code -> ~/btp"
git archive --format=tar HEAD | "${SSH[@]}" "$U@$H" "mkdir -p ~/btp $SCR/runs/t3_open $SCR/models && tar -x -C ~/btp && cd ~/btp && rm -rf runs && ln -s $SCR/runs runs"
for a in "$@"; do
  if [ "$a" = "--prompts" ]; then
    echo "== T3 prompts -> $SCR/runs/t3_open"
    tar -C runs/t3_open -cf - prompts.jsonl prompts_manifest.json | "${SSH[@]}" "$U@$H" "tar -x -C $SCR/runs/t3_open"
  else
    echo "== $a -> $SCR/models/"
    tar -C "$(dirname "$a")" -cf - "$(basename "$a")" | "${SSH[@]}" "$U@$H" "tar -x -C $SCR/models"
  fi
done
echo "== done"
