#!/usr/bin/env bash
# P4-5: feature-selection-protocol §5〜6 に沿い Stage1 を順に実行する。
# 1) オッズ×expanded 4 セル  2) 各セルの前走順位パイロット対照 8 本
#
# 使用例:
#   ./scripts/run_p45_steps_1_and_2.sh
#   OUTPUT_ROOT=/data/backtest ./scripts/run_p45_steps_1_and_2.sh
#
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
OUT="${OUTPUT_ROOT:-artifacts/backtest}"

run_pf() {
  local cfg="$1"
  echo ""
  echo "========================================"
  echo "profitability_runner: ${cfg}"
  echo "========================================"
  uv run python -m vanguard.analysis.profitability_runner --config "${cfg}" --output-root "${OUT}"
}

echo "OUTPUT_ROOT=${OUT}"

echo ""
echo "---- Step 1: 格子 A〜D (4 セル) ----"
run_pf configs/backtest/unified_opt_best_t67_fsd21.toml
run_pf configs/backtest/unified_opt_best_t67_fsd21_p45_cell_b_expanded_off.toml
run_pf configs/backtest/unified_opt_best_t67_fsd21_p45_cell_c_odds_off.toml
run_pf configs/backtest/unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off.toml

echo ""
echo "---- Step 2: 前走順位パイロット ON（4 TOML・セル A〜D） ----"
run_pf configs/backtest/unified_opt_best_t67_fsd21_p45_cell_a_prev_k_pilot.toml
run_pf configs/backtest/unified_opt_best_t67_fsd21_p45_cell_b_expanded_off_prev_k_pilot.toml
run_pf configs/backtest/unified_opt_best_t67_fsd21_p45_cell_c_odds_off_prev_k_pilot.toml
run_pf configs/backtest/unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off_prev_k_pilot.toml

echo ""
echo "完了。最新 predictions の一覧: uv run python scripts/p45_find_latest_predictions.py"
echo "Step 3 (メタ): uv run task analysis:p45-meta-from-latest-grid"
