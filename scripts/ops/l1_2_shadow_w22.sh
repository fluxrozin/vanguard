#!/usr/bin/env bash
# L1-2: L1-1 stage1 を一時差替 → w22 stage1 推論 → Meta shadow → 週次比較 → divergence → c02 復元。
# 正本: docs/analysis/evidence/layer1_pure_l1_2_shadow_w22_20260602.md · execution-backlog L1-2
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

WEEK_LABEL="${WEEK_LABEL:-2026w22}"
VARIANT="${VARIANT:-l1_1_i2}"
START_STEP="${START_STEP:-0}"
L1_RUN_DIR="${L1_RUN_DIR:-artifacts/backtest/layer1_pure_wf_l1_1_i2_20260602/20260602-121724}"
W22_INFER_CONFIG="${W22_INFER_CONFIG:-configs/backtest/layer1_pure_wf_l1_1_i2_w22_infer_20260602.toml}"
META_CONFIG="${META_CONFIG:-configs/backtest/meta_model_layer1_pure_l1_1_i2_shadow_w22_20260602.toml}"
C02_MODELS="${C02_MODELS:-artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003/20260601-184216/models}"
CONFIRMED_ODDS="${CONFIRMED_ODDS:-artifacts/confirmed_odds/full_confirmed_odds_p0a_2026w22_test_end_20260531.csv}"
META_BASE="${META_BASE:-artifacts/meta_dataset/layer1_l1_1_i2/l1_1_i2_meta_dataset_20260602.csv}"
META_OUT="${META_OUT:-artifacts/meta_dataset/layer1_l1_1_i2/l1_1_i2_meta_dataset_w22_merged_20260602.csv}"
PORTFOLIO_CONFIG="${PORTFOLIO_CONFIG:-artifacts/portfolio_opt/best_portfolio_config.toml}"
BACKUP_DIR="${BACKUP_DIR:-artifacts/models_backup_c02_l1_2_20260602}"
RESTORED=0

log() { echo "[l1_2] $(date -Iseconds) $*"; }

run_db() {
  env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD "$@"
}

