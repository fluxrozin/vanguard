# Doctrine Integration P1 — 中期4週 Shadow Merge GO — 2026-05-25

## 概要

加速トラック Gate 1 前提の **層 B 中期 w10–w13 連続4週** Shadow 判定証跡。

## 根拠

- 集計: `artifacts/monitoring/doctrine_layer_a/merge_go_batch_20260525.json`
- リハーサル: `artifacts/portfolio_sim_shadow/gate1_rehearsal_20260525/gate1_rehearsal_20260525.json`
- 実行: `uv run task analysis:run-doctrine-merge-go-batch`

## 結果

| 週      | status | n_bets_diff_pct |
| ------- | ------ | --------------- |
| 2026w10 | PASS   | 0.0             |
| 2026w11 | PASS   | 0.0             |
| 2026w12 | PASS   | 0.0             |
| 2026w13 | PASS   | 0.0             |

- `pass_weeks`: 4 / `required_weeks`: 4
- `merge_go_ready`: true

## 未着手（層 A）

- ⅛ Kelly 本番反映（A2 Prod GO・合議後）
- forward **2026w23–w24** 連続2週（`run_doctrine_layer_a_weekly.sh`、予測 CSV 到達後）
