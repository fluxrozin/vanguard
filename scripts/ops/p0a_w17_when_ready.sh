#!/usr/bin/env bash
# P0-A 用: 新週データ到達・`[period].test_end` 延長・strict 確定オッズ export 完了後に実行する。
# 次週実行時: ISO 週と `[period].test_end` を一致させること（例: **2026w21** = 2026-05-18〜05-24）。
# 正本: docs/guide/execution-backlog.md の P0-B.1。
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
# shellcheck disable=SC1091
source "${ROOT}/scripts/ops/lib/dlc1_p0_steps.sh"

WEEK_LABEL="${WEEK_LABEL:-2026w22}"
PRIMARY_CONFIG="${PRIMARY_CONFIG:-configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml}"
PRIMARY_META_RUN_NAME="meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13"
SHADOW_CONFIG="${SHADOW_CONFIG:-configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml}"
# データ到達後: c02 predictions に対して strict export した CSV パスに差し替える（プレースホルダは w16 正本のままでは不可）
CONFIRMED_ODDS="${CONFIRMED_ODDS:?Set CONFIRMED_ODDS to the strict-export CSV path}"

uv run task analysis:run-weekly-pipeline -- \
  --week-label "$WEEK_LABEL" \
  --run-config-path "$PRIMARY_CONFIG" \
  --shadow-config-path "$SHADOW_CONFIG" \
  --confirmed-odds-source "$CONFIRMED_ODDS" \
  --count-for-cg1

if [[ "${SKIP_DLC1:-0}" != "1" ]]; then
  META_RUN_DIR="$(dlc1_latest_meta_run_dir "${PRIMARY_META_RUN_NAME}")"
  if [[ -n "${META_RUN_DIR}" && -f "${META_RUN_DIR}/predictions_meta.csv" ]]; then
    echo "[p0a_w17] DL-C1 deploy 再スコア + 乖離監査"
    dlc1_run_post_meta_steps "${META_RUN_DIR}/predictions_meta.csv" "${WEEK_LABEL}"
  fi
fi

SNAP="artifacts/monitoring/mvp_weekly/status_snapshots/$(date +%Y%m%d)_p0b_${WEEK_LABEL}_check_weekly_operation_status.json"
mkdir -p "$(dirname "$SNAP")"
uv run task analysis:check-weekly-operation-status -- \
  --week-label "$WEEK_LABEL" \
  --output-json "$SNAP" \
  --no-fail-on-check

echo "Done. Review mvp_weekly/${WEEK_LABEL}.json and $SNAP"
