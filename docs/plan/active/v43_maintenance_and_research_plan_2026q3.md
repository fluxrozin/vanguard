# v43 次四半期開発計画 — maintenance & research（2026 Q3 草案）

Status: **active** — 2026-06-20 v42 closed 引き継ぎ — [v42 closure](../../analysis/evidence/v42_quarterly_plan_closure_20260620.md)  
Related: [`development-posture.md`](../../guide/development-posture.md) · [`execution-backlog.md`](../../guide/execution-backlog.md)

**開発姿勢**: **本番運用あり**（2026-06-21 再開）— Y1 月次保守は継続。**Y4** で週次 P0-A · Gate を **必須** とする。

---

## 要点

- **この文書の目的**: v42 closed 後の **2026-06 〜 2026-09（Q3 目安）** を **月次保守 + 条件付き研究** で束ねる傘計画である。
- **読者が取る判断**: 主軸は **月次 shadow 観測**（**毎月第1月曜**）。P3-4 第3波 **closed**（W3-C5 shadow 採用）。
- **いま関係あること**: v43 **active** · **本番運用あり**（2026-06-21 再開）· P0-A は **2026w38 まで完走** · 次 **2026w39**（週末データ待ち）

---

## 0. 文書の目的

v42（AUD-30 · CAL-01 · G-YEAR · Perf-5 等）完走後、必須開発キューが空に近い状態を維持しつつ、定期観測と条件付き研究の入口を固定する。

### 0.1 本書が答える問い

1. **月次保守**（preset · COMBO · FPA · deploy pilot）をどう継続するか
2. **P3-4 第3波 Phase 3**（W3-C5 採否合議）をいつ実施するか
3. **本番運用**（Y4）の週次ゲートをどう継続するか

### 0.2 子計画

| ID     | 計画書 / 正本                                                                                                         | 種別       | トリガ                                                                                      |
| ------ | --------------------------------------------------------------------------------------------------------------------- | ---------- | ------------------------------------------------------------------------------------------- |
| **Y1** | preset · COMBO · FPA · deploy 月次 — [X3 batch](../../analysis/evidence/v42_x3_monthly_maintenance_batch_20260620.md) | **並行**   | **毎月第1月曜**                                                                             |
| **Y2** | [`p3_4_wave3_entry_plan_20260620.md`](../../analysis/plans/p3_4_wave3_entry_plan_20260620.md)                         | **研究**   | Phase 3 合議                                                                                |
| **Y3** | AlphaImpact / paper benchmark レーン（任意）                                                                          | **任意**   | 合議                                                                                        |
| **Y4** | 本番再開準備                                                                                                          | **active** | 2026-06-21 即時再開 — [plan](../../analysis/plans/v43_y4_prod_resume_prep_plan_20260621.md) |

---

## 1. 背景

| 事実                      | 意味                                                                                                                       |
| ------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| v42 **2026-06-20 closed** | X1–X5 完走 · X3 月次（COMBO overlay 調査完 · FPA skipped）                                                                 |
| 必須キュー                | **空に近い** — H4/H3 Phase1/H1/H5 同期済み                                                                                 |
| COMBO round 6             | 標準 0 件 — firm_bounded 主因 — [evidence](../../analysis/evidence/combo87106_overlay_zero_bets_investigation_20260620.md) |

---

## 2. Q3 優先順（2026-06-20 引き継ぎ）

| 順   | レーン | 内容                          | 状態                                                                                                                                                                        |
| ---- | ------ | ----------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 並行 | **Y1** | 月次保守観測                  | ⏳ **継続** — round 13/11/8 と FPA **2026-09-25 遅れ回収** · 次 **2026-10-05** · R13 REVIEW — [batch](../../analysis/evidence/v43_y1_monthly_maintenance_batch_20260925.md) |
| 2    | **Y2** | P3-4 第3波                    | **closed** — W3-C5 shadow — [closure](../../analysis/evidence/p3_4_wave3_lane_closure_20260621.md)                                                                          |
| 任意 | **Y3** | paper benchmark / AlphaImpact | 起票済み evidence 参照 · 深掘りは任意                                                                                                                                       |
| 継続 | **Y4** | 本番運用                      | **active** — P0-A は w24〜w38 ✅ · 次 w39（週末データ待ち）— [plan](../../analysis/plans/v43_y4_prod_resume_prep_plan_20260621.md)                                          |