_latest_run_dir() {
  local base="$1"
  ls -1dt "${base}"/*/ 2>/dev/null | head -1 | sed 's:/$::'
}

_restore_c02_models() {
  if [[ "${RESTORED}" == "1" ]]; then
    return
  fi
  log "restore c02 models ← ${C02_MODELS}"
  cp -a "${C02_MODELS}/." artifacts/models/
  RESTORED=1
}

trap '_restore_c02_models' EXIT

if [[ "${START_STEP}" -le 0 ]]; then
  log "Step 0: backup c02 models → ${BACKUP_DIR}"
  mkdir -p "${BACKUP_DIR}"
  cp -a artifacts/models/. "${BACKUP_DIR}/"

  log "Step 1: swap artifacts/models ← L1-1 ${L1_RUN_DIR}/models"
  cp -a "${L1_RUN_DIR}/models/." artifacts/models/
fi

W22_RUN_DIR="${W22_RUN_DIR:-}"
if [[ "${START_STEP}" -le 1 ]]; then
  log "Step 1b: w22 stage1 推論 (profitability_runner · DB 必須)"
  run_db uv run python -m vanguard.analysis.profitability_runner --config "${W22_INFER_CONFIG}"
  W22_RUN_DIR="$(_latest_run_dir artifacts/backtest/layer1_pure_wf_l1_1_i2_w22_infer_20260602)"
  log "w22_run_dir=${W22_RUN_DIR}"
fi
W22_RUN_DIR="${W22_RUN_DIR:-$(_latest_run_dir artifacts/backtest/layer1_pure_wf_l1_1_i2_w22_infer_20260602)}"
if [[ -z "${W22_RUN_DIR}" || ! -f "${W22_RUN_DIR}/predictions.csv" ]]; then
  echo "ERROR: w22 推論 predictions がありません。DB 到達後に START_STEP=0 または Step 1b を実行すること。" >&2
  exit 1
fi

if [[ "${START_STEP}" -le 2 ]]; then
  log "Step 2a: build_meta_dataset (L1-1 全期間 · DB 不要)"
  mkdir -p "$(dirname "${META_BASE}")"
  if [[ ! -f "${META_BASE}" ]]; then
    run_db uv run python -m vanguard.analysis.build_meta_dataset \
      --predictions-path "${L1_RUN_DIR}/predictions.csv" \
      --output-path "${META_BASE}" \
      --odds-snapshot t6 \
      --force-predictions-odds-fallback \
      --confirmed-odds-source "${CONFIRMED_ODDS}" \
      --return-clip-max 20.0
  else
    log "Step 2a: skip (既存 ${META_BASE})"
  fi

  W22_META_SLICE="artifacts/meta_dataset/layer1_l1_1_i2/l1_1_i2_meta_dataset_w22_slice_20260602.csv"
  log "Step 2b: build_meta_dataset (w22 slice · ${W22_RUN_DIR})"
  run_db uv run python -m vanguard.analysis.build_meta_dataset \
    --predictions-path "${W22_RUN_DIR}/predictions.csv" \
    --output-path "${W22_META_SLICE}" \
    --odds-snapshot t6 \
    --force-predictions-odds-fallback \
    --confirmed-odds-source "${CONFIRMED_ODDS}" \
    --return-clip-max 20.0

  log "Step 2c: merge meta base + w22 slice → ${META_OUT}"
  run_db uv run python -c "
import pandas as pd
from pathlib import Path
base = pd.read_csv('${META_BASE}')
w22 = pd.read_csv('${W22_META_SLICE}')
keys = ['race_id', 'horse_number']
out = pd.concat([base, w22], ignore_index=True).drop_duplicates(subset=keys, keep='last')
out_path = Path('${META_OUT}')
out_path.parent.mkdir(parents=True, exist_ok=True)
out.to_csv(out_path, index=False)
print('merged_rows', len(out), 'w22_rows', len(w22))
"

  # meta TOML の input_path を merged に合わせる（一時上書きは環境変数で渡す）
  export L1_2_META_INPUT="${META_OUT}"
fi

META_INPUT="${L1_2_META_INPUT:-${META_OUT}}"
if [[ ! -f "${META_INPUT}" ]]; then
  META_INPUT="${META_BASE}"
fi

if [[ "${START_STEP}" -le 3 ]]; then
  log "Step 3: meta-model-run (input=${META_INPUT})"
  META_CONFIG_RUN="${META_CONFIG}.run"
  sed "s|input_path = .*|input_path = \"${META_INPUT}\"|" "${META_CONFIG}" > "${META_CONFIG_RUN}"
  run_db uv run task analysis:meta-model-run -- --config "${META_CONFIG_RUN}"
  rm -f "${META_CONFIG_RUN}"
fi

META_RUN_DIR="${META_RUN_DIR:-$(_latest_run_dir artifacts/meta_model/meta_model_layer1_pure_l1_1_i2_shadow_w22_20260602)}"
META_PRED="${META_RUN_DIR}/predictions_meta.csv"
META_RUN_META="${META_RUN_DIR}/run_meta.json"
log "meta_run_dir=${META_RUN_DIR}"

PRED_WEEK="artifacts/monitoring/mvp_weekly/${WEEK_LABEL}_predictions_meta_week_${VARIANT}.csv"
if [[ "${START_STEP}" -le 4 ]]; then
  log "Step 4: filter-weekly-predictions → ${PRED_WEEK}"
  run_db uv run task analysis:filter-weekly-predictions -- \
    --week-label "${WEEK_LABEL}" \
    --input-path "${META_PRED}" \
    --output-path "${PRED_WEEK}" \
    --no-enrich-style-from-db
  W22_ROWS="$(wc -l < "${PRED_WEEK}" | tr -d ' ')"
  if [[ "${W22_ROWS}" -le 1 ]]; then
    echo "ERROR: w22 週次予測が 0 件。w22 stage1 推論と meta merge を確認すること。" >&2
    exit 1
  fi
fi

if [[ "${START_STEP}" -le 5 ]]; then
  log "Step 5: portfolio-audit-only (variant=${VARIANT})"
  uv run python scripts/run_weekly_pipeline.py \
    --portfolio-audit-only \
    --week-label "${WEEK_LABEL}" \
    --run-meta-path "${META_RUN_META}" \
    --predictions-week-path "${PRED_WEEK}" \
    --portfolio-config-path "${PORTFOLIO_CONFIG}" \
    --variant-label "${VARIANT}"
fi

DIVERGE_OUT="artifacts/monitoring/prediction_source_divergence_20260602_l1_2_w22.json"
if [[ "${START_STEP}" -le 6 ]]; then
  log "Step 6: prediction_source_divergence (L1 stage1 載せ替え中 · DB 必須)"
  run_db uv run task analysis:audit-prediction-source-divergence -- \
    --predictions-meta-path "${META_PRED}" \
    --max-races 100 \
    --output-path "${DIVERGE_OUT}"
fi

log "Step 7: restore c02 models"
_restore_c02_models
trap - EXIT

log "Step 8: shadow vs primary 比較 JSON"
COMPARE_OUT="artifacts/monitoring/mvp_weekly/shadow_comparison/${WEEK_LABEL}_l1_1_i2_vs_primary.json"
mkdir -p "$(dirname "${COMPARE_OUT}")"
uv run python -c "
import json
from pathlib import Path

def load(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))

primary_path = Path('artifacts/monitoring/mvp_weekly/${WEEK_LABEL}.json')
shadow_metrics = Path('artifacts/monitoring/mvp_weekly/${WEEK_LABEL}_${VARIANT}_metrics_by_bet_type.json')
out = {
    'week_label': '${WEEK_LABEL}',
    'variant': '${VARIANT}',
    'primary_weekly': load(primary_path) if primary_path.is_file() else None,
    'shadow_metrics_by_bet_type': load(shadow_metrics) if shadow_metrics.is_file() else None,
    'shadow_run_meta': '${META_RUN_META}',
    'shadow_predictions_week': '${PRED_WEEK}',
}
Path('${COMPARE_OUT}').write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
print('wrote', '${COMPARE_OUT}')
"

log "Done L1-2 shadow w22."
log "  meta_input=${META_INPUT}"
log "  meta_run=${META_RUN_DIR}"
log "  divergence=${DIVERGE_OUT}"
log "  compare=${COMPARE_OUT}"
