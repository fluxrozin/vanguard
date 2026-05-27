# Doctrine Integration P8 — Phase 8.B vi style_consistency — 2026-05-27

## 概要

Plan §5.8 Phase 8.B（特徴量 vi）として、脚質一貫性 `style_consistency`（直近3走 `prev_running_style_type` の std → `1 - std/1.5`）を実装し、Layer1 単独 WF スモークを完走した。

## 実装

| 項目   | 内容                                                        |
| ------ | ----------------------------------------------------------- |
| 特徴量 | `build_style_consistency_stats` + `merge_style_consistency` |
| 前提列 | `prev_running_style_type`（前走 merge 済み）                |
| 配線   | `include_style_consistency` フラグ                          |

## 実行

```bash
uv run task analysis:p8-style-consistency-smoke
```

TOML: `configs/backtest/layer1_pure_P8_style_consistency_only_20260527.toml`  
run_dir: `artifacts/backtest/layer1_pure_P8_style_consistency_only_smoke_P8_style_consistency_20260527/20260527-213615`

## 結果（研究スモーク）

| 指標                          | 値                             |
| ----------------------------- | ------------------------------ |
| `decision`                    | FAIL（ROI/DD ゲート — 想定内） |
| `mean_logloss_calibrated`     | 0.2365                         |
| gain rank `style_consistency` | **48 / 57**（SHAP top-25 外）  |
| `n_features`                  | 57                             |

## 解釈

- 脚質 ord の標準偏差から一貫性スコアを構築。寄与は低く、top-30 未満。
- Phase 8.B vi の「SHAP 方向整合」は Gate 3 前に再 ablation または符号付き SHAP 監視が必要。

## 参照

- [Phase 8.B v distance_change_signed](./doctrine_integration_P8_distance_change_signed_20260527.md)
