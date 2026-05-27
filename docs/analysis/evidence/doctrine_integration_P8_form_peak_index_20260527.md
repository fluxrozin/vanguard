# Doctrine Integration P8 — Phase 8.C x form_peak_index — 2026-05-27

## 概要

Plan §5.8 Phase 8.C（特徴量 x）として、直近5走ベスト走破時計に対する最新走の相対強度 `form_peak_index` を実装し、Layer1 単独 WF スモークを完走した。

## 実装

| 項目   | 内容                                                                       |
| ------ | -------------------------------------------------------------------------- |
| 特徴量 | `build_form_peak_index_stats` + `merge_form_peak_index`                    |
| 信号   | `prev_speed_nishida`（latest / max last 5、欠損時は `prev_time_sec` 逆数） |
| 配線   | `include_form_peak_index` フラグ                                           |

## 実行

```bash
uv run task analysis:p8-form-peak-index-smoke
```

TOML: `configs/backtest/layer1_pure_P8_form_peak_index_only_20260527.toml`  
run_dir: `artifacts/backtest/layer1_pure_P8_form_peak_index_only_smoke_P8_form_peak_index_20260527/20260527-220707`

## 結果（研究スモーク）

| 指標                        | 値                             |
| --------------------------- | ------------------------------ |
| `decision`                  | FAIL（ROI/DD ゲート — 想定内） |
| `mean_logloss_calibrated`   | 0.2365                         |
| gain rank `form_peak_index` | 36 / 57                        |
| SHAP rank `form_peak_index` | **17 / 57**（top-25 内）       |
| perm rank `form_peak_index` | 32 / 57                        |
| `n_features`                | 57                             |

## 解釈

- SHAP 17位と中程度の寄与。`prev_speed_nishida` / トレンド列との重複は fold により gain 12–34 とばらつき。
- Decision 層 v0.2 候補としては SHAP 根拠あり。Layer1 母艦同時投入は ablation 後に判断。

## 参照

- [Phase 8.C viii prev_time_delta](./doctrine_integration_P8_prev_time_delta_20260527.md)
