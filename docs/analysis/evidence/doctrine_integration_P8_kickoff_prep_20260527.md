# Doctrine Integration P8 — 着手準備（層 B）— 2026-05-27

## 概要

Gate 3 正式のブロッカーである **P8 暗黙知 10 特徴量**について、runbook §8 の着手前確認を完了し、**Phase 8.A（i–ii）・8.B（v–vii）・8.C（viii–x）・8.D（ix）** の層 B 実装を完了した。

## 着手前確認（runbook §8.2）

| 項目                                                | 状態              |
| --------------------------------------------------- | ----------------- |
| 調教タイム系 iii・iv は凍結（§10 #6）               | ✅ 合意済         |
| `feature-selection-protocol.md` §6 ablation 要件    | ✅ 確認           |
| 9 種 Layer1 可・`odds_flow_signed` は Decision のみ | ✅ Plan §5.8 照合 |

## 完了（2026-05-27 層 B バッチ）

| Phase    | 特徴量                    | 状態 | 証跡                                                                                   |
| -------- | ------------------------- | ---- | -------------------------------------------------------------------------------------- |
| 8.A i    | `body_weight_z_3runs`     | ✅   | [evidence](./doctrine_integration_P8_body_weight_z_3runs_20260527.md)                  |
| 8.A ii   | `jockey_change_direction` | ✅   | [evidence](./doctrine_integration_P8_jockey_change_direction_20260527.md)              |
| 8.B v    | `distance_change_signed`  | ✅   | [evidence](./doctrine_integration_P8_distance_change_signed_20260527.md)               |
| 8.B vi   | `style_consistency`       | ✅   | [evidence](./doctrine_integration_P8_style_consistency_20260527.md)（低 SHAP 寄与）    |
| 8.B vii  | `rest_pattern`            | ✅   | [evidence](./doctrine_integration_P8_rest_pattern_20260527.md)（`interval_days` 冗長） |
| 8.C viii | `prev_time_delta`         | ✅   | [evidence](./doctrine_integration_P8_prev_time_delta_20260527.md)（gain 13/57）        |
| 8.C x    | `form_peak_index`         | ✅   | [evidence](./doctrine_integration_P8_form_peak_index_20260527.md)（SHAP 17/57）        |
| 8.D ix   | `odds_flow_signed`        | ✅   | [evidence](./doctrine_integration_P8_odds_flow_signed_20260527.md)（Decision のみ）    |

## 未完了

| Phase | 内容                                                              |
| ----- | ----------------------------------------------------------------- |
| Gate  | **P8 着手判定合議** — P3 Prod GO **充足済**・層 B 10 特徴量完走済 |

## 参照

- Plan §5.8 / runbook §8
- [gate3 rehearsal](./doctrine_integration_gate3_rehearsal_20260527.md)
- [checklist §2](../../history/plans/doctrine-integration/doctrine-integration-checklist.md)
