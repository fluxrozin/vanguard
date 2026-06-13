#!/usr/bin/env bash
# DL-C1 PR-DLC-3: deploy 再スコア 100 レース + 乖離監査（deploy vs realtime）。
# 正本: docs/analysis/evidence/pipeline_stage1_deploy_rescore_entry_20260613.md · Phase 4 受入
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

META_PRED="${META_PRED:-artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260601-221724/predictions_meta.csv}"
MAX_RACES="${MAX_RACES:-100}"
DATE_LABEL="${DATE_LABEL:-$(date +%Y%m%d)}"
LOG_PATH="${LOG_PATH:-artifacts/monitoring/dlc1_deploy_spike_${DATE_LABEL}.log}"
DEPLOY_OUT="${DEPLOY_OUT:-$(dirname "${META_PRED}")/predictions_meta_deploy.csv}"
FAILURES_JSON="${FAILURES_JSON:-$(dirname "${DEPLOY_OUT}")/rescore_failures.json}"
DIVERGE_OOF_OUT="${DIVERGE_OOF_OUT:-artifacts/monitoring/prediction_source_divergence_${DATE_LABEL}_oof_baseline.json}"
DIVERGE_DEPLOY_OUT="${DIVERGE_DEPLOY_OUT:-artifacts/monitoring/prediction_source_divergence_${DATE_LABEL}_deploy.json}"
RESUME="${RESUME:-0}"

log() { echo "[dlc1_spike] $(date -Iseconds) $*"; }

run_db() {
  env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD "$@"
}

if [[ ! -f "${META_PRED}" ]]; then
  echo "ERROR: predictions_meta.csv がありません: ${META_PRED}" >&2
  exit 1
fi

RESUME_FLAG=()
if [[ "${RESUME}" == "1" ]]; then
  RESUME_FLAG=(--resume)
fi

log "Step 1: deploy 再スコア max_races=${MAX_RACES} input=${META_PRED}"
run_db uv run task analysis:rescore-predictions-meta-deploy -- \
  --input "${META_PRED}" \
  --output "${DEPLOY_OUT}" \
  --failures-path "${FAILURES_JSON}" \
  --max-races "${MAX_RACES}" \
  "${RESUME_FLAG[@]}"

if [[ ! -f "${DEPLOY_OUT}" ]]; then
  echo "ERROR: deploy CSV が生成されませんでした: ${DEPLOY_OUT}" >&2
  exit 1
fi

log "Step 2: 乖離監査 OOF 基準（比較用）"
run_db uv run task analysis:audit-prediction-source-divergence -- \
  --predictions-meta-path "${META_PRED}" \
  --max-races "${MAX_RACES}" \
  --output-path "${DIVERGE_OOF_OUT}" \
  --stage1-source oof

log "Step 3: 乖離監査 deploy 基準（Phase 4 閾値）"
run_db uv run task analysis:audit-prediction-source-divergence -- \
  --predictions-meta-path "${DEPLOY_OUT}" \
  --max-races "${MAX_RACES}" \
  --output-path "${DIVERGE_DEPLOY_OUT}" \
  --stage1-source deploy \
  --warn-l1 0.05 \
  --warn-top-match-rate 0.90

log "Done DL-C1 deploy spike."
log "  meta_input=${META_PRED}"
log "  deploy_out=${DEPLOY_OUT}"
log "  failures=${FAILURES_JSON}"
log "  divergence_oof=${DIVERGE_OOF_OUT}"
log "  divergence_deploy=${DIVERGE_DEPLOY_OUT}"
