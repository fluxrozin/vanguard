# A2 仮説 1: 前走スカラー・拡張条件統計の観測フラグ（2026-04-24）

## 1. 仮説（1 行）

**未結合・全欠損**と**値 0**を区別するため、`prev_position` の有無と `horse_condition_show_rate` の有無を **0/1 の弱い主効果列**として明示する。

## 2. 変更箇所

| ファイル                            | 内容                                                                                                                                                             |
| ----------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `src/vanguard/analysis/features.py` | `_DATA_AVAILABILITY_FLAG_COLS` を `get_feature_columns` に追加。`build_features` 末尾付近で `has_prev_scalar_features` / `has_expanded_condition_stats` を生成。 |

## 3. 列定義

| 列名                           | 定義                                                                                  |
| ------------------------------ | ------------------------------------------------------------------------------------- |
| `has_prev_scalar_features`     | `prev_position` が列として存在し、かつ当行が非 NaN なら 1、それ以外は 0。             |
| `has_expanded_condition_stats` | `horse_condition_show_rate` 列があり非 NaN なら 1。列自体が無い場合は 0（軽量経路）。 |

## 4. 検証

- 単体: `tests/unit/test_synthetic_features.py` の `TestBuildFeaturesMinimalPathNullAlignment`（フラグ 2 本）。
- 回帰: `uv run task quality:backend`。

## 5. オフライン R1（軽量・純粋レーン参照 TOML）

`layer1_pure_lane_reference.toml`・`prefer_minimal_dataset=true`・`--run-name-suffix _r1_fullperiod_hyp5_hyp1_20260424` の 1 本。

- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_r1_fullperiod_hyp5_hyp1_20260424/20260423-195514/`
- **集約**: `mean_logloss_calibrated≈0.2467`（小数第 4 位までは従来の fullperiod 軽量 Run と一致）、`n_folds=9`、`total_predictions=80517`。`run_meta.json` の受入は従来どおり `decision=FAIL`（ROI 閾値）。
- **ログ**: `null_rate≈47.7%`（仮説 5 の NaN 整合により従来の軽量 Run より上昇しうる）。fold 内 `n_features=41`（フラグ 2 本追加に伴い静的列数が変化）。

## 6. 改訂履歴

| 日付       | 内容                        |
| ---------- | --------------------------- |
| 2026-04-24 | 初版（実装・単体・R1 記録） |
