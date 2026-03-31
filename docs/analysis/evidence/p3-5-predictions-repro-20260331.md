# P3-5 再設計 v4 再現性確認（2026-03-31）

> 証跡区分: 研究トラック（P3-5 再現性）  
> 参照: `docs/analysis/evidence/p3-5-predictions-redesign-20260331.md`

## 1. 目的

`predictions.csv` 起点の再設計 v4 が単発改善でないことを、複数 seed run で確認すること。

## 2. 実行

対象:

- `artifacts/backtest/unified_opt_best_t67_fsd21_seed0/.../predictions.csv`
- `artifacts/backtest/unified_opt_best_t67_fsd21_seed7/.../predictions.csv`
- `artifacts/backtest/unified_opt_best_t67_fsd21_seed42/.../predictions.csv`
- `artifacts/backtest/unified_opt_best_t67_fsd21_seed123/.../predictions.csv`
- `artifacts/backtest/unified_opt_best_t67_fsd21_seed456/.../predictions.csv`

実行スクリプト:

- `scripts/run_p3_5_predictions_redesign.py`

集約成果物:

- `artifacts/backtest/p3_5_predictions_redesign_repro_20260331.json`

## 3. 集約結果

1. `n_runs=5`
2. `n_pass=5`（`pass_rate=1.0`）
3. `mean_roi_delta=+0.1493`
4. `min_roi_delta=+0.0530` / `max_roi_delta=+0.2215`
5. `mean_n_bets_ratio=1.3684`

## 4. 解釈

1. 5 seed 全てで `roi_delta >= -0.02` を満たし、件数比も基準以上である。
2. 改善幅は seed ごとにばらつくが、劣化 run は観測されなかった。
3. 一方、最適 `blend_weight_teacher` は `0.0`〜`0.9` で分散しており、固定重み運用には追加の頑健化設計が必要である。

## 5. 結論

1. 再現性確認の観点では、再設計 v4 は `P3-5` の次段へ進める根拠を満たす。
2. 次タスクは、固定重みの安全側設定（例: `0.3`）での運用評価と `P3-6` 接続設計である。
