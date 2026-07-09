# v43 Y1 — 月次保守バッチ — 2026-07-08 完走

Status: **closed** — 施行日 **2026-07-08**（checklist 2026-07-06 から繰越）  
Related: [`v43_y1_monthly_maintenance_checklist_20260706.md`](../plans/v43_y1_monthly_maintenance_checklist_20260706.md)

**本番 TOML 自動反映禁止** — shadow · evidence 完走後にのみ採否合議。

---

## 要点

- **結論**: preset R11 · COMBO R9 · deploy R6 · FPA **すべて PASS / continue_review**。本番 TOML **変更なし**。
- **施行**: 2026-07-08 に 4 件同一日完走（ログ: `/tmp/vanguard_ops/monthly_*.log`）。

---

## 1. 実施サマリ

| 項目                | ラウンド       | 判定                     | 正本                                                                                                                                                                             |
| ------------------- | -------------- | ------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| preset trial 観測   | **11**         | **CONTINUE_OBSERVATION** | [R11](./stage1_preset_trial_observation_20260708_round11.md)                                                                                                                     |
| COMBO-87106 観察    | **9**          | **CONTINUE_OBSERVATION** | [R9](./combo87106_observation_20260706_round9.md)                                                                                                                                |
| deploy shadow pilot | **6**          | **CONTINUE_OBSERVATION** | [R6](./stage1_deploy_shadow_pilot_observation_20260708_round6.md) · `artifacts/monitoring/stage1_deploy_remediation/stage1_deploy_shadow_pilot_observation_20260708_round6.json` |
| FPA003/FPA004       | **2026-07-08** | **continue_review**      | [FPA](./fpa003_fpa004_performance_audit_20260708.md)                                                                                                                             |

---

## 2. 前回正本（2026-06 ad hoc）

| 項目   | ラウンド   | 判定                 | 正本                                                              |
| ------ | ---------- | -------------------- | ----------------------------------------------------------------- |
| preset | **10**     | CONTINUE_OBSERVATION | [R10](./stage1_preset_trial_observation_20260623_round10.md)      |
| COMBO  | **8**      | CONTINUE_OBSERVATION | [R8](./combo87106_observation_20260623_round8.md)                 |
| deploy | **5**      | CONTINUE_OBSERVATION | [R5](./stage1_deploy_shadow_pilot_observation_20260623_round5.md) |
| FPA    | 2026-06-23 | continue_review      | [FPA batch](./data_wait_research_bt_batch_20260623.md)            |

---

## 3. 次回ラウンド

| 項目   | 次 round | 予定       |
| ------ | -------- | ---------- |
| preset | **12**   | 2026-08-03 |
| COMBO  | **10**   | 2026-08-03 |
| deploy | **7**    | 2026-08-03 |
| FPA    | —        | 2026-08-03 |

---

## 4. 更新履歴

| 日付       | 内容                                |
| ---------- | ----------------------------------- |
| 2026-06-23 | テンプレ起票                        |
| 2026-07-08 | 4 件完走 · Status **closed** に更新 |
