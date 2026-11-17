#!/usr/bin/env bash
# Copy code and job inputs from this Mac to PADUM over an SSH connection that is
# already open (it reuses that connection, so it never asks for a password).
#
# Open the connection once, typing your password yourself:
#   ssh -o ControlMaster=auto -o ControlPath=~/.ssh/cm-%r@%h:%p -o ControlPersist=12h ee3230213@hpc.iitd.ac.in
# then, from the repository root:
#   bash scripts/hpc/sync_to_padum.sh            # code + T3 prompts
#   bash scripts/hpc/sync_to_padum.sh DIR ...    # also copy these local dirs to scratch (e.g. a model)
set -euo pipefail
U="${HPC_USER:-ee3230213}"; H="hpc.iitd.ac.in"
CP="$HOME/.ssh/cm-$U@$H:22"
SSH="ssh -o ControlPath=$CP -o BatchMode=yes"
$SSH -O check "$U@$H" 2>/dev/null || { echo "No open SSH connection to $H. Open one first (see the top of this file)." >&2; exit 1; }

SCR="/scratch/$U/btp"
echo "== code (tracked files) -> ~/btp"
git ls-files -z | rsync -a --from0 --files-from=- -e "$SSH" ./ "$U@$H:btp/"
echo "== inputs -> $SCR"
$SSH "$U@$H" "mkdir -p $SCR/runs/t3_open $SCR/models && cd ~/btp && ln -sfn $SCR/runs runs"
rsync -a --partial --progress -e "$SSH" runs/t3_open/prompts.jsonl runs/t3_open/prompts_manifest.json "$U@$H:$SCR/runs/t3_open/"
for d in "$@"; do
  echo "== $d -> $SCR/models/"
  rsync -a --partial --progress -e "$SSH" "$d" "$U@$H:$SCR/models/"
done
echo "== done. Results come back with: rsync -a -e \"$SSH\" $U@$H:$SCR/runs/t3_open/ runs/t3_open/"
