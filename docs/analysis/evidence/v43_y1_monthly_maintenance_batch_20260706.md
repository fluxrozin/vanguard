# v43 Y1 — 月次保守バッチ — 2026-07-06（テンプレ）

Status: **scheduled** — 施行日 **2026-07-06（第1月曜）**  
Related: [`v43_y1_monthly_maintenance_checklist_20260706.md`](../plans/v43_y1_monthly_maintenance_checklist_20260706.md)

**本番 TOML 自動反映禁止** — shadow · evidence 完走後にのみ採否合議。

---

## 要点

- **この文書の目的**: 2026-07 月次 Y1 バッチ（4 件）の実施結果を 1 枚にまとめる **テンプレ** である。
- **2026-06 前倒し**: preset R10 · COMBO R8 · deploy R5 · FPA 2026-06-23 は [research BT](./data_wait_research_bt_batch_20260623.md) で完走済み。
- **7/6 の選択肢**: (A) サマリ再確認のみ · (B) round **11 / 9 / 6** で再実行

---

## 1. 実施サマリ（施行日に記入）

| 項目                | ラウンド       | 判定  | 正本   |
| ------------------- | -------------- | ----- | ------ |
| preset trial 観測   | **11**         | _TBD_ | _path_ |
| COMBO-87106 観察    | **9**          | _TBD_ | _path_ |
| deploy shadow pilot | **6**          | _TBD_ | _path_ |
| FPA003/FPA004       | **2026-07-06** | _TBD_ | _path_ |

---

## 2. 前回正本（2026-06 ad hoc）

| 項目   | ラウンド   | 判定                 | 正本                                                              |
| ------ | ---------- | -------------------- | ----------------------------------------------------------------- |
| preset | **10**     | CONTINUE_OBSERVATION | [R10](./stage1_preset_trial_observation_20260623_round10.md)      |
| COMBO  | **8**      | CONTINUE_OBSERVATION | [R8](./combo87106_observation_20260623_round8.md)                 |
| deploy | **5**      | CONTINUE_OBSERVATION | [R5](./stage1_deploy_shadow_pilot_observation_20260623_round5.md) |
| FPA    | 2026-06-23 | continue_review      | [FPA batch](./data_wait_research_bt_batch_20260623.md)            |

---

## 3. Done 条件（checklist 転記）

1. 4 件同一日完走
2. 各 evidence MD + JSON 正本パス記載
3. 本書 §1 判定欄を埋める
4. `execution-backlog` 月次行を更新

---

## 4. 更新履歴

| 日付       | 内容         |
| ---------- | ------------ |
| 2026-06-23 | テンプレ起票 |
