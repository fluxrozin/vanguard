# Doctrine Integration Gate 4 正式判定 — 下書き — 2026-05-28

## 概要

checklist §3.4 の Gate 4 通過条件について、**§B（層 B 完了）** と **§A（層 A 連続4週・短縮不可）** を分離する。正式判定時は `doctrine_integration_gate4_<判定日>.md` にコピーする。

**P4 Hard**: 層 B gate10 **未達** → **Firm bounded 維持** — [methodology](./doctrine_integration_P4_portfolio_opt_methodology_20260528.md)

---

## §B — 層 B

| #   | 条件            | 状態        | 根拠                                                                                                                                                  |
| --- | --------------- | ----------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | P4 Hard α=0.20  | ❌ 層 B     | [hard bounded](./doctrine_integration_P4_hard_bounded_20260528.md) — Firm 維持 — [P4 prep](./doctrine_integration_P4_firm_data_wait_prep_20260528.md) |
| 2   | P5 Stage 3      | 部分        | [minutes](./doctrine_integration_P5_stage3_council_minutes_20260528.md) — #1 可決 / #2–4 延期                                                         |
| 4   | P9 READ 寄与    | ✅ waiver   | [read_shadow](./doctrine_integration_P9_read_shadow_20260527b.md)                                                                                     |
| 5   | P14 時間 ≤ 1.3× | ✅          | [benchmark](./doctrine_integration_P14_pl_shadow_benchmark_20260527.md)                                                                               |
| 6   | P14 PL EV       | ✅ waiver   | [minutes](./doctrine_integration_gate4_p14_council_minutes_20260527.md)                                                                               |
| 7   | P17 Stage 4     | ✅          | [Stage 4](./doctrine_integration_P17_stage4_release_20260527.md)                                                                                      |
| 10  | 新統計四半期    | ✅ 持ち越し | [stats deferral](./doctrine_integration_gate4_p17_stats_deferral_minutes_20260528.md)                                                                 |

**層 B+**: [P5 B+-5](./doctrine_integration_P5_layer_b_plus_reaggregate_20260528.md) · Stage 2 [adoption gate](./doctrine_integration_P5_stage2_adoption_gate_20260527.md)

---

## §A — 層 A — DB 到達待ち

### 2026-05-28 プローブ

- `w1_ready`: **false**

| #   | 条件                    | 状態 |
| --- | ----------------------- | ---- |
| 3   | P5 本番 4 週 FNR < 5%   | ⏳   |
| 8   | P17 Stage 5 統計 1 週   | ⏳   |
| 9   | Gate 4 層 A **連続4週** | ⏳   |

---

## 通過判定結果（未記入）

| 項目        | 値                                                                                                              |
| ----------- | --------------------------------------------------------------------------------------------------------------- |
| 判定結果    | **保留**                                                                                                        |
| G4-P5-D1-R1 | **延期** — forward 4 週 PASS 後                                                                                 |
| Gate 正式   | **2026-05-28 延期可決** — [pending closure](./doctrine_integration_pending_closure_council_minutes_20260528.md) |

## 合議前タスク

1. [x] P5 Stage 2 / adoption gate / B+-5
2. [x] P14 waiver / P17 stats deferral
3. [x] P4 Hard 層 B 判定 + データ待ち方針
4. [ ] forward 到達後: 層 A **連続4週** + P17 Stage 5 統計 + G4-P5-D1-R1
5. [ ] 本下書きを `doctrine_integration_gate4_<判定日>.md` にコピー

## 参照

- [formal prep 20260527](./doctrine_integration_gate4_formal_prep_20260527.md)
- [rehearsal](./doctrine_integration_gate4_rehearsal_20260527.md)
