# Doctrine Integration P8 / P11 — 層 B readiness — 2026-05-27（P3 Prod GO 追補）

## 概要

Plan §5.8 / §5.11 の **本番着手判定** は P3 Prod GO が前提であった。**2026-05-27 P3 Prod GO 可決**（G2-P3-4）により P8 / P11 **着手判定合議**を実施可能である。本証跡は層 B で完了可能な実装・検証を記録する。

## P8 — 暗黙知 10 特徴量

| 項目                      | 状態         | 根拠                                                                   |
| ------------------------- | ------------ | ---------------------------------------------------------------------- |
| Phase 8.A–D 層 B 実装     | **完了**     | [kickoff prep](./doctrine_integration_P8_kickoff_prep_20260527.md)     |
| SHAP Gate 3 レビュー      | **PASS**     | [SHAP review](./doctrine_integration_P8_shap_gate3_review_20260527.md) |
| Phase 8.D Decision 配線   | **完了**     | [8.D](./doctrine_integration_P8_odds_flow_signed_20260527.md)          |
| 調教タイム系 iii・iv 凍結 | **遵守**     | 未着手                                                                 |
| **本番着手判定（§5.8）**  | **合議待ち** | P3 Prod GO **充足済** — 層 B 10 特徴量 + banned 列 + SHAP 完走済       |

## P11 — Pre-Off DecisionInputContract

| 項目                           | 状態         | 根拠                                                                     |
| ------------------------------ | ------------ | ------------------------------------------------------------------------ |
| skeleton（契約 + 列定数）      | **完了**     | [skeleton](./doctrine_integration_P11_pre_off_skeleton_20260527.md)      |
| dataset + scorer 配線          | **完了**     | [connect](./doctrine_integration_P11_pre_off_connect_20260527.md)        |
| 寄与上限 0.20 + 単一ソース規律 | **PASS**     | 単体テスト 9 passed                                                      |
| `decision_train` v0_2_pre_off  | **完了**     | [pre_off batch](./doctrine_integration_P5_oof_pre_off_batch_20260527.md) |
| P5 Phase 5.B Brier 同等        | **PASS**     | pre_off feature_set — Brier delta 0.0                                    |
| **本番着手判定（§5.11）**      | **合議待ち** | P3 Prod GO **充足済** + P5 Phase 5.B **済** — 層 B 要件充足               |

## ブロッカー（更新 2026-05-27）

| 項目             | 状態                                                                 |
| ---------------- | -------------------------------------------------------------------- |
| P3 Prod GO       | **可決済** — [prod go](./doctrine_integration_P3_prod_go_20260527.md) |
| 層 A forward w23 | DB 0 行（2026-05-27 プローブ）                                       |
| threshold>0 本番 | P5 / P8 / P11 **着手判定合議**待ち（P3 前提は充足）                  |

## 次アクション

1. P8 / P11 **着手判定合議** → checklist §2 で `[x]` 化
2. `uv run task analysis:probe-doctrine-forward-weeks` で w23 到達確認（Gate 3 正式用）
3. P5 本番 threshold>0 は **P5 別合議**（Gate 3 正式前提）

## 参照

- [checklist §2](../../../work/plan/doctrine-integration-checklist.md)
- [gate3 formal prep](./doctrine_integration_gate3_formal_prep_20260527.md)
- [P3 prod go](./doctrine_integration_P3_prod_go_20260527.md)
