# Doctrine Integration P10 — counts-only Layer1 採用案 — 2026-05-27

## 概要

Gate 2 部分合議 **案 B 可決**（[minutes](./doctrine_integration_gate2_p10_council_minutes_20260527.md)）に基づき、Layer1 学習列への **採用方針**を固定する。本書は実装 PR 前の**採用案メモ**（正本）である。

## 合議決定の要約

| 項目              | 方針                                                                                             |
| ----------------- | ------------------------------------------------------------------------------------------------ |
| Layer1 に載せる   | `loss_pace_count_3runs`・`loss_position_count_3runs`・`loss_trouble_count_3runs` の **3 列のみ** |
| Layer1 に載せない | `prev_loss_*` one-hot **6 列**（符号付き SHAP がすべてプラス — 思想と不一致）                    |
| コード温存        | `loss_reason_taxonomy`・one-hot 生成・Decision READ 用（Plan §5.10.4）は **削除しない**          |
| Gate 2 #8         | **部分充足**（pace/position counts の SHAP がマイナス）                                          |
| フォロー          | `loss_trouble_count_3runs` 符号は **Gate 3** で再 ablation                                       |

## 根拠（層 B スモーク）

正本: [P10 ablation batch](./doctrine_integration_P10_prev_loss_ablation_batch_20260527.md)

| 列                          | SHAP 符号付き       | Layer1                      |
| --------------------------- | ------------------- | --------------------------- |
| one-hot 6 値                | すべて **+**        | **除外**                    |
| `loss_pace_count_3runs`     | **-0.015**          | **採用**                    |
| `loss_position_count_3runs` | **-0.004**          | **採用**                    |
| `loss_trouble_count_3runs`  | **+0.0002**（極小） | **採用**（Gate 3 で再確認） |

`mean_logloss_calibrated` は counts run **0.2359** で one-hot 単列より僅かに良い（ROI/DD ゲートは別問題）。

## 参照 TOML（研究スモーク正本）

| 用途                 | パス                                                                                    |
| -------------------- | --------------------------------------------------------------------------------------- |
| counts のみ ablation | `configs/backtest/layer1_pure_P10_prev_loss_counts_only_20260527.toml`                  |
| スモーク run         | `artifacts/backtest/.../layer1_pure_P10_prev_loss_counts_only_smoke_*/20260527-183520/` |
| taskipy              | `uv run task analysis:p10-prev-loss-counts-smoke`                                       |

## 実装 PR で変更する対象（チェックリスト）

| #   | 対象                                             | 変更内容                                                                                |
| --- | ------------------------------------------------ | --------------------------------------------------------------------------------------- |
| 1   | 母艦 `layer1_pure` 参照 TOML                     | `include_prev_loss_block=true`・one-hot 6 列 **false**・`include_prev_loss_counts=true` |
| 2   | `profitability_runner` / `ModelConfig` 既定      | 合議方針に合わせる（未指定 TOML の挙動）                                                |
| 3   | `data_loader` `[run].include_prev_loss_features` | true のとき counts 付与・one-hot は model フラグで制御（現状維持可）                    |
| 4   | runbook §10.3                                    | 「Layer1 採用列 = counts 3 のみ」を明記                                                 |
| 5   | 単体テスト                                       | 既存 PASS を維持（`test_prev_loss_features`・`test_loss_reason`）                       |

**禁止**: one-hot を Layer1 ホワイトリストに **既定で**戻すこと（再導入は再合議 + 1 列 ablation + SHAP マイナス必須）。

## PR 完了の完了条件

- [x] 母艦 TOML 更新 + `uv run task quality:backend` PASS（H54 `20260515` に counts-only フラグ反映済み）
- [x] counts のみで Layer1 スモーク 1 本再実行（H54 smoke — logloss 0.2359 回帰確認）
- [x] checklist §4.17e「母艦 TOML PR」に [x]
- [ ] 本番 prod 学習パイプラインへの反映は **Gate 2 正式通過後**

## 期限

合議議事録どおり **2026-06-10** 目安（実装 PR）。

## 母艦 H54 + P10 counts Layer1 スモーク（2026-05-27）

`layer1_pure_lane_reference_*20260515.toml`（P10 counts-only フラグ込み）での回帰確認。

| 指標                       | 値                                                                                          |
| -------------------------- | ------------------------------------------------------------------------------------------- |
| task                       | `uv run task analysis:a2-h54-layer1-smoke`                                                  |
| `mean_logloss_calibrated`  | **0.2359**                                                                                  |
| `n_features`               | **59**（基線 57 + counts 3）                                                                |
| `decision`                 | **FAIL**（ROI ゲート — 研究スモーク想定）                                                   |
| ROI proxy（best scenario） | **0.7323**                                                                                  |
| run_dir                    | `artifacts/backtest/.../smoke_h54_blend_w0153125_calib_platt_xgb_20260515/20260527-191914/` |

counts-only ablation（0.2359）と **同一 logloss** — 母艦 TOML への counts 3 列付与は数値回帰上問題なし。

## 参照

- [Gate 2 P10 pack](./doctrine_integration_gate2_p10_council_pack_20260527.md)
- [P10 merge_go](./doctrine_integration_P10_merge_go_20260525.md)
- [trouble Gate 3 再確認](./doctrine_integration_P10_trouble_count_gate3_20260527.md)
- [checklist §4.17e](../../history/plans/doctrine-integration/doctrine-integration-checklist.md)
