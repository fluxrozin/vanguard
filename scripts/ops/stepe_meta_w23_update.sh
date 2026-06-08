#!/usr/bin/env bash
# stepe shadow メタ更新（w23）— Stage1 再実行 → build_meta_dataset → meta-model-run → shadow 週次。
# L1 本番 artifacts/models はバックアップ/復元で保護する。meta-model-run の live 書出は VANGUARD_MODELS_DIR=staging。
# 正本: operations-guide §3.1.1 R1–R3 · execution-backlog shadow stepe
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

WEEK_LABEL="${WEEK_LABEL:-2026w23}"
TEST_END="${TEST_END:-2026-06-07}"
START_STEP="${START_STEP:-0}"
SKIP_SHADOW_WEEKLY="${SKIP_SHADOW_WEEKLY:-0}"

STEPE_CONFIG="${STEPE_CONFIG:-configs/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13.toml}"
SHADOW_META="${SHADOW_META:-configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml}"
STEPE_META_OUT="${STEPE_META_OUT:-artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds_stepe_w098_w13.csv}"
CONFIRMED_ODDS="${CONFIRMED_ODDS:-artifacts/confirmed_odds/full_confirmed_odds_p0a_${WEEK_LABEL}_test_end_${TEST_END//-/}.csv}"

L1_RUN_DIR="${L1_RUN_DIR:-artifacts/backtest/layer1_pure_wf_l1_1_i2_20260602/20260602-121724}"
L1_META_RUN_DIR="${L1_META_RUN_DIR:-}"
BACKUP_DIR="${BACKUP_DIR:-artifacts/models_backup_l1_production_${WEEK_LABEL}_$(date +%Y%m%d)}"
STEPE_MODELS_STAGING="${STEPE_MODELS_STAGING:-artifacts/models_stepe_staging}"

log() { echo "[stepe_meta] $(date -Iseconds) $*"; }

run_with_lan_db() {
  env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD "$@"
}

_latest_run_dir() {
  local base="$1"
  ls -1dt "${base}"/*/ 2>/dev/null | head -1 | sed 's:/$::'
}

_restore_l1_production_models() {
  if [[ ! -d "${BACKUP_DIR}" ]]; then
    log "WARN: backup 無し — L1 復元をスキップ"
    return
  fi
  log "restore L1 production models ← ${BACKUP_DIR}"
  cp -a "${BACKUP_DIR}/." artifacts/models/
  if [[ -n "${L1_META_RUN_DIR}" && -d "${L1_META_RUN_DIR}" ]]; then
    for f in meta_model.joblib meta_feature_columns.json meta_fill_values.json meta_run_meta.json meta_feature_fill_values.json meta_deployment_meta.json meta_embedding_pca.joblib; do
      if [[ -f "${L1_META_RUN_DIR}/${f}" ]]; then
        cp -a "${L1_META_RUN_DIR}/${f}" artifacts/models/
      fi
    done
    if [[ -d "${L1_META_RUN_DIR}/models" ]]; then
      cp -a "${L1_META_RUN_DIR}/models/." artifacts/models/
    fi
    log "  merged L1 meta live ← ${L1_META_RUN_DIR}"
  fi
}

trap '_restore_l1_production_models' EXIT

if [[ -z "${L1_META_RUN_DIR}" ]]; then
  L1_META_RUN_DIR="$(_latest_run_dir artifacts/meta_model/meta_model_layer1_pure_l1_1_i2_production_w23_20260602)"
fi

if [[ ! -f "${CONFIRMED_ODDS}" ]]; then
  echo "ERROR: 確定オッズ CSV が無い: ${CONFIRMED_ODDS}" >&2
  exit 1
fi

if [[ "${START_STEP}" -le 0 ]]; then
  log "Step 0: backup L1 production artifacts/models → ${BACKUP_DIR}"
  mkdir -p "${BACKUP_DIR}"
  cp -a artifacts/models/. "${BACKUP_DIR}/"
  log "  L1_META_RUN_DIR=${L1_META_RUN_DIR}"
fi

STEPE_RUN_DIR="${STEPE_RUN_DIR:-}"
if [[ "${START_STEP}" -le 1 ]]; then
  log "Step 1: stepe profitability_runner (test_end=${TEST_END})"
  run_with_lan_db uv run python -m vanguard.analysis.profitability_runner --config "${STEPE_CONFIG}"
  STEPE_RUN_DIR="$(_latest_run_dir artifacts/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13)"
  STEPE_PRED="${STEPE_RUN_DIR}/predictions.csv"
  log "  stepe_run_dir=${STEPE_RUN_DIR}"
  _restore_l1_production_models
fi
STEPE_RUN_DIR="${STEPE_RUN_DIR:-$(_latest_run_dir artifacts/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13)}"
STEPE_PRED="${STEPE_PRED:-${STEPE_RUN_DIR}/predictions.csv}"

if [[ "${START_STEP}" -le 2 ]]; then
  log "Step 2: build_meta_dataset (stepe) → ${STEPE_META_OUT}"
  run_with_lan_db uv run python -m vanguard.analysis.build_meta_dataset \
    --predictions-path "${STEPE_PRED}" \
    --config "${STEPE_CONFIG}" \
    --output-path "${STEPE_META_OUT}" \
    --odds-snapshot t6 \
    --partial-predictions-odds-fallback \
    --confirmed-odds-source "${CONFIRMED_ODDS}" \
    --return-clip-max 20.0
  ROWS="$(wc -l < "${STEPE_META_OUT}")"
  log "  meta_csv_lines=${ROWS}"
fi

if [[ "${START_STEP}" -le 3 ]]; then
  log "Step 3: meta-model-run (stepe shadow · staging models dir)"
  mkdir -p "${STEPE_MODELS_STAGING}"
  VANGUARD_MODELS_DIR="${STEPE_MODELS_STAGING}" run_with_lan_db uv run task analysis:meta-model-run -- \
    --config "${SHADOW_META}"
  META_RUN_DIR="$(_latest_run_dir artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13)"
  log "  meta_run_dir=${META_RUN_DIR}"
  _restore_l1_production_models
fi

if [[ "${SKIP_SHADOW_WEEKLY}" != "1" && "${START_STEP}" -le 4 ]]; then
  log "Step 4: shadow 週次 variant (${WEEK_LABEL})"
  export WEEK_LABEL CONFIRMED_ODDS SHADOW_META
  VANGUARD_MODELS_DIR="${STEPE_MODELS_STAGING}" PYTHONPATH=scripts run_with_lan_db uv run python - <<'PY'
from pathlib import Path
import os

from run_weekly_pipeline import _run_weekly_variant, _slugify_label

week_label = os.environ["WEEK_LABEL"]
confirmed = os.environ["CONFIRMED_ODDS"]
shadow_path = Path(os.environ["SHADOW_META"])
label = f"shadow_{_slugify_label(shadow_path.stem)}"
artifacts = _run_weekly_variant(
    week_label=week_label,
    run_config_path=shadow_path,
    confirmed_odds_source=confirmed or None,
    cf_ref=1.0,
    variant_label=label,
)
print("shadow_weekly_ok", artifacts.run_meta_path, artifacts.predictions_week_path)
PY
  _restore_l1_production_models
fi

log "Done stepe meta ${WEEK_LABEL}."
log "  stepe_run=${STEPE_RUN_DIR}"
log "  meta_csv=${STEPE_META_OUT}"
log "  L1 models restored from ${BACKUP_DIR}"
