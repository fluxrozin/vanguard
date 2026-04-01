# フェーズ0基準線固定レポート(2026-03-07)

> archive注記: 旧 `docs/analysis/edge-baseline-20260307.md` を履歴保全のために移設した。現行判断の正本は `docs/history/results-history.md` を参照すること。

## 固定した基準線

| window    | best_roi | roi_slippage_3pct | best_max_drawdown | best_sharpe_ratio | best_n_bets | run_dir                                                                                                      |
| --------- | -------: | ----------------: | ----------------: | ----------------: | ----------: | ------------------------------------------------------------------------------------------------------------ |
| 2024_2025 |    0.907 |             0.930 |            -0.003 |            -1.205 |         285 | `artifacts/backtest/profitability_estimation_stage2_operation_neutral_hold_v52_2024_2025_v1/20260307-035723` |
| 2023_2024 |    0.855 |             0.852 |            -0.004 |            -2.516 |         350 | `artifacts/backtest/profitability_estimation_stage2_operation_neutral_hold_v55_2023_2024_v1/20260307-042118` |

## 再現確認

- 許容差分: `1.0e-06`
- 2024_2025: `pass=True` / checked_runs=0 / artifact_consistency_pass=True
- 2023_2024: `pass=True` / checked_runs=0 / artifact_consistency_pass=True
