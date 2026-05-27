# Doctrine Integration P8 — Phase 8.B v distance_change_signed — 2026-05-27

## 概要

Plan §5.8 Phase 8.B（特徴量 v）として、距離変更符号 `distance_change_signed`（正=距離延長）を実装し、Layer1 単独 WF スモークを完走した。

## 実装

| 項目    | 内容                                                            |
| ------- | --------------------------------------------------------------- |
| 特徴量  | `merge_distance_change_signed`（現走 distance − 前走 distance） |
| DB 結合 | `include_distance_change_signed` + `build_prev_distance_frame`  |
| 配線    | `data_loader` / `features` / `profitability_runner` / `model`   |

## 実行

```bash
uv run task analysis:p8-distance-change-signed-smoke
```

TOML: `configs/backtest/layer1_pure_P8_distance_change_signed_only_20260527.toml`  
run_dir: `artifacts/backtest/layer1_pure_P8_distance_change_signed_only_smoke_P8_distance_change_signed_20260527/20260527-212642`

## 結果（研究スモーク）

| 指標                                   | 値                             |
| -------------------------------------- | ------------------------------ |
| `decision`                             | FAIL（ROI/DD ゲート — 想定内） |
| `mean_logloss_calibrated`              | 0.2362                         |
| SHAP abs rank `distance_change_signed` | **18 / top-25 内**             |
| `n_features`                           | 57                             |

## 解釈

- 前走距離 merge と現走 `distance` から符号付き差分を算出。SHAP 寄与は top-25 内。
- Phase 8.B v の SHAP 方向整合は Gate 3 合議で distance 延長/短縮の符号解釈と照合する。

## 参照

- [Phase 8.A ii jockey_change_direction](./doctrine_integration_P8_jockey_change_direction_20260527.md)
- `tests/unit/analysis/test_implicit_knowledge_features.py`
