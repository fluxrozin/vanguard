# stepe shadow メタ更新（2026w24）— Step 2 から完走 · 2026-06-23

## 概要

P0-A w24/w25 で省略していた **stepe shadow** のうち、**2026w24 のみ** Step 2 以降を完走した。  
既存 Stage1（`20260622-234915` · `test_end=2026-06-21`）を再利用し、R1 再実行は行っていない。

**2026w25** は Stage1 予測が **2026-06-14** までのため shadow 週次不可 — **一旦延期**（R1 再実行が必要）。

正本スクリプト: [`scripts/ops/stepe_meta_w23_update.sh`](../../../scripts/ops/stepe_meta_w23_update.sh)

## 実行サマリ（2026w24）

| Step | 内容                   | 成果                                                                                                                                                     |
| ---- | ---------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| —    | Stage1（再利用）       | `artifacts/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13_LEGACY_ODDS/20260622-234915/`（`race_date` max **2026-06-14**）                        |
| 2    | `build_meta_dataset`   | **69,801 行**（proxy 68,136 行除外）· `artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds_stepe_w098_w13.csv`                              |
| 3    | stepe `meta-model-run` | `artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13/20260623-114644/`（staging models dir）                           |
| 4    | shadow 週次 variant    | **975 行** · `artifacts/monitoring/mvp_weekly/2026w24_predictions_meta_week_shadow_meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.csv` |

ログ: `/tmp/stepe_meta_w24_step2.log`

## w25 延期理由

| 項目        | 内容                                                                                     |
| ----------- | ---------------------------------------------------------------------------------------- |
| 必要週      | 2026w25（2026-06-15〜06-21）                                                             |
| Stage1 上限 | `predictions.csv` の `race_date` max = **2026-06-14**（WF 最終 fold 15 が 1 日のみ）     |
| w25 Step 4  | `filter-weekly-predictions` が 0 行で失敗                                                |
| 再開条件    | Step 1 `profitability_runner` 再実行（ensemble · **数時間見込み**）後に Step 2〜4 を実施 |

## 再開手順（w24 · Step 2 以降）

```bash
STEPE_RUN_DIR=artifacts/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13_LEGACY_ODDS/20260622-234915 \
START_STEP=2 \
WEEK_LABEL=2026w24 \
TEST_END=2026-06-14 \
CONFIRMED_ODDS=artifacts/confirmed_odds/full_confirmed_odds_p0a_2026w24_test_end_20260614.csv \
bash scripts/ops/stepe_meta_w23_update.sh
```

## 更新履歴

| 日付       | 内容                                     |
| ---------- | ---------------------------------------- |
| 2026-06-23 | 初版 — w24 Step 2〜4 完走 · w25 一旦延期 |
