#!/usr/bin/env bash
# L1 P0-A 全鎖（DB 到達後）— layer1_pure stage1 推論 → strict 確定オッズ → meta merge → R4 → 週次ヘルス。
# 正本: execution-backlog L1-3 残 · P0-B.1（L1 鎖）· docs/analysis/evidence/l1_p0_w23_prep_20260602.md
# c02 別枠全鎖は scripts/ops/p0a_w21_full_chain.sh を使用する。
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

WEEK_LABEL="${WEEK_LABEL:-2026w23}"
TEST_END="${TEST_END:-2026-06-07}"
WEEK_PROBE_START="${WEEK_PROBE_START:-2026-06-01}"
WEEK_PROBE_END="${WEEK_PROBE_END:-2026-06-07}"
START_STEP="${START_STEP:-0}"
SKIP_PREFLIGHT="${SKIP_PREFLIGHT:-0}"

L1_RUN_DIR="${L1_RUN_DIR:-artifacts/backtest/layer1_pure_wf_l1_1_i2_20260602/20260602-121724}"
STAGE1_CONFIG="${STAGE1_CONFIG:-configs/backtest/layer1_pure_wf_l1_1_i2_w23_infer_20260602.toml}"
PRIMARY_META="${PRIMARY_META:-configs/backtest/meta_model_layer1_pure_l1_1_i2_production_w23_20260602.toml}"
SHADOW_META="${SHADOW_META:-configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml}"

META_BASE="${META_BASE:-artifacts/meta_dataset/layer1_l1_1_i2/l1_1_i2_meta_dataset_w22_merged_20260602.csv}"
META_OUT="${META_OUT:-artifacts/meta_dataset/layer1_l1_1_i2/l1_1_i2_meta_dataset_w23_merged_20260602.csv}"
CONFIRMED_ODDS_OUT="artifacts/confirmed_odds/full_confirmed_odds_p0a_${WEEK_LABEL}_test_end_${TEST_END//-/}.csv"

log() { echo "[p0a_l1] $(date -Iseconds) $*"; }

run_with_lan_db() {
  env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD "$@"
}

