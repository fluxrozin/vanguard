# P4-1 トラック完了メモ（多モデルアンサンブル）

## 1. 完了定義（`future-work-track.md` §3.3 と同一）

**P4-1 は次を満たした時点でトラック完了**とする。

1. **3 モデル構成の学習・推論経路**: LGBM 主軸 + CatBoost + 任意 XGB（`run_walk_forward`・`[model]`・`inference_engine`）。
2. **合成比率の「最適化対象」**: オフラインで `[model]` の `ensemble_lgbm_weight`・`ensemble_catboost_share_of_secondary`・`ensemble_include_xgboost` 等を変更し、**Stage A**（logloss 系）→ **Stage B**（`selection_score`・§3.1）で評価する手順が正本化されている（[`p41_t1_4_ratio_optimization_20260411.md`](p41_t1_4_ratio_optimization_20260411.md)・[`methodology-and-metrics.md`](../../spec/methodology-and-metrics.md) §2.3）。
3. **制約と設定検証**: T1-5（`ModelConfig`・`_ensemble_tree_weights`）。
4. **受入ゲート**: T1-7 / T1-8（`operations-guide.md` §3.8・`check_weekly_operation_status`）。
5. **週次での比率自動切替（セレクタ）**は **本トラックに含めない**（運用コスト・説明責任のため。**M6-1 のフォロー**または別計画で扱う）。

## 2. 実行入口（オフライン比率スクリーニング）

| 手段                                                                              | コマンド / モジュール                                                                                                               |
| --------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| LGBM 重みグリッド（Walk-Forward 簡易・2 脚既定 / **3 脚は `--include-xgboost`**） | `uv run task analysis:screening-ensemble`（`scripts/screening_ensemble.py`。3 脚例は `p41_three_leg_backtest_plan_20260411.md` §3） |
| 本番相当・シナリオ集約                                                            | `uv run python -m vanguard.analysis.profitability_runner --config <TOML> --output-root ...`（`ensemble_*` を TOML で変更）          |
| Stage1 周辺の再最適化                                                             | `uv run task analysis:model-reopt`（別目的だが `[model]` 探索の先例）                                                               |

## 3. 主要証跡（T1-x）

| ID          | ファイル                                                                                 |
| ----------- | ---------------------------------------------------------------------------------------- |
| T1-1        | [`p41_t1_xgboost_adoption_memo_20260410.md`](p41_t1_xgboost_adoption_memo_20260410.md)   |
| T1-3        | [`p41_t1_3_ensemble_design_20260411.md`](p41_t1_3_ensemble_design_20260411.md)           |
| T1-4        | [`p41_t1_4_ratio_optimization_20260411.md`](p41_t1_4_ratio_optimization_20260411.md)     |
| T1-7 / T1-8 | [`p41_t1_7_t1_8_acceptance_gate_20260407.md`](p41_t1_7_t1_8_acceptance_gate_20260407.md) |

## 4. 改訂履歴

| 日付       | 内容                                    |
| ---------- | --------------------------------------- |
| 2026-04-11 | 初版（P4-1 トラック完了定義と実行索引） |
