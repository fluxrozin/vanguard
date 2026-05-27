# Doctrine Integration P14 — 着手判定（層 B 準備）— 2026-05-27

## 概要

Plan §5.14 / runbook §14 の **着手前チェック** を実施し、P14 Plackett-Luce Portfolio 移植の可否を記録した。実装は未着手（checklist §1 P14 ⚪）。

## 着手前確認（runbook §14.2）

| 項目                                               | 確認結果                                      |
| -------------------------------------------------- | --------------------------------------------- |
| `prediction_service._sample_plackett_luce_ranking` | ✅ 存在（`prediction_service.py` L3325 付近） |
| `portfolio_simulator` の `joint_distribution_mode` | ❌ **未実装**（独立近似のみ）                 |
| 既存 API PL サンプラ                               | 単体レース推論で利用中                        |

## 着手判定

| 判定                         | 内容                                                                               |
| ---------------------------- | ---------------------------------------------------------------------------------- |
| **条件付き GO（層 B 準備）** | Phase 1: `plackett_luce.py` 抽出 + API import 差し替えは **forward 不要** で着手可 |
| **本番 Shadow GO**           | Gate 4 前提・P5 Stage 2 以降。計算時間 ≤ 現行×1.3 の WFwd 必須                     |
| checklist §2 P14 着手判定    | **未** — 抽出 PR マージ後に [x]                                                    |

## 推奨 Phase 1（次 PR）

1. `src/vanguard/analysis/plackett_luce.py` — `_sample_plackett_luce_ranking` を純粋関数化
2. `tests/unit/analysis/test_plackett_luce.py`
3. `prediction_service` を新モジュール import に置換（挙動不変）

## ブロッカー

- Portfolio 側 EV 計算への PL 統合は工数大・Gate 4 直前が Plan 上のウィンドウ
- 計算時間制約未計測

## 参照

- [gate4 rehearsal skeleton](./doctrine_integration_gate4_rehearsal_20260527.md)
- Plan §5.14.1–§5.14.2
