# Stage1 L4 Phase 4 — Tier S 共同最適化 — 計画 — 2026-06-16

Status: **closed** — クローズ [`stage1_l4_phase4_tier_s_closure_20260617.md`](../evidence/stage1_l4_phase4_tier_s_closure_20260617.md)  
Related: [`stage1_l4_phase3_tier_s_pursuit_plan_20260615.md`](stage1_l4_phase3_tier_s_pursuit_plan_20260615.md)（**closed**）· [`stage1_deploy_remediation_next_plan_20260614.md`](stage1_deploy_remediation_next_plan_20260614.md)

**本番 TOML 自動反映禁止** — Tier S 候補も PG-5 PASS · PG-6 合議後にのみ昇格検討。

---

## 要点

- **目的**: Phase 3 で残った **G-YEAR 2 スライス**（標準 2026 · 別券種 2025）を、**MILP とゲートの共同探索** で埋め **Tier S** を狙う。
- **Phase 3 との差**: 軸別 Optuna（7a/b/c/d）+ 事後 combo（FPA016）→ **同一 study 内で MILP ノブとゲート束を同時探索**。
- **warm-start**: FPA016 ハイブリッド **PG-L4-7b #69 + PG-L4-7d #21**。

---

## 0. 残ギャップ（ハイブリッド正本 · ゲート後）

| ゴール | ハイブリッド      | Phase 4 で必要なこと                                                  |
| ------ | ----------------- | --------------------------------------------------------------------- |
| G-ROI  | ✅ 3 系全窓 ≥100% | 維持                                                                  |
| G-PR   | ✅                | 維持                                                                  |
| G-CORR | ✅ overlap ~0%    | 維持（hard 継続）                                                     |
| G-YEAR | ❌                | **標準 year_2026_ytd: 97.1%→100%** · **別券種 year_2025: 99.0%→100%** |

---

## 1. ワークパッケージ PG-L4-8

| ID                   | 内容                                                             | 状態                                                                                                              |
| -------------------- | ---------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| **Phase 3 クローズ** | closure evidence · FPA016 正本固定                               | ✅                                                                                                                |
| **PG-L4-8a**         | 利益最大 MILP + joint ゲート **共同 Optuna**                     | ✅ 80 trial · tier_s **0/80** — [evidence](../evidence/stage1_l4_pg_l4_8a_joint_milp_gate_v8_optuna_20260616.md)  |
| **PG-L4-8b**         | 8a 未達時 — **標準 MILP ノブ追加**（7a 型）                      | ✅ 80 trial · tier_s **0/80** — [evidence](../evidence/stage1_l4_pg_l4_8b_joint_milp_gate_v8b_optuna_20260616.md) |
| **PG-L4-8c**         | 8a/8b 未達時 — **別券種 MILP ノブ追加**（7c 型）                 | ✅ 80 trial · tier_s **0/80** — [evidence](../evidence/stage1_l4_pg_l4_8c_joint_milp_gate_v8c_optuna_20260617.md) |
| **PG-L4-8d**         | 8a〜8c 分割未達時 — **3 系 MILP + ゲート完全 joint**（最終手段） | ✅ 80 trial · tier_s **0/80** — [evidence](../evidence/stage1_l4_pg_l4_8d_joint_milp_gate_v8d_optuna_20260617.md) |
| **FPA017**           | Phase 4 候補 combo 横並び監査                                    | **不要** — tier_s 候補なし · Phase 4 closed                                                                       |
| **PG-5**             | 封印窓 DSR/PBSR                                                  | **着手不要** — Tier S 候補なし                                                                                    |
| **PG-6**             | remediation 合議                                                 | **着手不要**                                                                                                      |

---

## 2. PG-L4-8a 仕様（第一弾）

| 列                     | 内容                                                                                    |
| ---------------------- | --------------------------------------------------------------------------------------- |
| 探索変数               | **利益最大 throttle knobs**（7b 型）+ **joint 3 系ゲート束**（7d 型 · 42 params）       |
| 固定 MILP              | 標準 **#56** · 別券種 **#17**（FPA015 L4 キャッシュ）                                   |
| 採点                   | `assess_tier_goals` — **tier_s hard**（G-ROI · G-YEAR · G-PR · G-CORR 全達でのみ PASS） |
| warm-start             | enqueue **#69** MILP params + **7d #21** gate params + identity                         |
| trial 数               | **80**（Phase 3 同型 · max-races 500 は使わず全窓採点）                                 |
| 成果物                 | `artifacts/monitoring/stage1_l4_joint_milp_gate_v8/`                                    |
| task（予定）           | `analysis:stage1-l4-joint-milp-gate-v8-optuna`                                          |
| 実装モジュール（予定） | `stage1_l4_joint_milp_gate_v8_optuna.py`                                                |

