#!/usr/bin/env bash
# P17 Stage 3 ローカル試用スタック（Docker 不可時の代替）
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

API_PORT="${VANGUARD_UI_PORT:-8000}"
FE_PORT="${VANGUARD_FE_PORT:-3001}"

echo "=== Stage 3 local trial ==="
echo "API: http://127.0.0.1:${API_PORT}"
echo "Frontend: http://127.0.0.1:${FE_PORT}/v2/pro"
echo ""

if ! curl -sf "http://127.0.0.1:${API_PORT}/openapi.json" >/dev/null 2>&1; then
  echo "Starting API (uv run task dev)..."
  uv run task dev &
  API_PID=$!
  trap 'kill "$API_PID" 2>/dev/null || true' EXIT
  for _ in $(seq 1 30); do
    curl -sf "http://127.0.0.1:${API_PORT}/openapi.json" >/dev/null 2>&1 && break
    sleep 1
  done
fi

if ! curl -sf "http://127.0.0.1:${FE_PORT}/v2/pro" >/dev/null 2>&1; then
  echo "Starting frontend on port ${FE_PORT}..."
  npm --prefix frontend run dev -- --port "${FE_PORT}"
else
  echo "Frontend already listening on ${FE_PORT}."
  wait
