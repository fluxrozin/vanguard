# Doctrine Integration P14 — 着手判定（層 B 準備）— 2026-05-27

## 概要

Plan §5.14 / runbook §14 の **着手前チェック** を実施し、P14 Plackett-Luce Portfolio 移植を **層 B まで完了**した。計算時間制約は **per-race MC キャッシュ**（`PlackettLuceMcCache`）導入後 **PASS**（0.91×）。本番 `joint_distribution_mode="plackett_luce"` 採用は EV 改善・Gate 4 合議が別途必要。

## 着手前確認（runbook §14.2）

| 項目                                               | 確認結果                                                                                      |
| -------------------------------------------------- | --------------------------------------------------------------------------------------------- |
| `prediction_service._sample_plackett_luce_ranking` | ✅ 抽出済 — [extract](./doctrine_integration_P14_plackett_luce_extract_20260527.md)           |
| `portfolio_simulator` の `joint_distribution_mode` | ✅ 実装済 — [PL connect](./doctrine_integration_P14_portfolio_pl_connect_20260527.md)         |
| 計算時間 ≤ 現行 × 1.3                              | ✅ **PASS**（0.91×）— [benchmark](./doctrine_integration_P14_pl_shadow_benchmark_20260527.md) |

## 着手判定

| 判定               | 内容                                                                                                                                                                                                                                 |
| ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **層 B 完了**      | 抽出 + Portfolio 接続 + MC キャッシュ + ベンチ PASS                                                                                                                                                                                  |
| **本番 Shadow GO** | **不可** — **案 A waiver 可決**（`independent` 既定維持・PL 本番切替禁止）— [minutes](./doctrine_integration_gate4_p14_council_minutes_20260527.md) / [weekly EV replay](./doctrine_integration_P14_pl_weekly_ev_replay_20260527.md) |
| checklist §2 P14   | 時間制約 [x]・EV evidence [x] + waiver [x]・本番 Shadow 着手判定 [ ]（PL 切替不可）                                                                                                                                                  |

## 参照

- [gate4 rehearsal skeleton](./doctrine_integration_gate4_rehearsal_20260527.md)
- Plan §5.14.1–§5.14.2
