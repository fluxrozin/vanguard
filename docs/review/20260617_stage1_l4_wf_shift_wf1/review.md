# L4-WF-1 — Layer1 16 fold walk-forward 再学習

| 項目      | 内容                                                                     |
| --------- | ------------------------------------------------------------------------ |
| review_id | `20260617_stage1_l4_wf_shift_wf1`                                        |
| WP        | `L4-WF-1`                                                                |
| 生成      | 2026-06-17T07:51:17.736202+00:00                                         |
| 見積      | ~40h 機械 (16 fold x ~2.5h)                                              |
| manifest  | `artifacts/monitoring/stage1_l4_wf/stage1_l4_wf_shift_wf1_manifest.json` |

## 0. 結論

- L4-WF レーンの **Layer1 16 fold WF 再学習** を実行する
- 本番 `artifacts/models` は **バックアップ後に復元** — レーン内 models のみ使用
- OOF/deploy 70 列ゲートは **L4-WF-2** — 本番 TOML 自動反映 **禁止**

## 1. 学習状態

| 項目         | 値                                                                                        |
| ------------ | ----------------------------------------------------------------------------------------- |
| status       | completed                                                                                 |
| n_folds      | 15                                                                                        |
| fold_warning | —                                                                                         |
| run_dir      | `artifacts/backtest/layer1_pure_wf_l1_1_i2_l4_wf_shift_expanded_20260617/20260617-165119` |

## 2. 主要パス

- work_root: `artifacts/monitoring/stage1_l4_wf`
- retrained_models: `artifacts/monitoring/stage1_l4_wf/models`
- predictions_csv: `artifacts/monitoring/stage1_l4_wf/oof_predictions_wf1.csv`

## 3. 再現

```bash
uv run task analysis:stage1-l4-wf-shift-retrain

# 途中再開 (学習済み)
uv run task analysis:stage1-l4-wf-shift-retrain -- --skip-train
```
