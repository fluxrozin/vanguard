#!/usr/bin/env bash
# Gate 1 前 Doctrine 層 B リハーサル (Plan §4.7 / runbook §0.8.2)
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

REHEARSAL_ID="${1:-$(date +%Y%m%d)}"
STRATA="${2:-early,mid,late}"
OUT_DIR="artifacts/portfolio_sim_shadow/gate1_rehearsal_${REHEARSAL_ID}"
mkdir -p "${OUT_DIR}"

uv run python scripts/run_doctrine_gate1_rehearsal.py \
  --rehearsal-id "${REHEARSAL_ID}" \
  --strata "${STRATA}"

echo "Gate 1 rehearsal complete: artifacts/portfolio_sim_shadow/gate1_rehearsal_${REHEARSAL_ID}/"
