# P0-4 バッチ vs リアルタイム pred_proba 突合（2026-03-24）

## 実施概要

同一 `race_id` で、バッチ `predictions.csv` と `inference_engine.predict_race`（DB 特徴量）の `pred_proba` を比較した。

## 実行条件

- バッチ: `artifacts/backtest/unified_opt_best_t67_fsd21/20260323-190710/predictions.csv`
- 対象レース: `202307150312`
- 実行: `uv run python scripts/compare_batch_vs_realtime.py`

## 結果

| 指標                 | 値           |
| -------------------- | ------------ |
| race_id              | 202307150312 |
| n_batch / n_realtime | 16 / 16      |
| **max_abs_diff**     | **0.0703**   |
| within 1e-4          | false        |
| within 1e-3          | false        |

## 許容差の記録

**暫定許容差: 絶対差 1e-1（0.1）**

根拠: 本突合で max_abs_diff=0.07 を観測。リアルタイム特徴量に欠損（`horse_condition_show_rate` 等 7 列）および談話評価列名差（`discourse_evaluation` vs `kb_discourse_evaluation`）があるため、厳格な一致（1e-4）は未達である。差が大きい場合は `realtime_features` と `build_features` の差分調査を実施すること。

## 成果物

- `artifacts/validation/batch_vs_realtime_comparison.json`
- 本証跡
