# Stage1 L4 Phase 3 — Tier S 一括追求 — 計画 — 2026-06-15

Status: **closed** — クローズ [`stage1_l4_phase3_tier_s_closure_20260616.md`](../evidence/stage1_l4_phase3_tier_s_closure_20260616.md) · 後継 **Phase 4** [`stage1_l4_phase4_tier_s_joint_pursuit_plan_20260616.md`](stage1_l4_phase4_tier_s_joint_pursuit_plan_20260616.md)  
Related: [`stage1_l4_phase2_milp_redesign_plan_20260615.md`](stage1_l4_phase2_milp_redesign_plan_20260615.md) · [`stage1_deploy_remediation_next_plan_20260614.md`](stage1_deploy_remediation_next_plan_20260614.md)

**本番 TOML 自動反映禁止** — Tier S 候補も remediation 合議 · PG-5 後に昇格。

---

## 要点

- **目的**: FPA015 Tier B を経由せず **Tier S（G-ROI · G-YEAR · G-PR · G-CORR 全達）** を一括で狙う。
- **Phase 2 教訓**: 探索採点が **2025 通年のみ · 標準直交 G-CORR のみ** — 監査 `assign_adoption_tier` と不一致。
- **Phase 3 核心**: `stage1_l4_tier_s_goals.py` で採点共通化 · PG-L4-7 レーンで再探索。

---

## 0. FPA015 からのギャップ（Tier S）

| ゴール | FPA015 | Tier S に必要なこと                      |
| ------ | ------ | ---------------------------------------- |
| G-ROI  | ✅     | 維持                                     |
| G-YEAR | ❌     | 6 スライスすべて ≥100%                   |
| G-PR   | ✅     | 維持（固定 L4 #56/#16 キャッシュ）       |
| G-CORR | ❌     | **別券種–利益最大 overlap 65.6% → <40%** |

---

## 1. ワークパッケージ PG-L4-7

| ID               | 内容                             | 状態                                                                         |
| ---------------- | -------------------------------- | ---------------------------------------------------------------------------- |
| **採点共通化**   | `stage1_l4_tier_s_goals.py`      | ✅ 起票済み                                                                  |
| **PG-L4-7c**     | 別券種 MILP v7 Optuna            | ✅ **80 trial 完走**（max-races 500）· hard **0/80**                         |
| **PG-L4-7a**     | 標準 MILP · 2026 YTD hard        | ✅ **80 trial 完走**（max-races 500）· hard **0/80** · 全窓 2026 **97.1%**   |
| **PG-L4-7b**     | 利益最大 MILP · 2025 hard        | ✅ **80 trial 完走**（max-races 500）· hard **43/80** · 全窓 2025 **140.3%** |
| **#69+#38 監査** | 利益最大 #69 + FPA015 ゲート #38 | ✅ **Tier B 維持** · 2025 **107.4%** · G-CORR ✅                             |
| **FPA016**       | 3 系組み合わせ横並び監査         | ✅ **7 variant** · ハイブリッド **Tier B** · tier_s **0**                    |
| PG-L4-7d         | 系別ゲート · Tier S 採点         | ✅ **80 trial 完走** · tier_s **0/80** · best **#21 Tier B** · G-CORR ✅     |
| PG-5             | 封印窓 DSR/PBSR                  | ✅ ハイブリッド **PARTIAL** — 後継 Phase 4 へ                                |

---

## 2. PG-L4-7c 仕様

| 列         | 内容                                                              |
| ---------- | ----------------------------------------------------------------- |
| 固定       | L4 MILP cache — 標準 **#56** · 利益最大 **#16**                   |
| warm-start | PG-7 decouple **#17**                                             |
| hard       | G-ROI · **G-YEAR（2025+2026 YTD）** · G-CORR（**標準+利益最大**） |
| 成果物     | `artifacts/monitoring/stage1_l4_defensive_milp_v7/`               |
| task       | `analysis:stage1-l4-defensive-milp-v7-optuna`                     |

---

## 3. PG-L4-7a 仕様

| 列         | 内容                                               |
| ---------- | -------------------------------------------------- |
| 固定       | L4 MILP cache — 利益最大 **#16** · 別券種 **#17**  |
| warm-start | PG-L4-1 **#56**                                    |
| hard       | G-ROI 全窓 · **G-YEAR（2025+2026 YTD）**           |
| 成果物     | `artifacts/monitoring/stage1_l4_standard_milp_v7/` |
| task       | `analysis:stage1-l4-standard-milp-v7-optuna`       |

evidence: [`stage1_l4_pg_l4_7a_standard_milp_v7_optuna_20260615.md`](../evidence/stage1_l4_pg_l4_7a_standard_milp_v7_optuna_20260615.md)

---

## 4. PG-L4-7b 仕様

| 列         | 内容                                            |
| ---------- | ----------------------------------------------- |
| 固定       | L4 MILP cache — 標準 **#56** · 別券種 **#17**   |
| warm-start | PG-L4-2 **#16**                                 |
| hard       | G-ROI 全窓 · **G-YEAR（2025 通年のみ）**        |
| 成果物     | `artifacts/monitoring/stage1_l4_focus_milp_v7/` |
| task       | `analysis:stage1-l4-focus-milp-v7-optuna`       |

evidence: [`stage1_l4_pg_l4_7b_focus_milp_v7_optuna_20260615.md`](../evidence/stage1_l4_pg_l4_7b_focus_milp_v7_optuna_20260615.md)

---

## 5. PG-L4-7d 仕様

| 列         | 内容                                                                                |
| ---------- | ----------------------------------------------------------------------------------- |
| 固定 MILP  | FPA015 L4 キャッシュ **#56/#16/#17**（`--milp-input focus69_v7` で #69 差し替え可） |
| 探索       | **joint 3 系ゲート束**（42 params）· Tier S hard 採点                               |
| warm-start | identity ゲート + FPA015 PG-L4-4 **#4/#38/#49**                                     |
| 成果物     | `artifacts/monitoring/stage1_l4_postpurchase_gate_v7/`                              |
| task       | `analysis:stage1-l4-postpurchase-gate-v7-optuna`                                    |

evidence: [`stage1_l4_pg_l4_7d_postpurchase_gate_v7_optuna_20260616.md`](../evidence/stage1_l4_pg_l4_7d_postpurchase_gate_v7_optuna_20260616.md)

---

## 6. 変更履歴

| 日付       | 内容                                                                               |
| ---------- | ---------------------------------------------------------------------------------- |
| 2026-06-15 | Phase 3 Tier S 計画起票 · 7c 着手                                                  |
| 2026-06-15 | PG-L4-7a 実装 · 80 trial 完走（hard 0/80）                                         |
| 2026-06-15 | PG-L4-7b 実装 · 80 trial 完走（hard 43/80）                                        |
| 2026-06-16 | PG-L4-7d 実装 · 80 trial 完走（tier_s 0/80）                                       |
| 2026-06-16 | FPA016 7 variant · ハイブリッド · PG-5 PARTIAL · **Phase 3 closed** → Phase 4 起票 |