_latest_run_dir() {
  local base="$1"
  ls -1dt "${base}"/*/ 2>/dev/null | head -1 | sed 's:/$::'
}

run_preflight() {
  log "Step 0.5: L1 P0-A preflight (stage1 + primary meta · ${WEEK_LABEL} · expected=${TEST_END})"
  uv run task analysis:check-p0a-l1-preflight -- \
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
    echo "ERROR: DB に ${WEEK_LABEL} 相当の出走行が 0 件。L1 P0-A を中止する。" >&2
    exit 1
  fi
  log "DB rows=${ROWS}"
fi

if [[ "${SKIP_PREFLIGHT}" != "1" ]]; then
  run_preflight
fi

L1_INFER_RUN_DIR="${L1_INFER_RUN_DIR:-}"
if [[ "${START_STEP}" -ge 4 ]]; then
  L1_INFER_RUN_DIR="${L1_INFER_RUN_DIR:-$(_latest_run_dir artifacts/backtest/layer1_pure_wf_l1_1_i2_w23_infer_20260602)}"
  L1_PRED="${L1_INFER_RUN_DIR}/predictions.csv"
  if [[ ! -f "${CONFIRMED_ODDS_OUT}" ]]; then
    echo "ERROR: 確定オッズ CSV が存在しない: ${CONFIRMED_ODDS_OUT}" >&2
    exit 1
  fi
  if [[ ! -f "${META_OUT}" ]]; then
    echo "ERROR: merged meta CSV が存在しない: ${META_OUT}" >&2
    exit 1
  fi
  log "再開: infer_run=${L1_INFER_RUN_DIR} confirmed_odds=${CONFIRMED_ODDS_OUT} meta_out=${META_OUT}"
fi

if [[ "${START_STEP}" -le 1 ]]; then
  if [[ ! -d "${L1_RUN_DIR}/models" ]]; then
    echo "ERROR: L1-1 models が無い: ${L1_RUN_DIR}/models（L1-3 本番または L1_RUN_DIR を確認）" >&2
    exit 1
  fi
  log "Step 1: w23 stage1 推論 (profitability_runner · artifacts/models は L1-3 本番想定)"
  run_with_lan_db uv run python -m vanguard.analysis.profitability_runner --config "${STAGE1_CONFIG}"
  L1_INFER_RUN_DIR="$(_latest_run_dir artifacts/backtest/layer1_pure_wf_l1_1_i2_w23_infer_20260602)"
  L1_PRED="${L1_INFER_RUN_DIR}/predictions.csv"
  log "infer run_dir=${L1_INFER_RUN_DIR}"
fi
L1_INFER_RUN_DIR="${L1_INFER_RUN_DIR:-$(_latest_run_dir artifacts/backtest/layer1_pure_wf_l1_1_i2_w23_infer_20260602)}"
L1_PRED="${L1_PRED:-${L1_INFER_RUN_DIR}/predictions.csv}"

if [[ "${START_STEP}" -le 2 ]]; then
  log "Step 2: strict 確定オッズ export → ${CONFIRMED_ODDS_OUT}"
  mkdir -p artifacts/confirmed_odds
  run_with_lan_db uv run task analysis:export-confirmed-odds-for-predictions -- \
    --predictions-path "${L1_PRED}" \
    --output-path "${CONFIRMED_ODDS_OUT}" \
    --strict
fi

if [[ "${START_STEP}" -le 3 ]]; then
  W23_META_SLICE="artifacts/meta_dataset/layer1_l1_1_i2/l1_1_i2_meta_dataset_w23_slice_20260602.csv"
  if [[ ! -f "${META_BASE}" ]]; then
    log "Step 3a: build_meta_dataset (L1-1 全期間 base · ${L1_RUN_DIR})"
    mkdir -p "$(dirname "${META_BASE}")"
    run_with_lan_db uv run python -m vanguard.analysis.build_meta_dataset \
      --predictions-path "${L1_RUN_DIR}/predictions.csv" \
      --output-path "${META_BASE}" \
      --odds-snapshot t6 \
      --force-predictions-odds-fallback \
      --confirmed-odds-source "${CONFIRMED_ODDS_OUT}" \
      --return-clip-max 20.0
  else
    log "Step 3a: skip (既存 ${META_BASE})"
  fi

  log "Step 3b: build_meta_dataset (w23 slice · ${L1_PRED})"
  run_with_lan_db uv run python -m vanguard.analysis.build_meta_dataset \
    --predictions-path "${L1_PRED}" \
    --output-path "${W23_META_SLICE}" \
    --odds-snapshot t6 \
    --force-predictions-odds-fallback \
    --confirmed-odds-source "${CONFIRMED_ODDS_OUT}" \
    --return-clip-max 20.0

  log "Step 3c: merge meta base + w23 slice → ${META_OUT}"
  run_with_lan_db uv run python -c "
import pandas as pd
from pathlib import Path
base = pd.read_csv('${META_BASE}')
w23 = pd.read_csv('${W23_META_SLICE}')
keys = ['race_id', 'horse_number']
out = pd.concat([base, w23], ignore_index=True).drop_duplicates(subset=keys, keep='last')
out_path = Path('${META_OUT}')
out_path.parent.mkdir(parents=True, exist_ok=True)
out.to_csv(out_path, index=False)
print('merged_rows', len(out), 'w23_rows', len(w23))
"
fi

META_CONFIG_RUN="${PRIMARY_META}.run"
sed "s|input_path = .*|input_path = \"${META_OUT}\"|" "${PRIMARY_META}" > "${META_CONFIG_RUN}"

log "Step 4: run-weekly-pipeline (${WEEK_LABEL} · L1 primary)"
run_with_lan_db uv run task analysis:run-weekly-pipeline -- \
  --week-label "${WEEK_LABEL}" \
  --run-config-path "${META_CONFIG_RUN}" \
  --shadow-config-path "${SHADOW_META}" \
  --confirmed-odds-source "${CONFIRMED_ODDS_OUT}" \
  --count-for-cg1
rm -f "${META_CONFIG_RUN}"

SNAP="artifacts/monitoring/mvp_weekly/status_snapshots/$(date +%Y%m%d)_p0b_${WEEK_LABEL}_l1_check_weekly_operation_status.json"
mkdir -p "$(dirname "${SNAP}")"
log "Step 5: check-weekly-operation-status → ${SNAP}"
uv run task analysis:check-weekly-operation-status -- \
  --week-label "${WEEK_LABEL}" \
  --output-json "${SNAP}" \
  --no-fail-on-check || log "WARN: check-weekly-operation-status failed (週次 JSON 未生成の可能性)"

log "Step 6: prediction_source_divergence (本番 L1)"
DIVERGE_OUT="artifacts/monitoring/prediction_source_divergence_${WEEK_LABEL}_l1_production.json"
META_RUN_DIR="$(_latest_run_dir artifacts/meta_model/meta_model_layer1_pure_l1_1_i2_production_w23_20260602)"
if [[ -f "${META_RUN_DIR}/predictions_meta.csv" ]]; then
  run_with_lan_db uv run task analysis:audit-prediction-source-divergence -- \
    --predictions-meta-path "${META_RUN_DIR}/predictions_meta.csv" \
    --max-races 100 \
    --output-path "${DIVERGE_OUT}" || log "WARN: divergence audit failed"
fi

log "Done L1 P0-A ${WEEK_LABEL}."
log "  mvp_weekly/${WEEK_LABEL}.json"
log "  ${SNAP}"
log "  infer_run=${L1_INFER_RUN_DIR}"
log "  confirmed_odds=${CONFIRMED_ODDS_OUT}"
log "  meta_merged=${META_OUT}"
