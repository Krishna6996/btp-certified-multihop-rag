#!/usr/bin/env bash
# Recompute the older analyses of saved answers with the corrected abstention check (AUDIT-1).
# A placeholder key makes any accidental model call fail instead of spending money.
cd "$(dirname "$0")/.."
PY=.venv-api/bin/python
export PYTHONPATH=src ANTHROPIC_API_KEY=placeholder-no-calls
unset ANTHROPIC_AUTH_TOKEN
L=runs/rerun_old; mkdir -p $L
run() { n=$1; shift; if $PY "$@" > $L/$n.log 2>&1; then echo "ok    $n"; else echo "FAIL  $n: $(tail -1 $L/$n.log | cut -c1-110)"; fi; }
run n5_k10 experiments/n5_undecomposed_baseline.py --k 10
run n5_k20 experiments/n5_undecomposed_baseline.py --k 20
run n5_k50 experiments/n5_undecomposed_baseline.py --k 50 --retrieve 100
run n5_k100 experiments/n5_undecomposed_baseline.py --k 100 --retrieve 100
run n8_k10 experiments/n8_depth_chains.py --k 10
run n8_k50 experiments/n8_depth_chains.py --k 50 --retrieve 100
run w1 experiments/w1_twowiki.py --analyze-only --k 100 --dense runs/w1_twowiki/dense_scores.jsonl
run n9 experiments/n9_article_level_budget.py
run m7 experiments/m7_certified_correct.py
run h3_failure experiments/h3_failure_modes.py
run h3_starved experiments/h3_who_is_starved.py
run m9 experiments/m9_coincidence_law.py
run t05 experiments/t05_h2_stability.py
run n11 experiments/n11_route_cascade.py
run n10 experiments/n10_dense_rerank.py
