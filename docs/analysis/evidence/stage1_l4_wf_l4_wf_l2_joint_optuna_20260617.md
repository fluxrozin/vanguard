# L4-WF-L2-2 — 新 OOF 上 joint Optuna — evidence — 2026-06-17

## 要点

- **WP**: L4-WF-L2-2 — 80 trial · tier_s **hard**
- **判定**: **完走** — **tier_s pass 0** → Tier B 正本維持
- **次手**: [L4-L3 可決](./stage1_l4_l3_feature_ablation_council_minutes_20260617.md) · L4-L3-1 着手

| 項目     | 値                                                                                             |
| -------- | ---------------------------------------------------------------------------------------------- |
| manifest | `artifacts/monitoring/stage1_l4_wf/stage1_l4_wf_l2_joint_optuna_manifest.json`                 |
| optuna   | `artifacts/monitoring/stage1_l4_wf/oof_joint_optuna/stage1_l4_joint_milp_gate_v8d_optuna.json` |
| 所要     | **~5.1h** wall-clock                                                                           |

## 採点サマリ

| 項目           | 値                            |
| -------------- | ----------------------------- |
| tier_s pass 数 | **0** / 80 trial              |
| 最良 trial     | **#17** · Tier **C**          |
| Tier 分布      | S:0 · A:0 · B:1 · C:31 · —:48 |

## 最良 trial (#17) 回収率

| preset    | 全体   | 2025   |
| --------- | ------ | ------ |
| standard  | 98.4%  | 93.9%  |
| focus     | 114.4% | 120.7% |
| defensive | 77.4%  | 72.3%  |

G-ROI · G-YEAR · G-PR 未達 · G-CORR のみ達成。

## 解釈

新 OOF 上でも 80 trial 共同探索では **Tier S 未到達**。  
focus 2025 は **120.7%** と L4-WF-5 既知 combo（90%）より改善したが、**年別・全体ゴール未達**。  
**本番 TOML 自動反映禁止**。
