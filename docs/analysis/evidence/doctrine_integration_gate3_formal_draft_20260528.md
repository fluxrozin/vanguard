# Doctrine Integration Gate 3 正式判定 — 下書き — 2026-05-28

## 概要

checklist §3.3 の Gate 3 通過条件について、**§B（層 B 完了）** と **§A（層 A forward 待ち）** を分離する。正式判定時は `doctrine_integration_gate3_<判定日>.md` にコピーする。

**加速トラック**: 層 A **連続2週**（Gate 3 正式）。

---

## §B — 層 B — PASS

| #    | 条件                    | 状態 | 根拠                                                                                                                                   |
| ---- | ----------------------- | ---- | -------------------------------------------------------------------------------------------------------------------------------------- |
| 1–4  | P8 Phase A–D            | ✅   | [SHAP review](./doctrine_integration_P8_shap_gate3_review_20260527.md) / [8.D](./doctrine_integration_P8_odds_flow_signed_20260527.md) |
| 5–8  | P9 race-meta / READ     | ✅   | [Phase 2](./doctrine_integration_P9_phase2_20260527.md) / READ waiver                                                                  |
| 9–10 | P5 OOF / pre_off        | ✅   | [OOF batch](./doctrine_integration_P5_oof_full_batch_20260527.md)                                                                      |
| 11   | P5 FNR < 5%（thr≤0.10） | ✅   | [FNR v0_2](./doctrine_integration_P5_fnr_v0_2_20260527.md) — [再集計](./doctrine_integration_P5_layer_b_plus_reaggregate_20260528.md)  |
| 12   | P11 Pre-Off             | ✅   | [connect](./doctrine_integration_P11_pre_off_connect_20260527.md)                                                                      |
| 13   | 調教タイム iii・iv 凍結 | ✅   | [P8 prep](./doctrine_integration_P8_kickoff_prep_20260527.md)                                                                          |
| 14   | P17 Stage 2             | ✅   | PR #4 マージ済                                                                                                                         |
| 16   | P8/P11 着手判定         | ✅   | [handover minutes](./doctrine_integration_P5_P8_P11_handover_council_minutes_20260528.md)                                              |

**層 B+**: [B+-5 再集計](./doctrine_integration_P5_layer_b_plus_reaggregate_20260528.md)

---

## §A — 層 A — DB 到達待ち

### 2026-05-28 プローブ

- `w1_ready`: **false** — `forward_week_probe_latest.json`（07:55 UTC）

| #   | 条件                | 状態 |
| --- | ------------------- | ---- |
| 15  | Gate 3 層 A 連続2週 | ⏳   |

---

## 通過判定結果（未記入）

| 項目      | 値                                                                                                              |
| --------- | --------------------------------------------------------------------------------------------------------------- |
| 判定結果  | **保留**                                                                                                        |
| Gate 正式 | **2026-05-28 延期可決** — [pending closure](./doctrine_integration_pending_closure_council_minutes_20260528.md) |

## 合議前タスク

1. [x] Gate 3 rehearsal 層 B PASS — [rehearsal](./doctrine_integration_gate3_rehearsal_20260527.md)
2. [x] P5 B+-5 再集計
3. [ ] forward 到達後: 層 A W1–W2 + Gate 3 合議
4. [ ] 本下書きを `doctrine_integration_gate3_<判定日>.md` にコピー

## 参照

- [formal prep 20260527](./doctrine_integration_gate3_formal_prep_20260527.md)
- [checklist §3.3](../../history/plans/doctrine-integration/doctrine-integration-checklist.md)
