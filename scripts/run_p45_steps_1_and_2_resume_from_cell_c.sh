#!/usr/bin/env bash
# P4-5: 格子セル C 以降を再実行する（手順 1 の途中から、または Step 2 全体）。
# 前提: `run_p45_steps_1_and_2.sh` がセル A・B まで完了済みで、C で中断した場合。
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
echo "---- Step 1 続き: セル C, D ----"
run_pf configs/backtest/unified_opt_best_t67_fsd21_p45_cell_c_odds_off.toml
run_pf configs/backtest/unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off.toml

echo ""
echo "---- Step 2: 前走順位パイロット ON（4 TOML） ----"
run_pf configs/backtest/unified_opt_best_t67_fsd21_p45_cell_a_prev_k_pilot.toml
run_pf configs/backtest/unified_opt_best_t67_fsd21_p45_cell_b_expanded_off_prev_k_pilot.toml
run_pf configs/backtest/unified_opt_best_t67_fsd21_p45_cell_c_odds_off_prev_k_pilot.toml
run_pf configs/backtest/unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off_prev_k_pilot.toml

echo "再開バッチ完了。"
