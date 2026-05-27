# Doctrine Integration P8 — Phase 8.A body_weight_z_3runs — 2026-05-27

## 概要

Plan §5.8 Phase 8.A（特徴量 i）として、直近3走馬体重 z-score 列 `body_weight_z_3runs` を実装し、Layer1 単独 WF スモークを完走した。

## 実装

| 層           | ファイル                                                                |
| ------------ | ----------------------------------------------------------------------- |
| 特徴量計算   | `src/vanguard/analysis/implicit_knowledge_features.py`                  |
| DB 結合      | `data_loader.build_backtest_dataframe(include_body_weight_z_3runs=...)` |
| 特徴量リスト | `features.get_feature_columns(include_body_weight_z_3runs=...)`         |
| WF           | `model.run_walk_forward` / `profitability_runner.RunConfig`             |
| 単体         | `tests/unit/analysis/test_implicit_knowledge_features.py`               |

## 実行

```bash
uv run task analysis:p8-body-weight-z-3runs-smoke
```

TOML: `configs/backtest/layer1_pure_P8_body_weight_z_3runs_only_20260527.toml`  
run_dir: `artifacts/backtest/layer1_pure_P8_body_weight_z_3runs_only_smoke_P8_body_weight_z_3runs_20260527/20260527-203401`

## 結果

| 指標                            | 値                                     |
| ------------------------------- | -------------------------------------- |
| WF 5-fold 完了                  | ✅ mean_logloss_calibrated ≈ 0.2362    |
| n_features（静的）              | 57                                     |
| profitability decision          | FAIL（ROI 採用ゲート・スモーク想定内） |
| SHAP rank `body_weight_z_3runs` | 19 / top-25 内                         |

## 解釈

- パイプライン配線（前走ロード → stats → merge → Layer1 学習）は健全である。
- Gate 3 正式の **P8 Phase A–D 全完了** は未達（残り 9 特徴量・ablation・Decision 列は別 Phase）。

## 未完了

- [ ] P8 Phase B–D（v・vi・vii 等）
- [ ] P3 Prod GO 後の着手判定 [x]（checklist §2）
- [ ] `odds_flow_signed` Decision 列（Phase D）

## 参照

- [kickoff prep](./doctrine_integration_P8_kickoff_prep_20260527.md)
- [gate3 rehearsal](./doctrine_integration_gate3_rehearsal_20260527.md)
