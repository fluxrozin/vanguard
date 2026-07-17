#!/usr/bin/env bash
# P0-A 全鎖（DB 到達確認 → preflight → R1 → strict export → R2 → R4 → Step 5）。
# 正本: docs/guide/operations-guide.md §3.1.1 · execution-backlog.md P0-B.1
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
# shellcheck disable=SC1091
source "${ROOT}/scripts/ops/lib/dlc1_p0_steps.sh"

WEEK_LABEL="${WEEK_LABEL:-2026w22}"
TEST_END="${TEST_END:-2026-05-31}"
WEEK_PROBE_START="${WEEK_PROBE_START:-2026-05-25}"
WEEK_PROBE_END="${WEEK_PROBE_END:-2026-05-31}"
# 0=全鎖, 4=run-weekly-pipeline 以降（R1–R3 済み再開）
START_STEP="${START_STEP:-0}"
SKIP_PREFLIGHT="${SKIP_PREFLIGHT:-0}"

C02_CONFIG="configs/backtest/p44_stage2_high_n_cell/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003.toml"
STEPE_CONFIG="configs/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13.toml"
PRIMARY_META="configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml"
SHADOW_META="configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml"
PRIMARY_META_RUN_NAME="meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13"

C02_META_OUT="artifacts/meta_dataset/p44_c02_adoption/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003_meta_dataset.csv"
STEPE_META_OUT="artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds_stepe_w098_w13.csv"
CONFIRMED_ODDS_OUT="artifacts/confirmed_odds/full_confirmed_odds_p0a_${WEEK_LABEL}_test_end_${TEST_END//-/}.csv"

log() { echo "[p0a_w21] $(date -Iseconds) $*"; }

run_with_lan_db() {
  env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD "$@"
}

_latest_run_dir() {
  # LEGACY_ODDS のみ存在する構成で、非 LEGACY グロブ欠落が pipefail+set -e を落とさないようにする
  # （2026w26 / 2026w27 で R1 直後に中断した既知問題）
  local base="$1"
  local found
  found="$(
    {
      ls -1dt "${base}_LEGACY_ODDS"/*/ 2>/dev/null || true
      ls -1dt "${base}"/*/ 2>/dev/null || true
    } | head -1 | sed 's:/$::'
  )"
  if [[ -z "${found}" ]]; then
    echo "ERROR: run dir not found under ${base} or ${base}_LEGACY_ODDS" >&2
    return 1
  fi
  printf '%s\n' "${found}"
}

run_preflight() {
  log "Step 0.5: P0-A preflight (4 TOML test_end vs ${WEEK_LABEL}, expected=${TEST_END})"
  uv run task analysis:check-p0a-preflight -- \
    --week-label "${WEEK_LABEL}" \
    --expected-test-end "${TEST_END}"
}

if [[ "${START_STEP}" -le 0 ]]; then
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
fi

if [[ "${SKIP_PREFLIGHT}" != "1" ]]; then
  run_preflight
fi

if [[ "${START_STEP}" -ge 2 ]]; then
  # Step 2 以降からの再開は R1 成果物（predictions.csv）を既存 run から解決する
  C02_RUN_DIR="${C02_RUN_DIR:-$(_latest_run_dir artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003)}"
  STEPE_RUN_DIR="${STEPE_RUN_DIR:-$(_latest_run_dir artifacts/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13)}"
  C02_PRED="${C02_RUN_DIR}/predictions.csv"
  STEPE_PRED="${STEPE_RUN_DIR}/predictions.csv"
  if [[ "${START_STEP}" -ge 3 && ! -f "${CONFIRMED_ODDS_OUT}" ]]; then
    echo "ERROR: 確定オッズ CSV が存在しない: ${CONFIRMED_ODDS_OUT}" >&2
    echo "R1–R3 済み再開時は START_STEP と CONFIRMED_ODDS_OUT を確認すること。" >&2
    exit 1
  fi
  log "再開: c02_run=${C02_RUN_DIR} stepe_run=${STEPE_RUN_DIR} confirmed_odds=${CONFIRMED_ODDS_OUT}"
fi

if [[ "${START_STEP}" -le 1 ]]; then
  if [[ "${SKIP_C02:-0}" == "1" ]]; then
    C02_RUN_DIR="${C02_RUN_DIR:-$(_latest_run_dir artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003)}"
    C02_PRED="${C02_RUN_DIR}/predictions.csv"
    log "Step 1a: SKIP_C02=1 — 既存 c02 を使用 run_dir=${C02_RUN_DIR}"
    if [[ ! -f "${C02_PRED}" ]]; then
      echo "ERROR: C02 predictions が無い: ${C02_PRED}" >&2
      exit 1
    fi
  else
    log "Step 1a: c02 profitability_runner ([period].test_end は TOML 正本・preflight 済)"
    run_with_lan_db uv run python -m vanguard.analysis.profitability_runner --config "${C02_CONFIG}"

    C02_RUN_DIR="$(_latest_run_dir artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003)"
    C02_PRED="${C02_RUN_DIR}/predictions.csv"
    log "c02 run_dir=${C02_RUN_DIR}"
  fi

  log "Step 1b: stepe profitability_runner"
  run_with_lan_db uv run python -m vanguard.analysis.profitability_runner --config "${STEPE_CONFIG}"

  STEPE_RUN_DIR="$(_latest_run_dir artifacts/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13)"
  STEPE_PRED="${STEPE_RUN_DIR}/predictions.csv"
  log "stepe run_dir=${STEPE_RUN_DIR}"
fi

if [[ "${START_STEP}" -le 2 ]]; then
  log "Step 2: strict 確定オッズ export → ${CONFIRMED_ODDS_OUT}"
  mkdir -p artifacts/confirmed_odds
  run_with_lan_db uv run task analysis:export-confirmed-odds-for-predictions -- \
    --predictions-path "${C02_PRED}" \
    --output-path "${CONFIRMED_ODDS_OUT}" \
    --strict
fi

if [[ "${START_STEP}" -le 3 ]]; then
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
fi

log "Step 4: run-weekly-pipeline (${WEEK_LABEL})"
# rollback_guardrail_streak 等で primary が stop でも週次成果物・shadow を完走させる（w26 運用と同型）
WEEKLY_EXTRA=()
if [[ "${CONTINUE_ON_PRIMARY_STOP:-1}" == "1" ]]; then
  WEEKLY_EXTRA+=(--continue-on-primary-stop)
fi
run_with_lan_db uv run task analysis:run-weekly-pipeline -- \
  --week-label "${WEEK_LABEL}" \
  --run-config-path "${PRIMARY_META}" \
  --shadow-config-path "${SHADOW_META}" \
  --confirmed-odds-source "${CONFIRMED_ODDS_OUT}" \
  --count-for-cg1 \
  "${WEEKLY_EXTRA[@]}"

if [[ "${START_STEP}" -le 4 && "${SKIP_DLC1:-0}" != "1" ]]; then
  META_RUN_DIR="$(dlc1_latest_meta_run_dir "${PRIMARY_META_RUN_NAME}")"
  if [[ -n "${META_RUN_DIR}" && -f "${META_RUN_DIR}/predictions_meta.csv" ]]; then
    log "Step 4.5: DL-C1 deploy 再スコア + 乖離監査 (primary meta Run)"
    dlc1_run_post_meta_steps "${META_RUN_DIR}/predictions_meta.csv" "${WEEK_LABEL}"
  else
    log "WARN: primary meta Run が見つからない — DL-C1 をスキップ"
  fi
fi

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