---

## 2.1 月次保守スケジュール（Y1 正本）

| 項目     | 内容                                                                                                                                                                                                                                   |
| -------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 施行日   | **毎月第1月曜日**（JST · 祝日でも月曜を正とする）                                                                                                                                                                                      |
| 対象     | preset trial · COMBO-87106 · deploy shadow pilot · FPA003/FPA004                                                                                                                                                                       |
| 手順正本 | [`execution-backlog.md`](../../guide/execution-backlog.md) **「月次保守スケジュール」** · [`v43_y1_monthly_maintenance_checklist_20260706.md`](../../analysis/plans/v43_y1_monthly_maintenance_checklist_20260706.md) · §5.11（COMBO） |
| 次回目安 | **2026-10-05**（2026-09-07 定例は 2026-09-25 に遅れ回収）                                                                                                                                                                              |

---

## 3. スコープ

### 3.1 In scope

- preset / COMBO / FPA / deploy の月次 evidence
- P3-4 第3波 **closed** — [closure](../../analysis/evidence/p3_4_wave3_lane_closure_20260621.md)
- **優先度 B（B1–B6）** **2026-06-21 完走** — [minutes](../../analysis/evidence/priority_b_council_minutes_20260621.md)
- COMBO OOF 月次バックアップ手順 — operations-guide §5.11 · `--backup-oof-first`

### 3.2 Out of scope

- 本番 TOML / NAS prod 自動反映
- Gate 1–4 正式 · 層 A forward
- Tier S レベル 4 本格（200+ trial Optuna）
- 長時間 BT / Optuna（**明示許可なし**）

---

## 4. 改訂履歴

| 日付       | 内容                                                                                                                                                            |
| ---------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-09-25 | **Y1 月次** 09-07 遅れ回収 · R13 REVIEW · R11/R8 CONTINUE · FPA continue_review — [batch](../../analysis/evidence/v43_y1_monthly_maintenance_batch_20260925.md) |
| 2026-09-25 | w35〜w38 P0-A 埋め戻し完走 · 次 w39（週末データ待ち）                                                                                                           |
| 2026-09-24 | w34 P0-A 完走 · 次 w35（当時 DB 到達 · 未実行）                                                                                                                 |
| 2026-08-19 | w33 P0-A 完走 · 運用継続 B · 次 w34 DB 待ち                                                                                                                     |
| 2026-07-17 | w27/w28 P0-A · Y1 月次保守 round 12/10/7 と FPA を完走                                                                                                          |
| 2026-06-23 | w24/w25 P0-A 完走 · Y4 継続タスク更新                                                                                                                           |
| 2026-06-21 | **月次スケジュール固定** — 毎月第1月曜 · 正本 [`execution-backlog.md`](../../guide/execution-backlog.md)                                                        |
| 2026-06-21 | Y1 月次 — preset R9 · COMBO R7 · B2 remediation trial 完走                                                                                                      |
| 2026-06-21 | 優先度 B1–B6 完走 — [minutes](../../analysis/evidence/priority_b_council_minutes_20260621.md)                                                                   |
| 2026-06-21 | Phase 3 closed — W3-C5 shadow 採用 — [closure](../../analysis/evidence/p3_4_wave3_lane_closure_20260621.md)                                                     |
| 2026-06-21 | Phase 2 closed — W3-C5 tier_s — [evidence](../../analysis/evidence/p3_4_wave3_phase2_ablation_20260621.md)                                                      |
| 2026-06-20 | 初版 — v42 closed 引き継ぎ · Y1 月次主軸                                                                                                                        |
