#!/usr/bin/env bash
# P17 Stage 5 観察 — legacy API / forward 週の手動監視手順 (runbook §17.4 補助).
set -euo pipefail

API_BASE="${API_BASE:-http://127.0.0.1:8000}"
FRONTEND_BASE="${FRONTEND_BASE:-http://127.0.0.1:3000}"

echo "=== P17 Stage 5 monitoring ($(date -Iseconds)) ==="
echo "API_BASE=${API_BASE} FRONTEND_BASE=${FRONTEND_BASE}"
echo

echo "--- Legacy single-race API (expect 410) ---"
for path in \
  "/api/predictions/single-race-options" \
  "/api/predictions/single-race-predict"; do
  code=$(curl -s -o /dev/null -w "%{http_code}" "${API_BASE}${path}" || echo "000")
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
for w in d.get('weeks', []):
    print(w['week_label'], 'rows=', w.get('db_entry_rows'), 'ready=', w.get('db_ready'))
"
fi

echo
echo "=== Done ==="
