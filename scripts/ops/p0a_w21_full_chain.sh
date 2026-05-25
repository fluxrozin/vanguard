#!/usr/bin/env bash
# P0-A 2026w21 全鎖（データ到達確認 → R1 → strict export → R2 → R4）。
# 正本: docs/guide/execution-backlog.md P0-B.1
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

WEEK_LABEL="${WEEK_LABEL:-2026w21}"
TEST_END="${TEST_END:-2026-05-24}"
WEEK_PROBE_START="${WEEK_PROBE_START:-2026-05-18}"
WEEK_PROBE_END="${WEEK_PROBE_END:-2026-05-24}"

C02_CONFIG="configs/backtest/p44_stage2_high_n_cell/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003.toml"
STEPE_CONFIG="configs/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13.toml"
PRIMARY_META="configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml"
SHADOW_META="configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml"

C02_META_OUT="artifacts/meta_dataset/p44_c02_adoption/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003_meta_dataset.csv"
STEPE_META_OUT="artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds_stepe_w098_w13.csv"
CONFIRMED_ODDS_OUT="artifacts/confirmed_odds/full_confirmed_odds_p0a_${WEEK_LABEL}_test_end_${TEST_END//-/}.csv"

log() { echo "[p0a_w21] $(date -Iseconds) $*"; }

run_with_lan_db() {
  env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD "$@"
}

_latest_run_dir() {
  local base="$1"
  ls -1dt "${base}"/*/ 2>/dev/null | head -1 | sed 's:/$::'
}

log "Step 0: DB 到達確認 (${WEEK_PROBE_START}..${WEEK_PROBE_END})"
ROWS="$(run_with_lan_db uv run python -c "
from vanguard.analysis.data_loader import load_race_entries
df = load_race_entries(start_date='${WEEK_PROBE_START}', end_date='${WEEK_PROBE_END}', statement_timeout_ms=120000)
print(len(df))
" 2>/dev/null | tail -1)"
if [[ "${ROWS}" == "0" ]]; then
  echo "ERROR: DB に ${WEEK_LABEL} 相当の出走行が 0 件。P0-A を中止する。" >&2
  exit 1
fi
log "DB rows=${ROWS}"

log "Step 1a: c02 profitability_runner (test_end=${TEST_END})"
run_with_lan_db uv run python -m vanguard.analysis.profitability_runner --config "${C02_CONFIG}"

C02_RUN_DIR="$(_latest_run_dir artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003)"
C02_PRED="${C02_RUN_DIR}/predictions.csv"
log "c02 run_dir=${C02_RUN_DIR}"

log "Step 1b: stepe profitability_runner"
run_with_lan_db uv run python -m vanguard.analysis.profitability_runner --config "${STEPE_CONFIG}"

STEPE_RUN_DIR="$(_latest_run_dir artifacts/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13)"
STEPE_PRED="${STEPE_RUN_DIR}/predictions.csv"
log "stepe run_dir=${STEPE_RUN_DIR}"

log "Step 2: strict 確定オッズ export → ${CONFIRMED_ODDS_OUT}"
mkdir -p artifacts/confirmed_odds
run_with_lan_db uv run task analysis:export-confirmed-odds-for-predictions -- \
  --predictions-path "${C02_PRED}" \
  --output-path "${CONFIRMED_ODDS_OUT}" \
  --strict

log "Step 3a: build_meta_dataset (primary c02)"
run_with_lan_db uv run python -m vanguard.analysis.build_meta_dataset \
  --predictions-path "${C02_PRED}" \
  --config "${C02_CONFIG}" \
  --output-path "${C02_META_OUT}" \
  --odds-snapshot t6 \
  --partial-predictions-odds-fallback \
  --confirmed-odds-source "${CONFIRMED_ODDS_OUT}" \
  --return-clip-max 20.0

log "Step 3b: build_meta_dataset (shadow stepe)"
run_with_lan_db uv run python -m vanguard.analysis.build_meta_dataset \
  --predictions-path "${STEPE_PRED}" \
  --config "${STEPE_CONFIG}" \
  --output-path "${STEPE_META_OUT}" \
  --odds-snapshot t6 \
  --partial-predictions-odds-fallback \
  --confirmed-odds-source "${CONFIRMED_ODDS_OUT}" \
  --return-clip-max 20.0

log "Step 4: run-weekly-pipeline (${WEEK_LABEL})"
run_with_lan_db uv run task analysis:run-weekly-pipeline -- \
  --week-label "${WEEK_LABEL}" \
  --run-config-path "${PRIMARY_META}" \
  --shadow-config-path "${SHADOW_META}" \
  --confirmed-odds-source "${CONFIRMED_ODDS_OUT}" \
  --count-for-cg1

SNAP="artifacts/monitoring/mvp_weekly/status_snapshots/$(date +%Y%m%d)_p0b_${WEEK_LABEL}_check_weekly_operation_status.json"
mkdir -p "$(dirname "${SNAP}")"
log "Step 5: check-weekly-operation-status → ${SNAP}"
uv run task analysis:check-weekly-operation-status -- \
  --week-label "${WEEK_LABEL}" \
  --output-json "${SNAP}" \
  --no-fail-on-check

log "Done. Review:"
log "  mvp_weekly/${WEEK_LABEL}.json"
log "  ${SNAP}"
log "  c02_run=${C02_RUN_DIR}"
log "  stepe_run=${STEPE_RUN_DIR}"
log "  confirmed_odds=${CONFIRMED_ODDS_OUT}"
