# stepe shadow メタ更新（2026w23）— 2026-06-08

## 概要

L1 Primary 週次（AUD-2）で失敗していた **stepe shadow** を、Stage1 再実行 → メタ CSV 再生成 → meta-model-run → shadow 週次 variant まで完走した。

正本スクリプト: [`scripts/ops/stepe_meta_w23_update.sh`](../../../scripts/ops/stepe_meta_w23_update.sh)

## 実行サマリ

| Step | 内容                                    | 成果                                                                                                                           |
| ---- | --------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| 0    | L1 本番 `artifacts/models` バックアップ | `artifacts/models_backup_l1_production_2026w23_20260608`                                                                       |
| 1    | stepe `profitability_runner`            | Run `artifacts/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13/20260608-162926/`（`decision=FAIL`・predictions 利用可） |
| 2    | `build_meta_dataset`                    | **68,826 行** · `confirmed_missing=0`                                                                                          |
| 3    | stepe `meta-model-run`                  | Run `.../20260608-182309/`（staging models dir）                                                                               |
| 4    | shadow 週次 variant                     | **687 行** · Run `.../20260608-182911/`                                                                                        |

**L1 本番モデル**: 各ステップ後に `meta_model_layer1_pure_l1_1_i2_production_w23_20260602` を復元済み。

## 主要パス

| 用途                       | パス                                                                                                                                        |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| Stage1 stepe               | `artifacts/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13/20260608-162926/predictions.csv`                                          |
| メタ CSV                   | `artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds_stepe_w098_w13.csv`                                                       |
| Meta Run（週次 shadow 用） | `artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13/20260608-182911/`                                    |
| shadow 週次 predictions    | `artifacts/monitoring/mvp_weekly/2026w23_predictions_meta_week_shadow_meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.csv` |
| shadow 比較                | `artifacts/monitoring/mvp_weekly/shadow_comparison/2026w23_shadow_comparison.csv`                                                           |

## 再開手順

Step 1 済みで Step 2 以降のみ:

```bash
STEPE_RUN_DIR=artifacts/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13/20260608-162926 \
START_STEP=2 \
bash scripts/ops/stepe_meta_w23_update.sh
```

## 更新履歴

| 日付       | 内容                                   |
| ---------- | -------------------------------------- |
| 2026-06-08 | 初版 — Step 1 単独完走後 DB 停止で中断 |
| 2026-06-08 | Step 2〜4 再開完走                     |
