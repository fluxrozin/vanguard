# stepe shadow メタ更新（2026w24）— 新 R1 反映 · Step 4 再生成 — 2026-06-23

## 概要

w25 全鎖で得た stepe R1（`20260623-120837`）を正として、**2026w24 shadow 週次** を再生成した。  
旧 w24 証跡（Stage1 再利用 `20260622-234915`）を **置換**。

正本スクリプト: [`scripts/ops/stepe_meta_w23_update.sh`](../../../scripts/ops/stepe_meta_w23_update.sh)

## 実行

```bash
STEPE_RUN_DIR=artifacts/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13_LEGACY_ODDS/20260623-120837 \
START_STEP=4 \
WEEK_LABEL=2026w24 \
TEST_END=2026-06-21 \
CONFIRMED_ODDS=artifacts/confirmed_odds/full_confirmed_odds_p0a_2026w24_test_end_20260614.csv \
BACKUP_DIR=artifacts/models_backup_l1_production_2026w25_20260623 \
bash scripts/ops/stepe_meta_w23_update.sh
```

## 成果物

| 段階     | パス                                                                                                                                                     |
| -------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| stepe R1 | `artifacts/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13_LEGACY_ODDS/20260623-120837/`                                                          |
| Meta Run | `artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13/20260623-204556/`                                                 |
| shadow   | `artifacts/monitoring/mvp_weekly/2026w24_predictions_meta_week_shadow_meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.csv` — **975 行** |

ログ: `/tmp/stepe_w24_step4.log`

## 補足

- Step 4 内で meta-model-run が再実行された（`20260623-204556`）。staging models は `artifacts/models_stepe_staging/` に更新。
- L1 本番 `artifacts/models` は `BACKUP_DIR` から復元済み。

## 関連

- 旧手順: [`stepe_meta_w24_step2_20260623.md`](./stepe_meta_w24_step2_20260623.md) — **superseded**（本書を正とする）
- w25: [`stepe_meta_w25_20260623.md`](./stepe_meta_w25_20260623.md)
