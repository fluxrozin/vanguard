# Doctrine Integration P10 — 残 5 列 ablation 完了確認 — 2026-05-27

## 概要

タスク 3 は **2026-05-27 既存バッチの完了確認と evidence 集約**である。再実行は不要。

## 正本

| 項目            | パス                                                                                        |
| --------------- | ------------------------------------------------------------------------------------------- |
| 一括 evidence   | [prev_loss ablation batch](./doctrine_integration_P10_prev_loss_ablation_batch_20260527.md) |
| 実行ログ        | `artifacts/backtest/p10_prev_loss_smoke_batch_20260527.log`                                 |
| Gate2 合議 pack | [council pack](./doctrine_integration_gate2_p10_council_pack_20260527.md)                   |

## 完了列（6+1 run）

- one-hot: `trouble` / `normal` / `position` / `track_bias` / `condition`（+ 先行 `pace`）
- counts 3 列: `loss_*_count_3runs`

## Gate 2 判定メモ

- one-hot 6 値: 符号付き SHAP はすべてプラス（doctrine 期待と不一致）
- counts: `loss_pace_count_3runs` / `loss_position_count_3runs` はマイナス SHAP
- **推奨案 B**: counts のみ Layer1、one-hot は Decision 用に温存

## 次手

- Gate 2 #8 部分合議で案 B 確定後、Layer1 counts 3 列の Merge GO 判定
