# v43 Y1 — 月次保守バッチ — 2026-09-25 完走（09-07 定例の遅れ回収）

Status: **closed** — 施行日 **2026-09-25**（定例 2026-09-07 を 18 日遅れで回収）  
Related: [`v43_y1_monthly_maintenance_checklist_20260907.md`](../plans/v43_y1_monthly_maintenance_checklist_20260907.md) · [scrutiny](./next_task_scrutiny_20260925.md)

**本番 TOML 自動反映禁止** — shadow · evidence 完走後にのみ採否合議。

---

## 要点

- **結論**: COMBO R11 · deploy R8 · FPA **は継続観測 / continue_review**。**preset R13 は REVIEW_REQUIRED**（堅実の再現・参考帯 FAIL）。本番 TOML **変更なし**。
- **施行**: 2026-09-25 に 4 件同一日完走（ログ: `/tmp/vanguard_ops/monthly_20260925_*.log`）。

---

## 1. 実施サマリ

| 項目                | ラウンド       | 判定                     | 正本                                                              |
| ------------------- | -------------- | ------------------------ | ----------------------------------------------------------------- |
| preset trial 観測   | **13**         | **REVIEW_REQUIRED**      | [R13](./stage1_preset_trial_observation_20260924_round13.md)      |
| COMBO-87106 観察    | **11**         | **CONTINUE_OBSERVATION** | [R11](./combo87106_observation_20260925_round11.md)               |
| deploy shadow pilot | **8**          | **CONTINUE_OBSERVATION** | [R8](./stage1_deploy_shadow_pilot_observation_20260925_round8.md) |
| FPA003/FPA004       | **2026-09-25** | **continue_review**      | [FPA](./fpa003_fpa004_performance_audit_20260925.md)              |

### 1.1 preset R13 の要点（要確認）

- 堅実: 回収率 234.8% → **114.9%**（**-119.9pp**）· 購入率 6.31% → **56.84%**
- 参戦 L4: 再現 **PASS** · 参考帯内
- **推奨**: REVIEW_REQUIRED · **本番 TOML 変更なし** · 原因深掘りは別レーン（本バッチでは起票のみ）

---

## 2. 次回ラウンド

| 項目   | 次 round | 予定       |
| ------ | -------- | ---------- |
| preset | **14**   | 2026-10-05 |
| COMBO  | **12**   | 2026-10-05 |
| deploy | **9**    | 2026-10-05 |
| FPA    | —        | 2026-10-05 |

---

## 3. 更新履歴

| 日付       | 内容                                                          |
| ---------- | ------------------------------------------------------------- |
| 2026-09-25 | 09-07 定例を遅れ回収完走 · Status **closed** · R13 要確認記録 |
