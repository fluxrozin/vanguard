# A2 仮説 3: フィールド強度・相対能力・間隔の明示相互作用（2026-04-24）

## 1. 仮説（1 行）

`field_strength` / `relative_ability` / `interval_days` は既に主効果として効くため、**正規化比と log 間隔との積**を明示列にすると浅い木でも分割しやすくなり、logloss がわずかに改善しうる。

## 2. 追加列

| 列名                          | 定義                                                                                                                |
| ----------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| `relative_ability_norm_field` | `relative_ability / (1 + max(field_strength, 0))`（`field_strength`・`relative_ability` は数値化）。                |
| `interval_x_relative_ability` | `log1p(max(interval_days, 0)) * relative_ability`（`interval_days` 欠損時は `_numeric_series_or_nan` 経由で NaN）。 |

`get_feature_columns(tier2=True)` の `_FIELD_COLS` に含める。市場代理列は使用しない。

## 3. 実装

`src/vanguard/analysis/features.py`（`field_strength` ブロック直後）。

## 4. 単体テスト

`tests/unit/test_synthetic_features.py` の `TestBuildFeaturesExplicitInteractions`。

## 5. オフライン R1（本番近似 DataFrame）

`layer1_pure_lane_reference_prefer_full_dataset.toml`・`--run-name-suffix _r1_fullperiod_hyp3_full_ds_20260424`。

- **Run**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_r1_fullperiod_hyp3_full_ds_20260424/20260423-195933/`
- **集約**: `mean_logloss_calibrated≈0.2370`（直前の full-dataset Run **≈0.2369** と実質同水準）。`n_folds=9`・`total_predictions=80517`。fold 内 `n_features=53`。
- **受入**: `decision=FAIL`。`reasons` の ROI プロキシは **約 0.745**（同一 TOML・前回記録の約 **0.736** よりやや改善、いずれも閾値未達）。

## 6. 改訂履歴

| 日付       | 内容 |
| ---------- | ---- |
| 2026-04-24 | 初版 |
