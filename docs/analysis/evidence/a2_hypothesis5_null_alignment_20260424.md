# A2 仮説 5: 軽量 DataFrame と本番 DataFrame の欠損方針整合（2026-04-24）

## 1. 仮説（1 行）

`build_backtest_dataframe` の **列なし** と `build_features` 内の **`out.get(..., 0.0)` デフォルト** が同義になっており、軽量経路では「未結合＝能力ゼロ」と誤学習しうる。**列欠損は NaN** に揃え、本番側の left join 欠損と意味を一致させる。

## 2. 変更箇所

| ファイル                                        | 内容                                                                                                                                                                                                                                                     |
| ----------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `src/vanguard/analysis/features.py`             | `_numeric_series_or_nan` 追加。`condition_vs_overall` / `distance_vs_overall` / `turn_vs_overall`、`horse_stalker_prob` / `horse_closer_prob`、`dm_time_error_range`（DM 分岐内）、条件適性 `*_reliability` のデフォルトを **0 系列 → NaN 系列**に変更。 |
| `src/vanguard/analysis/profitability_runner.py` | `_ensure_minimal_feature_columns` の率・`horse_race_count` / `horse_win_rate` 補完を **0/1 → NaN**（カテゴリ文字列は従来どおり）。                                                                                                                       |

## 3. 検証

- 単体: `tests/unit/test_synthetic_features.py` の `TestBuildFeaturesMinimalPathNullAlignment`。
- 回帰: 既存 `build_features` / WF 系テストが通ること（`uv run task quality:backend`）。

## 4. オフライン R1（軽量・仮説 5 + 仮説 1 後）

`layer1_pure_lane_reference.toml`・`--run-name-suffix _r1_fullperiod_hyp5_hyp1_20260424`。

- **Run ディレクトリ**: `artifacts/backtest/layer1_pure_lane_reference_r1_fullperiod_hyp5_hyp1_20260424/20260423-195514/`
- **`mean_logloss_calibrated`**: ログ集約 **≈0.2467**（従来の `_r1_fullperiod_20260423` 軽量 Run と**小数第 4 位まで一致**。主指標は実質同水準）。
- **副**: `null_rate≈47.7%`（NaN 整合の帰結として上昇しうる）。詳細は [`a2_hypothesis1_data_availability_flags_20260424.md`](a2_hypothesis1_data_availability_flags_20260424.md) §5。

## 5. 改訂履歴

| 日付       | 内容                                                |
| ---------- | --------------------------------------------------- |
| 2026-04-24 | 初版（実装・単体テスト・索引）                      |
| 2026-04-24 | §4 追記: 軽量 R1 再採（hyp5+hyp1 サフィックス）結果 |
