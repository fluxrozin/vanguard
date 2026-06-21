# v42 傘計画 — クローズ — 2026-06-20

## 要点

- **この文書の目的**: v42（post batch closure）傘計画を **closed** とし、月次保守を v43 へ引き継ぐ。
- **読者が取る判断**: X1–X5 **完走** · X6 **保留**（本番再開合議）· X3 月次は **部分完走**（COMBO round 5 ブロック · FPA 未実行）。
- **次の傘計画**: **v43 active** — [`v43_maintenance_and_research_plan_2026q3.md`](../../plan/active/v43_maintenance_and_research_plan_2026q3.md)

---

## 1. 子計画最終状態

| ID     | 内容                          | 状態                                                                                                                                                     |
| ------ | ----------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **X1** | AUD-30 ライブガードレール削除 | ✅ **closed** — [closure](./aud30_live_guardrail_removal_closure_20260620.md)                                                                            |
| **X2** | preset trial 月次保守         | ✅ round 8 PASS — [R8](./stage1_preset_trial_observation_20260620_round8.md) · **backlog 月次継続**                                                      |
| **X3** | COMBO · FPA · deploy 月次     | **部分** — preset R8 ✅ · deploy R4 ✅ · COMBO R5 **blocked** · FPA **skipped**（BT 許可待ち） — [batch](./v42_x3_monthly_maintenance_batch_20260620.md) |
| **X4** | CAL-01 校正 shadow            | ✅ **closed** — [closure](./exp_cal01_shadow_ablation_closure_20260620.md)                                                                               |
| **X5** | G-YEAR pilot                  | ✅ **closed** — pilot_abort — [closure](./stage1_gyear_pilot_closure_20260620.md)                                                                        |
| **X6** | 本番再開準備                  | **保留** — 別合議まで                                                                                                                                    |

---

## 2. 任意レーン（H 項目）同期

| ID  | 内容              | 状態                                                                                                  |
| --- | ----------------- | ----------------------------------------------------------------------------------------------------- |
| H4  | Perf-5            | ✅ **closed** — [closure](./doctrine_integration_perf5_closure_20260620.md)                           |
| H3  | P3-4 第3波 Phase1 | ✅ 棚卸完走 · Phase 2 **pending**（BT 許可待ち） — [plan](../plans/p3_4_wave3_entry_plan_20260620.md) |
| H1  | P5-1              | ✅ **closed**（棚上げ維持） — [closure](./p5_1_research_shelved_closure_20260620.md)                  |
| H5  | Phase M           | ✅ rollup 更新 — [evidence](./phase_m_shadow_observation_h5_20260620.md)                              |

---

## 3. クローズ後の定期タスク（v43 へ移管）

| タスク              | 頻度     | 正本                                                                                           |
| ------------------- | -------- | ---------------------------------------------------------------------------------------------- |
| preset trial 観測   | 月次目安 | [P3 closure](./stage1_preset_p3_lane_closure_20260620.md) · round 9+                           |
| COMBO-87106 観察    | 月次目安 | round 4 — [evidence](./combo87106_observation_20260613.md) · **OOF 欠損解消後 round 5 再試行** |
| FPA 性能監査        | 月次目安 | [2026-06-13](./fpa003_fpa004_performance_audit_20260613.md) · **BT 許可後再実行**              |
| deploy shadow pilot | 月次目安 | [round 4](./stage1_deploy_shadow_pilot_observation_20260620_round4.md)                         |

---

## 4. 計画書の行き先

| ファイル                                                 | 移動先                                                               |
| -------------------------------------------------------- | -------------------------------------------------------------------- |
| `docs/plan/active/v42_post_batch_closure_plan_2026q3.md` | `docs/history/plans/quarterly/v42_post_batch_closure_plan_2026q3.md` |

Status: **closed** — 2026-06-20

---

## 5. 更新履歴

| 日付       | 内容                                                 |
| ---------- | ---------------------------------------------------- |
| 2026-06-20 | 初版 — v42 closed · X3 部分完走 · v43 へ月次保守移管 |
