# P4-1 T1-4: 多モデル合成比率の探索方針

`future-work-track.md` §3.2 **T1-4** に対応する。**実装の重み定義**は `p41_t1_3_ensemble_design_20260411.md` および `src/vanguard/analysis/model.py` の `_ensemble_tree_weights` を正本とする。

## 1. 探索チャネル（優先順）

1. **Optuna または離散グリッド**（**主・P4-1 で完了扱い**）: オフラインで `profitability_runner` を同一 `period`・同一特徴フラグに固定し、`[model]` の `ensemble_lgbm_weight`・`ensemble_catboost_share_of_secondary`・`ensemble_include_xgboost` を振る。実行コストが大きいため、**まず狭いグリッド**（例: `ensemble_lgbm_weight` を 0.5〜0.98、3 脚時は `ensemble_catboost_share_of_secondary` を 0.3〜0.7）から始める。軽量な LGBM 重みスクリーニングは `uv run task analysis:screening-ensemble`（`scripts/screening_ensemble.py`）を参照する。
2. **週次セレクタによる自動比率切替**（**P4-1 スコープ外**）: 本番安定性・説明責任のコストが高いため、**T1-7 受入ゲート**とセットで別途設計する。**P4-1 トラック完了後**の **M6-1 フォロー**または新項目とする（`future-work-track.md` §3.3）。

## 2. 目的関数（Stage A / Stage B）

`methodology-and-metrics.md` §2.3 の **Stage A / Stage B** に合わせる。

| 段階        | 主な指標                                                                                                                     | 用途                                                 |
| ----------- | ---------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------- |
| **Stage A** | `run_walk_forward` の **`mean_logloss_calibrated`**（および必要なら生 logloss）                                              | 比率候補の**粗スクリーニング**・試行数削減           |
| **Stage B** | `profitability_runner` のシナリオ集約に基づく **`selection_score`**（§3.1 の ROI 代理・DD・`n_bets` と `acceptance` の合成） | **採否の第一級**。logloss のみでの最終採用は行わない |

## 3. 制約（T1-5 と整合）

- TOML 読込時、`ModelConfig` は **LGBM のブレンド重みが CatBoost・XGBoost の各重み以上**であることを検証する（同値は可）。定義は `_ensemble_tree_weights` の出力 `(w_lgb, w_cat, w_xgb)` に対し `w_lgb >= w_cat` かつ `w_lgb >= w_xgb`（副系重みが 0 の脚は比較から除外してよい）。

## 4. 参照

- 合成定義: [`p41_t1_3_ensemble_design_20260411.md`](p41_t1_3_ensemble_design_20260411.md)
- 採用指標: [`methodology-and-metrics.md`](../../spec/methodology-and-metrics.md) §2.3・§3.1
- 設定キー: `profitability_runner` の `[model]`（`ensemble_*`, `xgboost_params`, `catboost_params`）

## 5. 改訂履歴

| 日付       | 内容                                                                                                     |
| ---------- | -------------------------------------------------------------------------------------------------------- |
| 2026-04-11 | 初版（T1-4 方針を確定記録）                                                                              |
| 2026-04-11 | 探索チャネル 1 に `analysis:screening-ensemble` を追記。チャネル 2 を P4-1 スコープ外と明記（§3.3 整合） |
