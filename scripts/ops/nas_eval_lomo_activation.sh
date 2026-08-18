#!/usr/bin/env bash
# NAS 上（/volume1/docker/vanguard）で実行する eval_lomo 本番切替。
# 正本: docs/analysis/evidence/nas_eval_lomo_activation_runbook_20260812.md
# 開発ホストからのリモート実行は想定しない（SSH が閉じている場合がある）。
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

JOBLIB="artifacts/models/stage1_calibrator_eval_lomo_platt.joblib"
ENV_FILE=".env"
KEY="VANGUARD_STAGE1_CALIBRATION_LAYER"
TARGET="eval_lomo_platt"

if [[ ! -f "${JOBLIB}" ]]; then
  echo "ERROR: missing ${JOBLIB}" >&2
  exit 1
fi
echo "HAS_JOBLIB=yes"

if [[ ! -f "${ENV_FILE}" ]]; then
  echo "ERROR: missing ${ENV_FILE}" >&2
  exit 1
fi

if grep -q "^${KEY}=" "${ENV_FILE}"; then
  sed -i "s/^${KEY}=.*/${KEY}=${TARGET}/" "${ENV_FILE}"
else
  printf '\n%s=%s\n' "${KEY}" "${TARGET}" >> "${ENV_FILE}"
fi
grep -E "^${KEY}=" "${ENV_FILE}"

docker compose restart api
docker compose ps api
docker compose exec -T api uv run python scripts/verify_cal_live_1_shadow_dual.py

echo "NAS eval_lomo activation finished."
