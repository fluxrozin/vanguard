#!/usr/bin/env bash
# NAS 定例品質ゲート (PR-P2-5 実装 / M-22 · M-9 定例監査).
# 実行環境: NAS 上のプロジェクトルート、または docker compose api コンテナ経由。
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
cd "${PROJECT_ROOT}"
export PATH="/usr/local/bin:/usr/bin:/bin:${PATH}"

log() {
  printf '[nas-scheduled] %s\n' "$*"
}

resolve_compose_cmd() {
  if command -v docker >/dev/null 2>&1 && docker compose version >/dev/null 2>&1; then
    printf '%s\n' 'docker compose'
  elif command -v docker-compose >/dev/null 2>&1; then
    printf '%s\n' 'docker-compose'
  else
    return 1
  fi
}

run_uv() {
  local compose_cmd
  if compose_cmd="$(resolve_compose_cmd)"; then
    if ${compose_cmd} ps api --status running -q 2>/dev/null | grep -q .; then
      ${compose_cmd} exec -T api uv run "$@"
      return
    fi
    log "ERROR: api container is not running — NAS では docker 経由のみ実行可能"
    log "Hint: cd '${PROJECT_ROOT}' && ${compose_cmd} up -d && ${compose_cmd} ps api"
    exit 127
  fi
  if command -v uv >/dev/null 2>&1; then
    uv run "$@"
    return
  fi
  log "ERROR: docker compose もホスト uv も利用できない"
  exit 127
}

should_run_pit_audit() {
  case "${RUN_PIT_AUDIT:-auto}" in
    1 | true | yes) return 0 ;;
    0 | false | no) return 1 ;;
    auto)
      # 月次: 毎月第 1 週（日付 1〜7 日）に PiT 監査を実行
      [ "$(date +%d)" -le 7 ]
      ;;
    *)
      log "WARN: unknown RUN_PIT_AUDIT=${RUN_PIT_AUDIT} — skip PiT"
      return 1
      ;;
  esac
}

log "start project_root=${PROJECT_ROOT}"

# --- M-22 / TC-M3: artifacts · DB 前提テスト（Linux CI では skip されやすい）---
ARTIFACTS_PYTEST=(
  tests/integration/test_batch_vs_realtime_regression.py
  tests/unit/test_best_portfolio_config_v21_layer.py
  tests/unit/test_show_odds_floored_blend.py
  tests/unit/analysis/test_phase_t_u_production_promotion.py
)

log "pytest artifacts/integration suite"
# api イメージは --no-dev ビルドのため dev グループを明示。tests/scripts は compose bind mount 前提。
run_uv --group dev pytest -n 0 -q "${ARTIFACTS_PYTEST[@]}"

# --- M-9: PiT 定例監査（月次 · LAN DB 要）---
if should_run_pit_audit; then
  log "PiT audit (analysis:audit-pit-race-entry-stats)"
  mkdir -p var/audit
  set +e
  run_uv python scripts/audit_pit_race_entry_stats.py \
    --finish-scope jra \
    --sample-limit 1000 \
    --include-reference-total \
    --output var/audit/pit_race_entry_stats_latest.json
  pit_exit=$?
  set -e
  case "${pit_exit}" in
    0) log "PiT audit PASS (violation_count=0)" ;;
    2) log "PiT audit WARN (violations detected — evidence 起票要)" ;;
    *) log "ERROR: PiT audit failed exit=${pit_exit}" && exit "${pit_exit}" ;;
  esac
else
  log "PiT audit skipped (RUN_PIT_AUDIT=${RUN_PIT_AUDIT:-auto})"
fi

log "complete OK"
