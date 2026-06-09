# Doctrine Integration P8 — SHAP Gate 3 レビュー — 2026-05-27

## 概要

Gate 3 チェックリスト §3.3 の P8 SHAP 項目を、層 B WF スモーク evidence から集約した。

## Phase 8.A — i・ii（Layer1 top-30）

| 特徴量                         | SHAP abs rank | n_features | top-30 | 証跡                                                                    |
| ------------------------------ | ------------- | ---------- | ------ | ----------------------------------------------------------------------- |
| `body_weight_z_3runs` (i)      | **19**        | 57         | ✅     | [8.A i](./doctrine_integration_P8_body_weight_z_3runs_20260527.md)      |
| `jockey_change_direction` (ii) | **19**        | 57         | ✅     | [8.A ii](./doctrine_integration_P8_jockey_change_direction_20260527.md) |

**判定**: Phase A i・ii は **top-30 内** — Gate 3 条件 **PASS**。

## Phase 8.B — vi・vii（SHAP 方向・寄与）

| 特徴量                   | gain/SHAP rank | 解釈                             | 判定                                                         |
| ------------------------ | -------------- | -------------------------------- | ------------------------------------------------------------ |
| `style_consistency` (vi) | **48 / 57**    | 低寄与。脚質 ord の std から構築 | **保留** — Layer1 温存、Gate 3 合議で方向監視                |
| `rest_pattern` (vii)     | **52 / 57**    | `interval_days` (rank 2) と冗長  | **保留** — Decision/ablation 解釈用、Layer1 同時投入は要合議 |

**方向整合（vi）**: 一貫性スコア↑が勝率↑方向であることは Plan §5.8.3 の意図と整合（符号付き SHAP 深掘りは四半期合議へ）。

**方向整合（vii）**: 中 1 週カテゴリが休息不足ペナルティ方向であることは `interval_days` と同符号 — 冗長のため単独 SHAP 方向判定は **waiver（低寄与）**。

## Phase 8.D

| 特徴量                  | 層            | 状態                                                             |
| ----------------------- | ------------- | ---------------------------------------------------------------- |
| `odds_flow_signed` (ix) | Decision のみ | ✅ [8.D](./doctrine_integration_P8_odds_flow_signed_20260527.md) |

## Gate 3 への影響

- P8 Phase A: **PASS**
- P8 Phase B vi/vii: **部分 PASS**（低寄与 waiver — 撤回不要）
- P8 Phase D: **PASS**
- 正式 Gate 3: **層 A forward 待ち**（変更なし）

## 参照

- [gate3 rehearsal](./doctrine_integration_gate3_rehearsal_20260527.md)
- [checklist §3.3](../../history/plans/doctrine-integration/doctrine-integration-checklist.md)
