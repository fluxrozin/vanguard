# Stage1 L4 Phase 4 — PG-L4-8 Tier S 共同最適化 — クローズ — 2026-06-17

## 要点

- **判定**: Phase 4（MILP × ゲート共同最適化 **8a〜8d**）は **Tier S 未到達** で **closed** とする。
- **数値**: 全 4 レーン **tier_s 0/80** · **320 trial 合計 · tier_s 0 件** — best すべて trial **#0**（FPA016 ハイブリッド warm-start）。
- **正本維持**: **Tier B** — `focus69_gate7d21_hybrid`（FPA016）· shadow pilot 継続 · **本番 TOML 自動反映禁止**。

---

## 1. 完走ワークパッケージ

| ID  | 探索軸                                 | tier_s   | best   | 所要（概算） |
| --- | -------------------------------------- | -------- | ------ | ------------ |
| 8a  | 利益最大 MILP + joint ゲート           | **0/80** | #0 · B | ~112 分      |
| 8b  | 標準 volume + joint ゲート             | **0/80** | #0 · B | ~206 分      |
| 8c  | 別券種 decouple + joint ゲート         | **0/80** | #0 · B | ~210 分      |
| 8d  | **3 系 MILP + joint ゲート完全 joint** | **0/80** | #0 · B | ~272 分      |

**合計**: 320 trial · **tier_s 達成: 0**

---

## 2. ゲート後回収率（全レーン共通 · best #0）

| 系       | 2025 通年 | 2026 YTD  | G-YEAR |
| -------- | --------- | --------- | ------ |
| 標準     | 105.2%    | **97.1%** | ❌     |
| 利益最大 | 120.2%    | 115.8%    | ✅     |
| 別券種   | **99.0%** | 101.9%    | ❌     |

---

## 3. Phase 4 教訓

1. **分割エスカレーション（8a→8b→8c）は G-YEAR を動かせない** — 各軸 80 trial 全滅。
2. **完全 joint（8d）も同天井** — 3 系 MILP 同時探索 80 trial でも warm-start 上回らず。
3. **Phase 3 + Phase 4 の総括** — 軸別 Optuna · combo 監査 · 分割 joint · 完全 joint の **4 段階** で Tier S 0。
4. **Tier B は安定** — G-ROI · G-PR · G-CORR は全レーンで維持 · PG-5 封印窓は別壁（Phase 3 PARTIAL 継続）。

---

## 4. 後継

| 選択肢          | 内容                                         | 状態                                                                                                                                                         |
| --------------- | -------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Tier B 正本** | FPA015 shadow pilot · FPA016 ハイブリッド    | **継続**                                                                                                                                                     |
| **FPA017**      | Phase 4 combo 横並び                         | **不要**（tier_s 候補なし）                                                                                                                                  |
| **PG-5 / PG-6** | Tier S 昇格                                  | **着手不要**                                                                                                                                                 |
| **L4-WF**       | `l4_wf_shift_rescore_audit` — 窓シフト再採点 | **可決** · **次: L4-WF-1** — [minutes](./stage1_l4_wf_tier_s_council_minutes_20260617.md) · [plan](../plans/stage1_l4_wf_tier_s_pursuit_plan_20260617.md) §4 |

---

## 5. 参照

| 段階    | 正本                                                                                                                                                         |
| ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 計画    | [`stage1_l4_phase4_tier_s_joint_pursuit_plan_20260616.md`](../plans/stage1_l4_phase4_tier_s_joint_pursuit_plan_20260616.md)                                  |
| 8a      | [`stage1_l4_pg_l4_8a_joint_milp_gate_v8_optuna_20260616.md`](./stage1_l4_pg_l4_8a_joint_milp_gate_v8_optuna_20260616.md)                                     |
| 8b      | [`stage1_l4_pg_l4_8b_joint_milp_gate_v8b_optuna_20260616.md`](./stage1_l4_pg_l4_8b_joint_milp_gate_v8b_optuna_20260616.md)                                   |
| 8c      | [`stage1_l4_pg_l4_8c_joint_milp_gate_v8c_optuna_20260617.md`](./stage1_l4_pg_l4_8c_joint_milp_gate_v8c_optuna_20260617.md)                                   |
| 8d      | [`stage1_l4_pg_l4_8d_joint_milp_gate_v8d_optuna_20260617.md`](./stage1_l4_pg_l4_8d_joint_milp_gate_v8d_optuna_20260617.md)                                   |
| Phase 3 | [`stage1_l4_phase3_tier_s_closure_20260616.md`](./stage1_l4_phase3_tier_s_closure_20260616.md)                                                               |
| FPA016  | [`fpa016_phase3_combo_comparison.md`](../../review/20260616_u4_production_performance_audit_fpa016_l4_phase3_combo_matrix/fpa016_phase3_combo_comparison.md) |

**本番 TOML 自動反映**: 禁止
