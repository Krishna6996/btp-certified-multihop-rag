#!/usr/bin/env bash
# Run a command with credentials loaded from .env, without printing them.
#
#   bash scripts/with_env.sh ./.venv-api/bin/python experiments/ea0_api_gate.py --n 5
#
# Prefers an existing credential (ant profile or already-exported key) and only
# falls back to .env. Never echoes the key.
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ -z "${ANTHROPIC_API_KEY:-}" && -z "${ANTHROPIC_AUTH_TOKEN:-}" ]]; then
  if [[ -f .env ]]; then
    set -a
    # shellcheck disable=SC1091
    source .env
    set +a
  fi
fi

if [[ -z "${ANTHROPIC_API_KEY:-}" && -z "${ANTHROPIC_AUTH_TOKEN:-}" ]]; then
  if command -v ant >/dev/null 2>&1 && ant auth status >/dev/null 2>&1; then
    : # an ant profile is active; the SDK will pick it up
  else
    echo "No credential found. Either run 'ant auth login' or create .env from .env.example." >&2
    exit 1
  fi
fi

export PYTHONPATH="src:${PYTHONPATH:-}"
exec "$@"
