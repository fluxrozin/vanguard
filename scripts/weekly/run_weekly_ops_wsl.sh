#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"

cd "${REPO_ROOT}"

if [[ -f "${REPO_ROOT}/.env.weekly" ]]; then
  # shellcheck disable=SC1091
  source "${REPO_ROOT}/.env.weekly"
fi

WEEK_LABEL="${VANGUARD_WEEKLY_WEEK_LABEL:-}"
if [[ -z "${WEEK_LABEL}" ]]; then
  WEEK_LABEL="$(date -d "last week" +%G)w$(date -d "last week" +%V)"
fi

RUN_CONFIG_PATH="${VANGUARD_WEEKLY_RUN_CONFIG_PATH:-configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml}"
SHADOW_CONFIG_PATHS="${VANGUARD_WEEKLY_SHADOW_CONFIG_PATHS:-configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml}"
RUNTIME_PROFILE_PATH="${VANGUARD_WEEKLY_RUNTIME_PROFILE_PATH:-configs/runtime_correction/balanced.toml}"
APPROVAL_ACTIONS="${VANGUARD_WEEKLY_APPROVAL_ACTIONS:-shrink,stop}"
REQUIRE_APPROVAL="${VANGUARD_WEEKLY_REQUIRE_APPROVAL:-true}"
COUNT_FOR_CG1="${VANGUARD_WEEKLY_COUNT_FOR_CG1:-true}"
CONTINUE_ON_PRIMARY_STOP="${VANGUARD_WEEKLY_CONTINUE_ON_PRIMARY_STOP:-false}"

APPROVAL_TOKEN="${VANGUARD_WEEKLY_APPROVAL_TOKEN:-}"
if [[ "${REQUIRE_APPROVAL}" == "true" && -z "${APPROVAL_TOKEN}" ]]; then
  echo "VANGUARD_WEEKLY_APPROVAL_TOKEN is required when VANGUARD_WEEKLY_REQUIRE_APPROVAL=true" >&2
  exit 2
fi

cmd=(
  uv run task analysis:run-weekly-pipeline --
  --week-label "${WEEK_LABEL}"
  --run-config-path "${RUN_CONFIG_PATH}"
  --approval-actions "${APPROVAL_ACTIONS}"
  --approval-token "${APPROVAL_TOKEN}"
)

IFS=',' read -ra shadow_cfgs <<< "${SHADOW_CONFIG_PATHS}"
for shadow_cfg in "${shadow_cfgs[@]}"; do
  shadow_cfg_trimmed="$(echo "${shadow_cfg}" | xargs)"
  if [[ -n "${shadow_cfg_trimmed}" ]]; then
    cmd+=(--shadow-config-path "${shadow_cfg_trimmed}")
  fi
done

if [[ -n "${RUNTIME_PROFILE_PATH}" ]]; then
  cmd+=(--runtime-correction-profile-path "${RUNTIME_PROFILE_PATH}")
fi
if [[ "${COUNT_FOR_CG1}" == "true" ]]; then
  cmd+=(--count-for-cg1)
fi
if [[ "${CONTINUE_ON_PRIMARY_STOP}" == "true" ]]; then
  cmd+=(--continue-on-primary-stop)
fi
if [[ "${REQUIRE_APPROVAL}" == "true" ]]; then
  cmd+=(--require-operation-approval)
fi

echo "[weekly] week_label=${WEEK_LABEL}"
echo "[weekly] running pipeline..."
"${cmd[@]}"

echo "[weekly] running operation healthcheck..."
uv run task analysis:check-weekly-operation-status -- \
  --progress-path "artifacts/monitoring/mvp_weekly/progress.json" \
  --week-label "${WEEK_LABEL}" \
  --output-json "artifacts/monitoring/mvp_weekly/${WEEK_LABEL}_operation_healthcheck.json"

echo "[weekly] done"
