# ドキュメント横断同期 — 合議待ち一括可決 — 2026-06-20

- generated_at: `2026-06-20`
- scope: v42 傘計画 · AUD-30 · Tier S / G-YEAR 合議 · CAL-01 起票

## 1. 同期の背景

2026-06-20 時点で **合議待ち 3 件**（v42 傘 · AUD-30 · Tier S L4 / G-YEAR）を一括合議し、開発キューを再開した。

**本番 TOML 自動反映は行わない。**

## 2. 合議結果一覧

| レーン             | 判定                      | 正本 evidence                                                                                                            |
| ------------------ | ------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| **v42 傘計画**     | **active**                | [`v42_quarterly_plan_council_minutes_20260620.md`](./v42_quarterly_plan_council_minutes_20260620.md)                     |
| **AUD-30**         | **active** — Phase 1 着手 | [`aud30_live_guardrail_removal_council_minutes_20260620.md`](./aud30_live_guardrail_removal_council_minutes_20260620.md) |
| **Tier S full L4** | **保留維持**              | [`stage1_tier_s_l4_gyear_council_minutes_20260620.md`](./stage1_tier_s_l4_gyear_council_minutes_20260620.md)             |
| **G-YEAR pilot**   | **可決** — H-GYEAR-01     | 同上                                                                                                                     |
| **CAL-01**         | **active**                | [`exp_cal01_calibration_lane_design_20260620.md`](../plans/exp_cal01_calibration_lane_design_20260620.md)                |

## 3. v42 子計画（active）

| ID  | 内容                         | 状態        |
| --- | ---------------------------- | ----------- |
| X1  | AUD-30 live ガードレール削除 | ⏳ 着手     |
| X2  | preset trial round 7+        | ⏳ 月次     |
| X3  | COMBO / FPA / deploy 月次    | ⏳ 継続     |
| X4  | CAL-01 校正 shadow           | ⏳ 設計後   |
| X5  | G-YEAR pilot 40 trial        | ⏳ X2 R7 後 |
| X6  | 本番再開                     | 保留        |

## 4. 更新した正本

| レイヤ            | ファイル                                                                                          |
| ----------------- | ------------------------------------------------------------------------------------------------- |
| plan/active       | `v42_post_batch_closure_plan_2026q3.md`                                                           |
| analysis/plans    | `aud30_live_guardrail_removal_plan_20260620.md` · `exp_cal01_calibration_lane_design_20260620.md` |
| evidence          | 本書 + 合議 entry/minutes 5 組                                                                    |
| guide             | `development-posture.md` · `execution-backlog.md` · `strategy-and-roadmap.md`                     |
| docs/plan         | `README.md` · `active/README.md`                                                                  |
| history/quarterly | `README.md`（v42 active 参照）                                                                    |

**意図的に §6 追記なし**: 計画起票のみ · 本番未反映（[`docs-sync.md`](../../guide/docs-sync.md) §2）。

## 5. 更新履歴

| 日付       | 内容                                  |
| ---------- | ------------------------------------- |
| 2026-06-20 | 初版 — 合議待ち 3 件可決 · v42 active |
