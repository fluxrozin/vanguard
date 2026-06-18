# L4-WF-1 — Layer1 16 fold WF 再学習 — evidence — 2026-06-17

## 要点

- **WP**: L4-WF-1 — Layer1 **15 fold** WF 再学習（v2 · 本番 **70 列** 整合）
- **判定**: **完走** — `include_expanded=true` · 本番 models は復元済み
- **次手**: L4-WF-2（deploy 再スコア · 70 列ゲート）

| 項目     | 値                                                                         |
| -------- | -------------------------------------------------------------------------- |
| manifest | `artifacts/monitoring/stage1_l4_wf/stage1_l4_wf_shift_wf1_manifest.json`   |
| run_dir  | `artifacts/backtest/layer1_pure_wf_l1_1_i2_l4_wf_shift_expanded_20260617/` |
| OOF      | `artifacts/monitoring/stage1_l4_wf/oof_predictions_wf1.csv`（136,962 行）  |
| models   | `artifacts/monitoring/stage1_l4_wf/models/`（**70 列**）                   |
| 所要     | ~15 分                                                                     |

---

## v2 サマリ

| 指標                        | 値                                |
| --------------------------- | --------------------------------- |
| n_folds                     | **15**                            |
| mean_logloss_calibrated     | **0.2151**                        |
| production_column_alignment | **pass**（68 static + 2 TE = 70） |
| include_expanded            | **true**                          |

---

## v1（superseded）

| 項目 | 値                                |
| ---- | --------------------------------- |
| 列数 | 59（`include_expanded=false`）    |
| 判定 | superseded — 拡張統計 11 列未学習 |

**本番 TOML 自動反映禁止** — Tier B shadow pilot 維持。
