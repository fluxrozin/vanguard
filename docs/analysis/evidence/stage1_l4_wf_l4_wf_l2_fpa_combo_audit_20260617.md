# L4-WF-L2-3 — FPA combo 監査 — evidence — 2026-06-17

## 要点

- **WP**: L4-WF-L2-3 — L4-WF-L2 Optuna 上位候補 FPA combo 監査
- **判定**: **完走** — **tier_s pass 0** → Tier B 正本維持
- **次手**: [L4-L3 可決](./stage1_l4_l3_feature_ablation_council_minutes_20260617.md) · L4-L3-1 着手

| 項目     | 値                                                                            |
| -------- | ----------------------------------------------------------------------------- |
| manifest | `artifacts/monitoring/stage1_l4_wf/stage1_l4_wf_l2_fpa_combo_manifest.json`   |
| fpa_json | `artifacts/monitoring/stage1_l4_wf/fpa018_l4_wf_l2_joint_combo_audit.json`    |
| review   | `docs/review/20260617_u4_production_performance_audit_fpa018_l4_wf_l2_joint/` |
| 所要     | **~10.5分**                                                                   |

## 監査対象

| variant                 | 由来                       |
| ----------------------- | -------------------------- |
| fpa015_baseline         | 参照 · FPA015 正本         |
| focus69_gate7d21_hybrid | 参照 · FPA016 ハイブリッド |
| l2_optuna_trial_17      | L4-WF-L2-2 **best**        |
| l2_optuna_trial_46      | L4-WF-L2-2 **Tier B**      |
| l2_optuna_trial_71      | L4-WF-L2-2 score 上位      |

## 採点サマリ

| 項目           | 値                  |
| -------------- | ------------------- |
| tier_s pass 数 | **0** / 5 variant   |
| 停止条件       | **tier_b_maintain** |
| L4-WF-L2-4     | **不要**            |

## variant 結果 (focus 2025)

| variant                 | Tier | tier_s | focus 2025 |
| ----------------------- | ---- | ------ | ---------: |
| fpa015_baseline         | —    | ❌     |      78.9% |
| focus69_gate7d21_hybrid | —    | ❌     |      90.0% |
| **l2_optuna_trial_17**  | C    | ❌     | **120.7%** |
| l2_optuna_trial_46      | B    | ❌     |          — |
| l2_optuna_trial_71      | C    | ❌     |     103.5% |

## 解釈

FPA 全窓監査でも **Tier S 未到達**。  
Optuna best (#17) の focus 2025 は **120.7%** と単窓採点と整合。  
G-YEAR 等は未達 — **執行層探索の天井** を FPA でも確認。  
**本番 TOML 自動反映禁止**。
