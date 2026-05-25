#!/usr/bin/env bash
# Doctrine Integration 層 A 週次パイプライン（W1–W4 forward）
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

WEEK_LABEL="${1:-}"
DRY_RUN="${2:-}"

if [[ -z "${WEEK_LABEL}" ]]; then
  echo "Usage: bash scripts/run_doctrine_layer_a_weekly.sh <week_label> [--dry-run]" >&2
  exit 1
fi

ARGS=(--week-label "${WEEK_LABEL}")
if [[ "${DRY_RUN}" == "--dry-run" ]]; then
  ARGS+=(--dry-run)
fi

uv run python scripts/check_doctrine_w1_preflight.py
uv run python scripts/run_doctrine_layer_a_weekly.py "${ARGS[@]}"

echo "Doctrine layer A weekly complete: ${WEEK_LABEL}"
