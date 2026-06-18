# L4-WF-3 — 枠別 isotonic A/B + Decision 配線 — evidence — 2026-06-17

## 要点

- **WP**: L4-WF-3 — 3 系 isotonic A/B · Decision v0_2 配線評価
- **判定**: **完走** — focus 主系 · 校正 CSV 出力済み
- **次手**: L4-WF-4（4961 レース FPA 再監査）

| 項目     | 値                                                                                |
| -------- | --------------------------------------------------------------------------------- |
| manifest | `artifacts/monitoring/stage1_l4_wf/stage1_l4_wf_shift_wf3_manifest.json`          |
| 校正 CSV | `artifacts/monitoring/stage1_l4_wf/oof_deploy_calibrated_l4_wf.csv`（136,962 行） |
| A/B JSON | `artifacts/monitoring/stage1_l4_wf/stage1_l4_wf_calibration_ab.json`              |
| 所要     | ~1.5 分                                                                           |

## focus 校正選定

| 指標             | 値                                |
| ---------------- | --------------------------------- |
| 学習窓           | **train_pre2025**（〜2024-12-31） |
| fit モード       | odds_proxy_focus                  |
| 2025 ECE         | **3.23 pt**                       |
| 2025 EV1.25+ ROI | 64.3%                             |

## Decision 配線

| 項目                | 値                                        |
| ------------------- | ----------------------------------------- |
| 学習 status         | **ok**                                    |
| 比較窓行数          | 68,826                                    |
| 参考: focus +3pt 枠 | ✅（Decision 閾値フィルタ · MILP 未配線） |

**本番 TOML 自動反映禁止** — Tier B shadow pilot 維持。
