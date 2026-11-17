#!/usr/bin/env bash
# Read-only facts about the PADUM login node, for choosing how to install things.
# Changes nothing. Run on the login node (or over the shared SSH connection):
#   bash scripts/hpc/probe_login.sh
set -u
echo "== host";       hostname; cat /etc/os-release 2>/dev/null | grep -E '^(NAME|VERSION)='
echo "== glibc";      ldd --version 2>&1 | head -1
echo "== user";       id; echo "HOME=$HOME"; echo "SCRATCH=${SCRATCH:-unset}"
echo "== quotas";     (lfs quota -h -u "$USER" /home 2>/dev/null; lfs quota -h -u "$USER" /scratch 2>/dev/null) | grep -vE '^\s*$' | head -12
echo "== python";     for p in python3 python3.9 python3.10 python3.11 python3.12; do command -v "$p" >/dev/null && echo "$p: $($p --version 2>&1)"; done
echo "== modules (python, conda, cuda, gcc)"
module avail 2>&1 | tr -s ' ' '\n' | grep -iE 'anaconda|python|cuda|gcc|apptainer|singularity' | sort -u | head -40
echo "== queues";     qstat -Q 2>&1 | head -20
echo "== projects (groups; PBS rejects jobs without a valid -P)"
groups 2>&1
echo "== internet (expect failure without the IITD proxy)"
curl -sS -m 8 -o /dev/null -w "pypi.org HTTP %{http_code}\n" https://pypi.org/simple/ 2>&1 | tail -1
curl -sS -m 8 -o /dev/null -w "huggingface.co HTTP %{http_code}\n" https://huggingface.co 2>&1 | tail -1
echo "== done"
