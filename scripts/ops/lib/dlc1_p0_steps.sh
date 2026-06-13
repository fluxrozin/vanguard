#!/usr/bin/env bash
# DL-C1 P0 共通 — Meta Run 後の deploy 再スコア + 乖離監査。
# 正本: docs/analysis/evidence/pipeline_stage1_deploy_rescore_entry_20260613.md · PR-DLC-4
# 用法: source "$(dirname "$0")/lib/dlc1_p0_steps.sh"

_dlc1_run() {
  if declare -f run_with_lan_db >/dev/null 2>&1; then
    run_with_lan_db "$@"
  elif declare -f run_db >/dev/null 2>&1; then
    run_db "$@"
  else
    env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD "$@"
  fi
}

dlc1_latest_meta_run_dir() {
  local meta_run_name="$1"
  ls -1dt "artifacts/meta_model/${meta_run_name}"/*/ 2>/dev/null | head -1 | sed 's:/$::'
}

# Meta Run 直後に deploy 再スコアと乖離監査を実行する。
# 引数: meta_predictions_path week_label [date_label]
dlc1_run_post_meta_steps() {
  local meta_pred="$1"
  local week_label="$2"
  local date_label="${3:-$(date +%Y%m%d)}"

  if [[ "${SKIP_DLC1:-0}" == "1" ]]; then
    echo "[dlc1_p0] SKIP_DLC1=1 — deploy 再スコア/監査をスキップ"
    return 0
  fi

  if [[ ! -f "${meta_pred}" ]]; then
    echo "[dlc1_p0] WARN: predictions_meta.csv がありません: ${meta_pred}" >&2
    return 0
  fi

  local deploy_out
  deploy_out="$(dirname "${meta_pred}")/predictions_meta_deploy.csv"
  local failures_json
  failures_json="$(dirname "${deploy_out}")/rescore_failures.json"
  local diverge_oof_out="artifacts/monitoring/prediction_source_divergence_${week_label}_${date_label}_oof.json"
  local diverge_deploy_out="artifacts/monitoring/prediction_source_divergence_${week_label}_${date_label}_deploy.json"

  local resume_flag=()
  if [[ -f "${deploy_out}" ]]; then
    resume_flag=(--resume)
  fi

  local max_races_flag=()
  if [[ -n "${DLC1_RESCORE_MAX_RACES:-}" ]]; then
    max_races_flag=(--max-races "${DLC1_RESCORE_MAX_RACES}")
  fi

  echo "[dlc1_p0] Step: deploy 再スコア input=${meta_pred}"
  _dlc1_run uv run task analysis:rescore-predictions-meta-deploy -- \
    --input "${meta_pred}" \
    --output "${deploy_out}" \
    --failures-path "${failures_json}" \
    "${resume_flag[@]}" \
    "${max_races_flag[@]}"

  echo "[dlc1_p0] Step: 乖離監査 OOF 基準"
  _dlc1_run uv run task analysis:audit-prediction-source-divergence -- \
    --predictions-meta-path "${meta_pred}" \
    --max-races "${DLC1_AUDIT_MAX_RACES:-100}" \
    --output-path "${diverge_oof_out}" \
    --stage1-source oof || echo "[dlc1_p0] WARN: OOF 乖離監査失敗"

  echo "[dlc1_p0] Step: 乖離監査 deploy 基準 (Phase 4 閾値)"
  _dlc1_run uv run task analysis:audit-prediction-source-divergence -- \
    --predictions-meta-path "${deploy_out}" \
    --max-races "${DLC1_AUDIT_MAX_RACES:-100}" \
    --output-path "${diverge_deploy_out}" \
    --stage1-source deploy \
    --warn-l1 0.05 \
    --warn-top-match-rate 0.90 || echo "[dlc1_p0] WARN: deploy 乖離監査失敗"

  echo "[dlc1_p0] Done deploy_out=${deploy_out}"
  echo "[dlc1_p0]   divergence_oof=${diverge_oof_out}"
  echo "[dlc1_p0]   divergence_deploy=${diverge_deploy_out}"
}

# deploy 再スコア済み Run に対し乖離監査のみ実行する (バックフィル後用)。
dlc1_run_divergence_audit_only() {
  local meta_pred="$1"
  local week_label="$2"
  local date_label="${3:-$(date +%Y%m%d)}"

  if [[ "${SKIP_DLC1:-0}" == "1" ]]; then
    echo "[dlc1_p0] SKIP_DLC1=1 — 乖離監査をスキップ"
    return 0
  fi

  if [[ ! -f "${meta_pred}" ]]; then
    echo "[dlc1_p0] WARN: predictions_meta.csv がありません: ${meta_pred}" >&2
    return 0
  fi

  local deploy_out
  deploy_out="$(dirname "${meta_pred}")/predictions_meta_deploy.csv"
  local diverge_oof_out="artifacts/monitoring/prediction_source_divergence_${week_label}_${date_label}_oof.json"
  local diverge_deploy_out="artifacts/monitoring/prediction_source_divergence_${week_label}_${date_label}_deploy.json"

  echo "[dlc1_p0] Step: 乖離監査 OOF 基準"
  _dlc1_run uv run task analysis:audit-prediction-source-divergence -- \
    --predictions-meta-path "${meta_pred}" \
    --max-races "${DLC1_AUDIT_MAX_RACES:-100}" \
    --output-path "${diverge_oof_out}" \
    --stage1-source oof || echo "[dlc1_p0] WARN: OOF 乖離監査失敗"

  if [[ ! -f "${deploy_out}" ]]; then
    echo "[dlc1_p0] WARN: deploy CSV が無い — deploy 乖離監査をスキップ: ${deploy_out}" >&2
    return 0
  fi

  echo "[dlc1_p0] Step: 乖離監査 deploy 基準 (Phase 4 閾値)"
  _dlc1_run uv run task analysis:audit-prediction-source-divergence -- \
    --predictions-meta-path "${deploy_out}" \
    --max-races "${DLC1_AUDIT_MAX_RACES:-100}" \
    --output-path "${diverge_deploy_out}" \
    --stage1-source deploy \
    --warn-l1 0.05 \
    --warn-top-match-rate 0.90 || echo "[dlc1_p0] WARN: deploy 乖離監査失敗"

  echo "[dlc1_p0] Done divergence_deploy=${diverge_deploy_out}"
}
