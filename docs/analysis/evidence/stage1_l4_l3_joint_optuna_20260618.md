# L4-L3-5 — 統合 OOF 上 joint Optuna — evidence — 2026-06-18

## 要点

- **WP**: L4-L3-5 — 80 trial · tier_s **hard** · 統合特徴 OOF 入力
- **判定**: **完走** — **tier_s pass 0** → Tier B 正本維持 · **L4-L3-6 不要**
- **次手**: [L4-L3 レーンクローズ](./stage1_l4_l3_feature_ablation_lane_closure_20260618.md) — 計画 §4 **レベル 6**

| 項目     | 値                                                                                                              |
| -------- | --------------------------------------------------------------------------------------------------------------- |
| manifest | `artifacts/monitoring/stage1_l4_l3_feature_ablation/stage1_l4_l3_joint_optuna_manifest.json`                    |
| optuna   | `artifacts/monitoring/stage1_l4_l3_feature_ablation/oof_joint_optuna/stage1_l4_joint_milp_gate_v8d_optuna.json` |
| 所要     | **~5.4h** wall-clock（08:31 → 13:54 UTC）                                                                       |
| 再現     | `uv run task analysis:stage1-l4-l3-joint-milp-gate-optuna`                                                      |

---

## 採点サマリ

| 項目           | 値                                      |
| -------------- | --------------------------------------- |
| tier_s pass 数 | **0** / 80 trial                        |
| 最良 trial     | **#0**（hybrid warm-start）· Tier **C** |
| Tier 分布      | S:0 · A:0 · B:2 · C:40 · —:38           |

---

## 最良 trial (#0) 回収率

| preset    | 全体   | 2025   | 2026 YTD |
| --------- | ------ | ------ | -------- |
| standard  | 101.7% | 91.6%  | 117.9%   |
| focus     | 96.0%  | 105.7% | 82.4%    |
| defensive | 89.3%  | 91.2%  | 86.5%    |

G-ROI · G-YEAR 未達 · G-PR · G-CORR 達成。

---

## L4-WF-L2 との比較

| 項目            | L4-WF-L2（70 列 OOF） | L4-L3-5（統合 69 列 OOF） |
| --------------- | --------------------- | ------------------------- |
| tier_s pass     | 0 / 80                | 0 / 80                    |
| 最良 trial      | #17 · Tier C          | #0 · Tier C               |
| focus 2025 最良 | 120.7%                | 105.7%（#0 warm-start）   |

特徴量統合（H1+H9）後の新 OOF 上でも **執行層 joint 探索は tier_s 未到達**。

---

## 解釈

1. L4-L3-3 で logloss 改善（0.2151 → 0.2132）は確認済みだが、**FPA019 · joint Optuna いずれも採用条件未達**。
2. 計画 §4.3 停止条件どおり **レベル 6（Tier B 正本維持）** — FPA016 ハイブリッド shadow pilot 継続。
3. **L4-L3-6**（PG-5 · PG-6）は tier_s ≥ 1 未達のため **不要**。
4. **本番 TOML 自動反映禁止**。

---

## 証拠チェーン

| 段階     | 正本                                                                                                                       |
| -------- | -------------------------------------------------------------------------------------------------------------------------- |
| L4-L3-4  | [`stage1_l4_l3_oof_fpa_audit_20260618.md`](./stage1_l4_l3_oof_fpa_audit_20260618.md)                                       |
| クローズ | [`stage1_l4_l3_feature_ablation_lane_closure_20260618.md`](./stage1_l4_l3_feature_ablation_lane_closure_20260618.md)       |
| 合議     | [`stage1_l4_l3_feature_ablation_council_minutes_20260617.md`](./stage1_l4_l3_feature_ablation_council_minutes_20260617.md) |
