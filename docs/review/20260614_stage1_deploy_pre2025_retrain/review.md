# pre-2025 単一窓 deploy 再学習

| 項目      | 内容                                                                                             |
| --------- | ------------------------------------------------------------------------------------------------ |
| review_id | `20260614_stage1_deploy_pre2025_retrain`                                                         |
| 生成      | 2026-06-14T09:55:50.632945+00:00                                                                 |
| FPA011    | `20260614_u4_production_performance_audit_fpa011_deploy_pre2025_retrain`                         |
| 見積      | ~5.2 h 機械 + 2 h 人手                                                                           |
| manifest  | `artifacts/monitoring/stage1_deploy_pre2025_retrain/stage1_deploy_pre2025_retrain_manifest.json` |

## 0. 結論

- pre-2025 (〜2024-12-31) 単一窓で Stage1 を再学習し、deploy 再スコア → v3 校正 → FPA011 監査まで **完了**（実測 ~3.5 h）
- 本番 `artifacts/models` は **バックアップ後に復元** — レーン内 models のみ使用
- FPA011 集中: 全体 **85.63%** · 2025通年 **72.62%** · 2026 YTD **116.08%** — FPA009（91.12% / 86.02% / 103.34%）より **全体・2025 で悪化**。判定 **`continue_review`** — **本番反映不可**
- rescore 失敗 868 件（`rescore_failures_pre2025.json`）— パイプラインは完走

## 0.1 PG-1 整理（2026-06-14）

証跡: [`stage1_deploy_pg1_rescore_failures_20260614.md`](../../analysis/evidence/stage1_deploy_pg1_rescore_failures_20260614.md)

| 項目              | 内容                                                                                                  |
| ----------------- | ----------------------------------------------------------------------------------------------------- |
| 失敗件数          | 868 / 9999 レース（8.68%）                                                                            |
| カテゴリ          | **100% `missing_features`** — 前走3列（`prev_position` / `prev_last_3f` / `prev_speed_nishida`）欠落  |
| 根因              | 前走0件レースで列未追加 + pre-2025 モデル 59 列 → 欠損比率 5.08% > 閾値 5%（本番70列は 4.29% で通過） |
| 監査窓影響        | 354 / 4961 レース（7.1%）— deploy 欠損 · OOF `pred_proba` で監査完走                                  |
| PG-1.5/2 ブロック | **なし**（FPA009 パス）                                                                               |
| コード修正        | `realtime_features.py` — 前走0件時も前走3列を NaN で保持（再採点リランは未実施）                      |

## 1. ステップ状態

| ステップ     | 状態      |
| ------------ | --------- |
| train        | completed |
| rescore      | completed |
| calibration  | completed |
| diagnostics  | completed |
| fpa011_audit | completed |

FPA011 review: `docs/review/20260614_u4_production_performance_audit_fpa011_deploy_pre2025_retrain`

## 2. 主要パス

- work_root: `artifacts/monitoring/stage1_deploy_pre2025_retrain`
- retrained_models: `artifacts/monitoring/stage1_deploy_pre2025_retrain/models`
- audit_oof: `artifacts/monitoring/stage1_deploy_pre2025_retrain/oof_deploy_calibrated_v3_pre2025_for_audit.csv`

## 3. 再現

```bash
uv run task analysis:stage1-deploy-pre2025-retrain

# 途中再開 (学習済み)
uv run task analysis:stage1-deploy-pre2025-retrain -- --skip-train
```
