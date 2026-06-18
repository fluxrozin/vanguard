# L4-WF-2 — OOF/deploy 再スコア — evidence — 2026-06-17

## 要点

- **WP**: L4-WF-2 — deploy 再スコア · **70 列整合** ゲート
- **判定**: **完走** — 失敗 **0%** · 比較窓 4,961 レース
- **次手**: L4-WF-3（枠別 isotonic A/B）

| 項目     | 値                                                                             |
| -------- | ------------------------------------------------------------------------------ |
| manifest | `artifacts/monitoring/stage1_l4_wf/stage1_l4_wf_shift_wf2_manifest.json`       |
| 出力 CSV | `artifacts/monitoring/stage1_l4_wf/oof_deploy_rescore_l4_wf.csv`（136,962 行） |
| 所要     | ~2時間53分                                                                     |

## ゲート

| ゲート         | 結果        |
| -------------- | ----------- |
| 70 列整合      | ✅ pass     |
| 再スコア失敗率 | ✅ **0.0%** |

**本番 TOML 自動反映禁止** — Tier B shadow pilot 維持。
