#!/usr/bin/env bash
# Phase M 日次 shadow 観測ループ（pre-race → settlement → rollup）
# 実購入に接続しない。adoption / gate 変更ではない。
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

RUN_DATE="${RUN_DATE:-$(date -u +%Y%m%d)}"
EXTRA_ARGS=()

if [[ "${REQUIRE_OPERATIONAL_PASS:-0}" == "1" ]]; then
  EXTRA_ARGS+=(--require-operational-pass)
fi

uv run python scripts/run_phase_m_shadow_run_daily_batch.py \
  --run-date "${RUN_DATE}" \
  "${EXTRA_ARGS[@]}" \
  "$@"

echo "Phase M daily shadow observation complete: ${RUN_DATE}"
