#!/usr/bin/env bash
# 戦術プリセット v3 — Operator 本番試用の pre/post smoke。
# 正本: docs/analysis/evidence/tactic_preset_v3_operator_prod_activation_20260608.md
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

API_BASE="${VANGUARD_API_BASE:-}"
SKIP_SMOKE="${SKIP_SMOKE:-0}"

log() { echo "[tactic-v3-prod] $(date -Iseconds) $*"; }

log "Step 1/3: 機械 smoke (tactic_profile v3 · 4 戦術 Delta)"
if [ "${SKIP_SMOKE}" != "1" ]; then
  uv run task app:smoke-tactic-preset-v3-staging
else
  log "SKIP_SMOKE=1 — smoke 省略"
fi

log "Step 2/3: AUD-12 確認 (VANGUARD_TACTIC_PROFILE_V2 不在)"
if rg -q "VANGUARD_TACTIC_PROFILE_V2" src/vanguard/config.py 2>/dev/null; then
  log "FAIL: config に VANGUARD_TACTIC_PROFILE_V2 が残存"
  exit 1
fi
log "OK: v2 env フラグ削除済"

if [ -n "${API_BASE}" ]; then
  log "Step 3/3: API health (${API_BASE})"
  curl --fail --silent --show-error --connect-timeout 10 "${API_BASE%/}/health" > /dev/null
  log "OK: /health"
else
  log "Step 3/3: VANGUARD_API_BASE 未設定 — NAS デプロイ後に以下を実行:"
  echo "  docker compose exec api uv run python scripts/smoke_tactic_preset_v3_staging.py"
  echo "  VANGUARD_API_BASE=https://keiba-lab.com bash scripts/ops/tactic_v3_operator_prod_activation.sh"
fi

log "完了 — 目視: / → /race/[id] で U4 本線 3 択（標準/利益最大/別券種）各で予測 · snapshot tactic_profile_version=v3"