**停止条件**: `tier_s_pass_count ≥ 1` → FPA017 + PG-5 へ。`0/80` → 8b へ。

---

## 3. PG-L4-8b 仕様（エスカレーション A）

| 列         | 内容                                                                     |
| ---------- | ------------------------------------------------------------------------ |
| 追加変数   | **標準 volume knobs**（7a 型）                                           |
| 固定       | 別券種 **#17** · 利益最大は 8a best または #69 固定                      |
| 狙い       | **標準 2026 YTD ≥100%** — Phase 3 7a 単独では未達だった軸                |
| warm-start | 8a best trial                                                            |
| 成果物     | `artifacts/monitoring/stage1_l4_joint_milp_gate_v8/standard_escalation/` |
| task       | `analysis:stage1-l4-joint-milp-gate-v8b-optuna`                          |
| 実装       | `stage1_l4_joint_milp_gate_v8b_optuna.py`                                |

**停止条件**: `tier_s_pass_count ≥ 1` → FPA017 + PG-5 へ。`0/80` → 8c へ。**2026-06-16 完走: 0/80 → 8c**。

---

## 4. PG-L4-8c 仕様（エスカレーション B）

| 列         | 内容                                                                      |
| ---------- | ------------------------------------------------------------------------- |
| 追加変数   | **別券種 decouple knobs**（7c 型）                                        |
| 狙い       | **別券種 2025 通年 ≥100%** — 1pt 未満の残ギャップ                         |
| 制約       | G-ROI 全窓 hard 維持 · G-CORR 悪化時は score 大幅減点                     |
| warm-start | 8b best または 8a best                                                    |
| 成果物     | `artifacts/monitoring/stage1_l4_joint_milp_gate_v8/defensive_escalation/` |
| task       | `analysis:stage1-l4-joint-milp-gate-v8c-optuna`                           |
| 実装       | `stage1_l4_joint_milp_gate_v8c_optuna.py`                                 |

**停止条件**: `tier_s_pass_count ≥ 1` → FPA017 + PG-5 へ。`0/80` → 8d 合議へ。**2026-06-17 完走: 0/80 → 8d 合議起票**。

---

## 5. PG-L4-8d 仕様（最終 joint · 任意）

| 列     | 内容                                                            |
| ------ | --------------------------------------------------------------- |
| 条件   | 8a〜8c で tier_s 依然 0 — **合議可決済 · 2026-06-17 実装着手**  |
| 探索   | 標準 + 利益最大 + 別券種 MILP + joint ゲート **単一 study**     |
| 成果物 | `artifacts/monitoring/stage1_l4_joint_milp_gate_v8/full_joint/` |
| task   | `analysis:stage1-l4-joint-milp-gate-v8d-optuna`                 |
| 実装   | `stage1_l4_joint_milp_gate_v8d_optuna.py`                       |

**停止条件**: `tier_s_pass_count ≥ 1` → FPA017 + PG-5 へ。**2026-06-17 完走: 0/80 → Phase 4 closed**。

---

## 6. FPA017 · PG-5

| 項目   | 内容                                                                         |
| ------ | ---------------------------------------------------------------------------- |
| FPA017 | FPA016 拡張 — Phase 4 best + Phase 3 ハイブリッド + FPA015 正本              |
| PG-5   | `analysis:stage1-l4-pg5-hybrid-sealed-dsr-pbsr` パターンを Tier S 候補に適用 |
| 昇格   | **verdict=PASS** かつ **assess_tier_goals → Tier S** の両方                  |

---

## 7. Done 条件（Phase 4）

| レベル     | 条件                                                                                                    |
| ---------- | ------------------------------------------------------------------------------------------------------- |
| **最小**   | 8a 80 trial 完走 · evidence 起票 · tier_s_pass_count 記録                                               |
| **目標**   | **tier_s_pass_count ≥ 1** · FPA017 で全窓再確認 · PG-5 PASS                                             |
| **失敗時** | 8b→8c→8d エスカレーション完走 · **L4-WF 起票済** — [plan](stage1_l4_wf_tier_s_pursuit_plan_20260617.md) |

---

## 8. 変更履歴

| 日付       | 内容                                                                             |
| ---------- | -------------------------------------------------------------------------------- |
| 2026-06-16 | Phase 4 計画起票 · Phase 3 closed · PG-L4-8 合議起票                             |
| 2026-06-16 | PG-L4-8a 80 trial 完走 · tier_s 0/80 · 8b エスカレーション                       |
| 2026-06-16 | PG-L4-8b 80 trial 完走 · tier_s 0/80 · 8c エスカレーション                       |
| 2026-06-17 | PG-L4-8c 80 trial 完走 · tier_s 0/80 · 分割エスカレーション closed · 8d 合議起票 |
| 2026-06-17 | PG-L4-8d 80 trial 完走 · tier_s 0/80 · **Phase 4 closed** · Tier B 正本維持      |
