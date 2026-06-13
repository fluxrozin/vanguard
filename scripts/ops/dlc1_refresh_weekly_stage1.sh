#!/usr/bin/env bash
# DL-C1 — 既存週を deploy Stage1 正本で再生成する (バックフィル).
# 正本: docs/analysis/evidence/pipeline_stage1_deploy_rescore_entry_20260613.md §18
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
# shellcheck disable=SC1091
source "${ROOT}/scripts/ops/lib/dlc1_p0_steps.sh"

WEEK_LABEL="${WEEK_LABEL:-2026w23}"
RUN_META_PATH="${RUN_META_PATH:-artifacts/meta_model/meta_model_layer1_pure_l1_1_i2_production_w23_20260602/20260608-152750/run_meta.json}"
RUN_CONFIG_PATH="${RUN_CONFIG_PATH:-configs/backtest/meta_model_layer1_pure_l1_1_i2_production_w23_20260602.toml}"
CONFIRMED_ODDS="${CONFIRMED_ODDS:-artifacts/confirmed_odds/full_confirmed_odds_p0a_${WEEK_LABEL}_test_end_20260607.csv}"

log() { echo "[dlc1_refresh] $(date -Iseconds) $*"; }

run_with_lan_db() {
  env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD "$@"
}

if [[ ! -f "${RUN_META_PATH}" ]]; then
  echo "ERROR: run_meta が無い: ${RUN_META_PATH}" >&2
  exit 1
fi

log "週次 Stage1 deploy バックフィル開始 week=${WEEK_LABEL}"
log "  run_meta=${RUN_META_PATH}"
log "  run_config=${RUN_CONFIG_PATH}"

run_with_lan_db uv run task analysis:run-weekly-pipeline -- \
  --week-label "${WEEK_LABEL}" \
  --refresh-weekly-stage1-only \
  --run-meta-path "${RUN_META_PATH}" \
  --run-config-path "${RUN_CONFIG_PATH}" \
  --confirmed-odds-source "${CONFIRMED_ODDS}" \
  --count-for-cg1 \
  --skip-comparison-report

META_PRED="$(dirname "${RUN_META_PATH}")/predictions_meta.csv"
if [[ "${SKIP_DLC1:-0}" != "1" && -f "${META_PRED}" ]]; then
  log "乖離監査 (deploy 基準 · 再スコア済み)"
  dlc1_run_divergence_audit_only "${META_PRED}" "${WEEK_LABEL}" || log "WARN: 乖離監査失敗"
fi

log "Done. Review artifacts/monitoring/mvp_weekly/${WEEK_LABEL}.json"
