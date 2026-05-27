# Doctrine Integration P8 — 着手準備（層 B）— 2026-05-27

## 概要

Gate 3 正式のブロッカーである **P8 暗黙知 10 特徴量**について、runbook §8 の着手前確認を完了し、**Phase 8.A（i・ii）からの実装着手条件**を整理した。コードは未着手（checklist §1 P8 ⚪ 維持）。

## 着手前確認（runbook §8.2）

| 項目                                                | 状態              |
| --------------------------------------------------- | ----------------- |
| 調教タイム系 iii・iv は凍結（§10 #6）               | ✅ 合意済         |
| `feature-selection-protocol.md` §6 ablation 要件    | ✅ 確認           |
| 9 種 Layer1 可・`odds_flow_signed` は Decision のみ | ✅ Plan §5.8 照合 |

## 依存と層 B で進められる範囲

| 依存                     | 状態                    | 層 B で可能な作業                                         |
| ------------------------ | ----------------------- | --------------------------------------------------------- |
| P3 完了（v0.2 列）       | Merge GO 済・Prod GO 未 | `odds_flow_signed` 設計レビューのみ                       |
| 1 特徴量ずつ Layer1 追加 | 未着手                  | Phase 8.A: `body_weight_z_3runs` 実装 + 単体テスト + WFwd |

## 推奨着手順（forward 不要）

1. `tests/unit/analysis/test_features_body_weight_z_3runs.py`（新規）+ `features.py` 関数追加
2. WFwd 1 特徴量 ablation → `doctrine_integration_P8_body_weight_z_3runs_<date>.md`
3. Phase 8.B（v・vi・vii）へ同サイクル

## 着手判定

- [ ] **P8 着手判定**（checklist §2）— **P3 Prod GO 後**に [x] へ更新する（現状は準備完了のみ）
- Gate 3 正式: P8 Phase A–D 完了が必須のため、本準備だけでは Gate 3 不可

## 参照

- Plan §5.8 / runbook §8
- [gate3 rehearsal](./doctrine_integration_gate3_rehearsal_20260527.md)
