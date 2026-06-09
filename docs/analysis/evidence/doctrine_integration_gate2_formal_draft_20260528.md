# Doctrine Integration Gate 2 正式判定 — 下書き — 2026-05-28

## 概要

checklist §3.2 の Gate 2 通過条件について、**§B（層 B 完了）** と **§A（層 A forward 待ち）** を分離する。本書は正式判定の下書きである。判定時は `doctrine_integration_gate2_<判定日>.md` にコピーする。

**加速トラック**: 層 A **連続2週**（W1=w23, W2=w24）が Gate 2 層 A 前提。

---

## §B — 層 B — 事前計算済み

| #   | 条件                      | 状態      | 根拠                                                                                                                                           |
| --- | ------------------------- | --------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | P3 Cell A- 事後不的中     | ✅ waiver | [P3 minutes](./doctrine_integration_gate2_p3_council_minutes_20260527.md) — forward 再評価待ち                                                 |
| 2   | P3 Cell B+ ROI 改善傾向   | ✅        | [supplement](./doctrine_integration_gate2_p3_layer_b_supplement_20260527.md)                                                                   |
| 3   | P3 Cell C- 過剰 skip なし | ✅        | [rehearsal](./doctrine_integration_gate2_rehearsal_20260527.md)                                                                                |
| 4   | P3 Zone Brier/ECE         | ✅ waiver | [P3 minutes](./doctrine_integration_gate2_p3_council_minutes_20260527.md)                                                                      |
| 5   | P3 計算時間 ≤ 1.3×        | ✅        | [supplement](./doctrine_integration_gate2_p3_layer_b_supplement_20260527.md)                                                                   |
| 6   | P6 SKIP filter            | ✅ waiver | [minutes](./doctrine_integration_gate2_p6_council_minutes_20260527.md) — [prep 20260528](./doctrine_integration_P6_skip_week_prep_20260528.md) |
| 8   | P10 SHAP #8               | ✅        | [minutes](./doctrine_integration_gate2_p10_council_minutes_20260527.md)                                                                        |
| 10  | P4 Firm Soft 比 ROI/DD    | ✅ 候補   | [firm bounded](./doctrine_integration_P4_firm_bounded_20260527.md) — [P4 prep](./doctrine_integration_P4_firm_data_wait_prep_20260528.md)      |

**層 B+ 補強（Gate 本編外）**:

- [B+-3 w18–w21](./doctrine_integration_layer_b_plus_late_strata_w18_w21_20260528.md)
- [B+-4 w10–w13](./doctrine_integration_layer_b_plus_prod_post_p3_go_20260528.md)

---

## §A — 層 A — DB 到達待ち

### 2026-05-28 プローブ

正本: `artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json`（**2026-05-28T07:55 UTC**）

- `w1_ready`: **false**（w23–w26 すべて 0 行）
- `p0_ready`: **false**（w22 0 行）

| #   | 条件                  | 状態 | 備考                |
| --- | --------------------- | ---- | ------------------- |
| 6   | P6 SKIP 数値効果 4 週 | ⏳   | SKIP レース DB 0 件 |
| 7   | P6 n_bets ≥ 150       | ⏳   | forward 週次        |
| 9   | P12 NO_BET 週次透明化 | ⏳   | forward 週次        |

---

## 通過判定結果（未記入）

| 項目      | 値                                                                                                              |
| --------- | --------------------------------------------------------------------------------------------------------------- |
| 判定日時  | **未定**                                                                                                        |
| 判定結果  | **保留**（層 B 充足・層 A 未着手）                                                                              |
| 部分合議  | P3 Prod GO / P6 waiver / P10 #8 — 2026-05-27                                                                    |
| Gate 正式 | **2026-05-28 延期可決** — [pending closure](./doctrine_integration_pending_closure_council_minutes_20260528.md) |

## 合議前タスク

1. [x] 層 B rehearsal — [rehearsal](./doctrine_integration_gate2_rehearsal_20260527.md)
2. [x] P6 SKIP 準備完結 — [prep](./doctrine_integration_P6_skip_week_prep_20260528.md)
3. [x] P4 Firm データ待ち方針 — [prep](./doctrine_integration_P4_firm_data_wait_prep_20260528.md)
4. [x] 層 B+ B+-3 / B+-4
5. [ ] forward 到達後: 層 A weekly + P6 SKIP 週 replay（SKIP 出現時のみ）
6. [ ] 本下書きを `doctrine_integration_gate2_<判定日>.md` にコピー

## 参照

- [checklist §3.2](../../history/plans/doctrine-integration/doctrine-integration-checklist.md)
- [formal prep 20260527](./doctrine_integration_gate2_formal_prep_20260527.md)
