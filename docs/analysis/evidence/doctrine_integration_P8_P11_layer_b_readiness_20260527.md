# Doctrine Integration P8 / P11 — 層 B readiness — 2026-05-27（P3 Prod GO 追補）

## 概要

Plan §5.8 / §5.11 の **本番着手判定** は P3 Prod GO が前提であった。**2026-05-27 P3 Prod GO 可決**（G2-P3-4）により P8 / P11 **着手判定合議**を実施可能である。本証跡は層 B で完了可能な実装・検証を記録する。

## P5 — Decision 層段階配線（本番着手判定）

| 項目                     | 状態           | 根拠                                                                                                      |
| ------------------------ | -------------- | --------------------------------------------------------------------------------------------------------- |
| Phase 5.A–5.C 層 B       | **完了**       | [stage2 sweep](./doctrine_integration_P5_stage2_shadow_sweep_20260527.md)                                 |
| FNR Shadow               | **PASS**       | [FNR layer B](./doctrine_integration_P5_fnr_shadow_layer_b_20260527.md)                                   |
| **本番着手判定（§5.5）** | **可決済**     | [HAND-P5-1](./doctrine_integration_P5_P8_P11_handover_council_minutes_20260528.md)                        |
| Phase 5.D 第一合議       | **D1 延期**    | [stage3 minutes](./doctrine_integration_P5_stage3_council_minutes_20260528.md) — thr 0.05 / v0_2 予定固定 |
| threshold>0 本番         | **D1-R1 待ち** | 層 A 4 週 PASS 後                                                                                         |

## P8 — 暗黙知 10 特徴量

| 項目                      | 状態       | 根拠                                                                                           |
| ------------------------- | ---------- | ---------------------------------------------------------------------------------------------- |
| Phase 8.A–D 層 B 実装     | **完了**   | [kickoff prep](./doctrine_integration_P8_kickoff_prep_20260527.md)                             |
| SHAP Gate 3 レビュー      | **PASS**   | [SHAP review](./doctrine_integration_P8_shap_gate3_review_20260527.md)                         |
| Phase 8.D Decision 配線   | **完了**   | [8.D](./doctrine_integration_P8_odds_flow_signed_20260527.md)                                  |
| 調教タイム系 iii・iv 凍結 | **遵守**   | 未着手                                                                                         |
| **本番着手判定（§5.8）**  | **可決済** | [minutes](./doctrine_integration_P5_P8_P11_handover_council_minutes_20260528.md)（2026-05-28） |

## P11 — Pre-Off DecisionInputContract

| 項目                           | 状態       | 根拠                                                                                           |
| ------------------------------ | ---------- | ---------------------------------------------------------------------------------------------- |
| skeleton（契約 + 列定数）      | **完了**   | [skeleton](./doctrine_integration_P11_pre_off_skeleton_20260527.md)                            |
| dataset + scorer 配線          | **完了**   | [connect](./doctrine_integration_P11_pre_off_connect_20260527.md)                              |
| 寄与上限 0.20 + 単一ソース規律 | **PASS**   | 単体テスト 9 passed                                                                            |
| `decision_train` v0_2_pre_off  | **完了**   | [pre_off batch](./doctrine_integration_P5_oof_pre_off_batch_20260527.md)                       |
| P5 Phase 5.B Brier 同等        | **PASS**   | pre_off feature_set — Brier delta 0.0                                                          |
| **本番着手判定（§5.11）**      | **可決済** | [minutes](./doctrine_integration_P5_P8_P11_handover_council_minutes_20260528.md)（2026-05-28） |

## ブロッカー（更新 2026-05-27）

| 項目             | 状態                                                                  |
| ---------------- | --------------------------------------------------------------------- |
| P3 Prod GO       | **可決済** — [prod go](./doctrine_integration_P3_prod_go_20260527.md) |
| 層 A forward w23 | DB 0 行（2026-05-27 プローブ）                                        |
| threshold>0 本番 | **Phase 5.D 延期** — Gate 4 前別合議                                  |

## 次アクション（2026-05-28 更新）

1. ~~P8 / P11 **着手判定合議**~~ — **可決済** — [minutes](./doctrine_integration_P5_P8_P11_handover_council_minutes_20260528.md)
2. ~~P5 **本番着手判定合議**~~ — **可決済** — 同上（threshold>0 は Phase 5.D 延期）
3. `uv run task analysis:probe-doctrine-forward-weeks` で w23 到達確認（Gate 3 正式用）
4. **Phase 5.D 第一合議** — **2026-05-28 実施** — [stage3 minutes](./doctrine_integration_P5_stage3_council_minutes_20260528.md)（D1 延期・D1-R1 は層 A 4 週後）
5. **P4 Hard Optuna** — 層 B 前倒し可（[gate4 formal prep](./doctrine_integration_gate4_formal_prep_20260527.md)）

## 参照

- [checklist §2](../../history/plans/doctrine-integration/doctrine-integration-checklist.md)
- [gate3 formal prep](./doctrine_integration_gate3_formal_prep_20260527.md)
- [P3 prod go](./doctrine_integration_P3_prod_go_20260527.md)
