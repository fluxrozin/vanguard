# Doctrine Integration P8 — Phase 8.A ii jockey_change_direction — 2026-05-27

## 概要

Plan §5.8 Phase 8.A（特徴量 ii）として、騎手変更方向 `jockey_change_direction` を実装し、Layer1 単独 WF スモークを完走した。

## 実装

| 項目    | 内容                                                                                |
| ------- | ----------------------------------------------------------------------------------- |
| 特徴量  | `implicit_knowledge_features.merge_jockey_change_direction`（同一騎手=0、勝率差=±） |
| DB 結合 | `include_jockey_change_direction` + 既存 `prev_jockey_cd`（前走 merge）             |
| 配線    | `data_loader` / `features` / `profitability_runner` / `model`                       |

## 実行

```bash
uv run task analysis:p8-jockey-change-direction-smoke
```

TOML: `configs/backtest/layer1_pure_P8_jockey_change_direction_only_20260527.toml`  
run_dir: `artifacts/backtest/layer1_pure_P8_jockey_change_direction_only_smoke_P8_jockey_change_direction_20260527/20260527-211001`

## 結果（研究スモーク）

| 指標                                    | 値                             |
| --------------------------------------- | ------------------------------ |
| `decision`                              | FAIL（ROI/DD ゲート — 想定内） |
| `mean_logloss_calibrated`               | 0.2363                         |
| SHAP abs rank `jockey_change_direction` | **19 / top-25 内**             |
| `n_features`                            | 57                             |

## 解釈

- 前走 merge 済み `prev_jockey_cd` を再利用し、`jockey_year_win_rate` lookup で方向を符号化した。
- SHAP 寄与は top-25 内だが、単独 ablation の採否ゲート（ROI/DD）には未達。

## 参照

- [Phase 8.A i body_weight_z_3runs](./doctrine_integration_P8_body_weight_z_3runs_20260527.md)
- `tests/unit/analysis/test_implicit_knowledge_features.py`
