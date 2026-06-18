# Stage1 L4 Phase 4 — 分割エスカレーション（8a→8b→8c）— クローズ — 2026-06-17

## 要点

- **判定**: Phase 4 分割エスカレーション **8a · 8b · 8c** はいずれも **tier_s 0/80** — **Tier S 未到達**。
- **数値**: 3 レーンすべて best trial **#0**（warm-start）— **G-YEAR 2 スライス不変**（標準 2026 **97.1%** · 別券種 2025 **99.0%**）。
- **後継**: **Phase 4 closed** — [`stage1_l4_phase4_tier_s_closure_20260617.md`](./stage1_l4_phase4_tier_s_closure_20260617.md) · 8d 完走 evidence [`stage1_l4_pg_l4_8d_joint_milp_gate_v8d_optuna_20260617.md`](./stage1_l4_pg_l4_8d_joint_milp_gate_v8d_optuna_20260617.md)

---

## 1. 完走ワークパッケージ

| ID  | 探索軸                         | tier_s   | best   | 備考                       |
| --- | ------------------------------ | -------- | ------ | -------------------------- |
| 8a  | 利益最大 MILP + joint ゲート   | **0/80** | #0 · B | warm-start 上回らず        |
| 8b  | 標準 volume + joint ゲート     | **0/80** | #0 · B | 標準 2026 **97.1%** 不変   |
| 8c  | 別券種 decouple + joint ゲート | **0/80** | #0 · B | 別券種 2025 **99.0%** 不変 |

**合計 trial**: 240（80 x 3）· **tier_s 達成: 0**

---

## 2. ゲート後回収率（全レーン共通 · best #0）

| 系       | 2025 通年 | 2026 YTD  | G-YEAR |
| -------- | --------- | --------- | ------ |
| 標準     | 105.2%    | **97.1%** | ❌     |
| 利益最大 | 120.2%    | 115.8%    | ✅     |
| 別券種   | **99.0%** | 101.9%    | ❌     |

---

## 3. Phase 4 分割エスカレーションの教訓

1. **1 系ずつ MILP を動かしても G-YEAR は埋まらない** — 8b（標準）· 8c（別券種）とも 80 trial 全滅。
2. **ゲート共同探索だけでは足りない** — 8a 時点で joint ゲート + 利益最大 MILP を同時探索済み。
3. **warm-start が全レーンの天井** — 探索は FPA016 ハイブリッド水準を上回れなかった。
4. **Phase 3 との整合** — 軸別（7a/b/c/d）+ combo（FPA016）+ 分割 joint（8a/b/c）の **3 段階** でも Tier S 0。

---

## 4. 次の選択肢

| 選択肢          | 内容                                                        | 前提                                  |
| --------------- | ----------------------------------------------------------- | ------------------------------------- |
| **PG-L4-8d**    | 標準 + 利益最大 + 別券種 MILP + joint ゲート **単一 study** | **完走 tier_s 0/80** — Phase 4 closed |
| **L4-WF**       | `l4_wf_shift_rescore_audit` — 窓シフト再採点                | **別合議**                            |
| **Tier B 維持** | FPA015 shadow pilot 継続 · 本番 TOML 自動反映 **禁止**      | 現行                                  |

---

## 5. 参照

| 段階 | 正本                                                                                                                        |
| ---- | --------------------------------------------------------------------------------------------------------------------------- |
| 8a   | [`stage1_l4_pg_l4_8a_joint_milp_gate_v8_optuna_20260616.md`](./stage1_l4_pg_l4_8a_joint_milp_gate_v8_optuna_20260616.md)    |
| 8b   | [`stage1_l4_pg_l4_8b_joint_milp_gate_v8b_optuna_20260616.md`](./stage1_l4_pg_l4_8b_joint_milp_gate_v8b_optuna_20260616.md)  |
| 8c   | [`stage1_l4_pg_l4_8c_joint_milp_gate_v8c_optuna_20260617.md`](./stage1_l4_pg_l4_8c_joint_milp_gate_v8c_optuna_20260617.md)  |
| 計画 | [`stage1_l4_phase4_tier_s_joint_pursuit_plan_20260616.md`](../plans/stage1_l4_phase4_tier_s_joint_pursuit_plan_20260616.md) |

**本番 TOML 自動反映**: 禁止
