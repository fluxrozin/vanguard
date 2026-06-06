#!/usr/bin/env bash
# w23 DB 到達後キュー一括実行（AUD-1〜AUD-4 · P0-B.1 正本）
# 正本: docs/guide/execution-backlog.md §未完了キュー · p0a_w23_prep_20260602.md
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

WEEK_LABEL="${WEEK_LABEL:-2026w23}"
TEST_END="${TEST_END:-2026-06-07}"
WEEK_PROBE_START="${WEEK_PROBE_START:-2026-06-01}"
WEEK_PROBE_END="${WEEK_PROBE_END:-2026-06-07}"
POLL_INTERVAL_SEC="${POLL_INTERVAL_SEC:-300}"
MAX_POLLS="${MAX_POLLS:-0}"

LOG_DIR="${LOG_DIR:-artifacts/monitoring/w23_db_queue}"
mkdir -p "${LOG_DIR}"
LOG_FILE="${LOG_DIR}/w23_db_queue_$(date +%Y%m%d_%H%M%S).log"

log() { echo "[w23_queue] $(date -Iseconds) $*" | tee -a "${LOG_FILE}"; }

run_with_lan_db() {
  env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD "$@"
}

db_row_count() {
  run_with_lan_db uv run python -c "
from vanguard.analysis.data_loader import load_race_entries
df = load_race_entries(start_date='${WEEK_PROBE_START}', end_date='${WEEK_PROBE_END}', statement_timeout_ms=120000)
print(len(df))
" 2>/dev/null | tail -1
}

wait_for_db() {
  local poll=0
  while true; do
    poll=$((poll + 1))
    local rows
    rows="$(db_row_count)"
    log "DB poll #${poll}: rows=${rows} (${WEEK_PROBE_START}..${WEEK_PROBE_END})"
    if [[ "${rows}" != "0" ]]; then
      log "DB ready (${rows} rows)"
      return 0
    fi
    if [[ "${MAX_POLLS}" != "0" && "${poll}" -ge "${MAX_POLLS}" ]]; then
      log "ERROR: MAX_POLLS=${MAX_POLLS} reached; DB still empty"
      return 1
    fi
    log "sleep ${POLL_INTERVAL_SEC}s"
    sleep "${POLL_INTERVAL_SEC}"
  done
}

run_c25_go2_smoke() {
  local weekly="artifacts/monitoring/mvp_weekly/${WEEK_LABEL}.json"
  if [[ ! -f "${weekly}" ]]; then
    log "WARN: C25-GO-2 skip — missing ${weekly}"
    return 0
  fi
  log "C25-GO-2: forward smoke (${weekly})"
  uv run python -c "
import json
from pathlib import Path
p = Path('${weekly}')
d = json.loads(p.read_text(encoding='utf-8'))
print('recommended_action:', d.get('recommended_action'))
print('rollback_reason:', d.get('rollback_reason'))
bets = d.get('portfolio_bets_path') or d.get('bets_csv_path')
print('bets_path:', bets)
if bets and Path(bets).is_file():
    import pandas as pd
    df = pd.read_csv(bets)
    cols = [c for c in df.columns if 'bet_type' in c.lower() or 'bet_amount' in c.lower()]
    print('bets_rows:', len(df), 'audit_cols:', cols[:5])
" | tee -a "${LOG_FILE}"
}

main() {
  log "start week=${WEEK_LABEL} test_end=${TEST_END} log=${LOG_FILE}"
  wait_for_db

  log "=== AUD-2: L1 P0-A 全鎖 ==="
  WEEK_LABEL="${WEEK_LABEL}" TEST_END="${TEST_END}" \
    WEEK_PROBE_START="${WEEK_PROBE_START}" WEEK_PROBE_END="${WEEK_PROBE_END}" \
    bash scripts/ops/p0a_l1_w23_when_ready.sh 2>&1 | tee -a "${LOG_FILE}"

  log "=== probe after P0-A ==="
  run_with_lan_db uv run task analysis:probe-doctrine-forward-weeks 2>&1 | tee -a "${LOG_FILE}"

  if ! run_with_lan_db uv run python -c "
import json
from pathlib import Path
p = Path('artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json')
s = json.loads(p.read_text()).get('summary', {})
raise SystemExit(0 if s.get('w1_ready') else 1)
"; then
    log "ERROR: w1_ready still false after P0-A; aborting Doctrine layer A"
    exit 1
  fi

  log "=== AUD-1: Doctrine W1 層 A ==="
  bash scripts/run_doctrine_layer_a_weekly.sh "${WEEK_LABEL}" 2>&1 | tee -a "${LOG_FILE}"

  log "=== AUD-4: C25-GO-2 forward 目視 smoke ==="
  run_c25_go2_smoke

  log "=== AUD-3: P17 Stage 5 monitor (local) ==="
  bash scripts/monitor_p17_stage5.sh 2>&1 | tee -a "${LOG_FILE}" || log "WARN: P17 monitor non-zero (本番 410 ログは NAS 要確認)"

  log "=== done ==="
  log "  mvp_weekly/${WEEK_LABEL}.json"
  log "  gate1: artifacts/monitoring/doctrine_layer_a/gate1_forward_status.json"
  log "  AUD-5 自動予測: 開催日に docker compose logs api | grep 自動予測 を確認"
}

main "$@"
