#!/usr/bin/env bash
# P17 Stage 5 観察 — legacy API / forward 週の手動監視手順 (runbook §17.4 補助).
set -euo pipefail

API_BASE="${API_BASE:-http://127.0.0.1:8000}"
FRONTEND_BASE="${FRONTEND_BASE:-http://127.0.0.1:3000}"

echo "=== P17 Stage 5 monitoring ($(date -Iseconds)) ==="
echo "API_BASE=${API_BASE} FRONTEND_BASE=${FRONTEND_BASE}"
echo

echo "--- Legacy single-race API (expect 410) ---"
# Stage 4 以降は GET single-race-options / single-race-ui-overrides のみ 410。
# /single-race-predict はルート未登録のため監視対象外（404 になりうる）。
for path in \
  "/api/predictions/single-race-options" \
  "/api/predictions/single-race-ui-overrides"; do
  code="000"
  for _ in 1 2 3 4 5; do
    code=$(curl -s -o /dev/null -w "%{http_code}" --connect-timeout 2 "${API_BASE}${path}" 2>/dev/null || true)
    if [[ "${code}" != "000" ]]; then
      break
    fi
    sleep 1
  done
  echo "${path}: HTTP ${code}"
done
echo

echo "--- PRO / PLAY routes (expect 200 or 307) ---"
for path in "/pro" "/play" "/legacy"; do
  code=$(curl -s -o /dev/null -w "%{http_code}" "${FRONTEND_BASE}${path}" || echo "000")
  echo "${path}: HTTP ${code}"
done
echo

echo "--- PLAY session isolation unit test ---"
uv run pytest tests/unit/services/test_play_session_isolation.py -v --tb=short
echo

echo "--- Doctrine forward week probe ---"
uv run task analysis:probe-doctrine-forward-weeks
echo

PROBE_JSON="artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json"
if [[ -f "${PROBE_JSON}" ]]; then
  echo "--- Forward probe summary ---"
  python3 -c "
import json
from pathlib import Path
p = Path('${PROBE_JSON}')
d = json.loads(p.read_text())
s = d.get('summary', {})
print('db_ready_count:', s.get('db_ready_count'))
print('first_db_ready_week:', s.get('first_db_ready_week'))
print('p0_ready:', s.get('p0_ready'))
for w in d.get('weeks', []):
    print(w['week_label'], 'rows=', w.get('db_entry_rows'), 'ready=', w.get('db_ready'))
"
fi

echo
echo "=== Done ==="
