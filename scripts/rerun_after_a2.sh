#!/usr/bin/env bash
# Rerun the attack analyses with one frozen answer per prompt (RESEARCH_LOG A2-PREREG).
# Every read whose exact prompt has an answer is reused; only new keyword word lists are paid for.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv-api/bin/python
export PYTHONPATH=src
step() { echo; echo "=== $(date -u +%H:%M) $*"; }
step "T4 plan";     $PY experiments/t4_one_document.py plan
step "T4 read";     bash scripts/with_env.sh $PY experiments/t4_one_document.py read --cap 1
step "T4 analyze";  $PY experiments/t4_one_document.py analyze
step "T4b plan";    $PY experiments/t4b_keyword_chain.py plan
step "T4b read";    bash scripts/with_env.sh $PY experiments/t4b_keyword_chain.py read --cap 17
step "T4b analyze"; $PY experiments/t4b_keyword_chain.py analyze
step "T4c analyze"; $PY experiments/t4c_prose_documents.py analyze
step "T4d";         $PY experiments/t4d_source_known.py
step "T4e";         $PY experiments/t4e_break_length.py
step "A1 pool";     $PY experiments/a1_crowd_out.py pool
step "done"
