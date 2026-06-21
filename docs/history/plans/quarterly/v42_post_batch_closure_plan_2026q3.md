# v42 次四半期開発計画 — post batch closure（2026 Q3 草案）

Status: **closed** — 2026-06-20 — [closure](../../analysis/evidence/v42_quarterly_plan_closure_20260620.md) · 次: [v43 active](../../plan/active/v43_maintenance_and_research_plan_2026q3.md)  
Related: [minutes](../../analysis/evidence/v42_quarterly_plan_council_minutes_20260620.md) · [`v41_quarterly_plan_closure_20260620.md`](../../analysis/evidence/v41_quarterly_plan_closure_20260620.md) · [`development-posture.md`](../../guide/development-posture.md)

**開発姿勢**: **本番運用なし** — 成果は **spec / テスト / 開発 Shadow / evidence** に留め、Gate · 層 A · 本番 TOML 自動反映は **行わない**。

---

## 要点

- **この文書の目的**: v41 closed 後の **2026-06 〜 2026-09（Q3 目安）** 開発テーマを束ねる傘計画である。
- **読者が取る判断**: 主レーンは **AUD-30**（ライブ購入停止の整理）。並行で **月次保守** · **校正 shadow** · **G-YEAR pilot** を進める。
- **いま関係あること**: v42 **closed** · v43 へ引き継ぎ · 本番 TOML 自動反映 **禁止**

---

## 0. 文書の目的

v41（指南書ギャップ · M-10）closed 後、合議待ちだった 3 テーマを解消し、次の開発キューを固定する。

### 0.1 本書が答える問い

1. **AUD-30**（ライブ週次ガードレール削除）をどう実装するか
2. **月次保守観測**（preset · COMBO · FPA · deploy pilot）をどう継続するか
3. **BT 伸び悩み**（校正 · G-YEAR）をどのレーンで検証するか

### 0.2 子計画

| ID     | 計画書 / 正本                                                                                                         | 種別         | トリガ |
| ------ | --------------------------------------------------------------------------------------------------------------------- | ------------ | ------ |
| **X1** | [`aud30_live_guardrail_removal_plan_20260620.md`](../../analysis/plans/aud30_live_guardrail_removal_plan_20260620.md) | **主レーン** | なし   |
| **X2** | preset trial maintenance — [P3 closure](../../analysis/evidence/stage1_preset_p3_lane_closure_20260620.md)            | **並行**     | 月次   |
| **X3** | COMBO · FPA · deploy shadow pilot 定期監視                                                                            | **並行**     | 月次   |
| **X4** | [`exp_cal01_calibration_lane_design_20260620.md`](../../analysis/plans/exp_cal01_calibration_lane_design_20260620.md) | **研究**     | なし   |
| **X5** | G-YEAR pilot — [Tier S 合議](../../analysis/evidence/stage1_tier_s_l4_gyear_council_minutes_20260620.md)              | **条件付き** | X2 R7  |
| **X6** | 本番再開準備                                                                                                          | **保留**     | 別合議 |

---

## 1. 背景

| 事実                      | 意味                                                                                                                       |
| ------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| v41 **2026-06-20 closed** | W1–W4 完走 · W5 waived · 必須キュー空                                                                                      |
| 合議待ち 3 件             | v42 傘 · AUD-30 · Tier S L4 / G-YEAR — 本合議で可決                                                                        |
| preset 設計ボトルネック   | 校正(ECE) · ゲート · フレーム — [設計 plan](../../analysis/plans/stage1_preset_design_and_execution_layers_20260620.md) §3 |
| AUD-30 起票               | 2026-06-14 運用者合意 · 実装未着手 — [`operations-guide.md`](../../guide/operations-guide.md) §4.2.3a                      |

---

## 2. Q3 優先順（合議可決 · 2026-06-20）

| 順   | レーン | 内容                            | 状態                                   |
| ---- | ------ | ------------------------------- | -------------------------------------- |
| 1    | **X1** | AUD-30 ライブガードレール削除   | ✅ **closed**                          |
| 並行 | **X2** | preset trial round 7+           | ✅ round 7 PASS                        |
| 並行 | **X3** | COMBO / FPA / deploy pilot      | ⏳ 月次継続                            |
| 2    | **X4** | CAL-01 校正 shadow ablation     | ✅ **closed** — reject_roi_degradation |
| 3    | **X5** | G-YEAR pilot（40 trial shadow） | ✅ **closed** — pilot_abort            |
| 保留 | **X6** | 本番再開                        | 別合議まで                             |

---

## 3. スコープ

### 3.1 In scope

- AUD-30 Phase 1 実装（live 経路の週次ガードレール適用削除）
- preset / COMBO / FPA / deploy の月次 evidence
- CAL-01 設計 · shadow ablation
- G-YEAR pilot 設計 · shadow 検証（full L4 200+ trial は **対象外**）

### 3.2 Out of scope

- 本番 TOML / NAS prod 自動反映
- Gate 1–4 正式 · 層 A forward
- Tier S レベル 4 本格（200+ trial Optuna）

---

## 4. 合議（2026-06-20 可決）

起票: [`v42_quarterly_plan_council_entry_20260620.md`](../../analysis/evidence/v42_quarterly_plan_council_entry_20260620.md)  
議事録: [`v42_quarterly_plan_council_minutes_20260620.md`](../../analysis/evidence/v42_quarterly_plan_council_minutes_20260620.md)

---

## 5. 改訂履歴

| 日付       | 内容                                                                                            |
| ---------- | ----------------------------------------------------------------------------------------------- |
| 2026-06-20 | 草案起票 · **合議可決** — X1 主レーン確定                                                       |
| 2026-06-20 | **closed** — [closure evidence](../../analysis/evidence/v42_quarterly_plan_closure_20260620.md) |
