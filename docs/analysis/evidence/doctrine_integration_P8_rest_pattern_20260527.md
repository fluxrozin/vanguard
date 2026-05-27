# Doctrine Integration P8 — Phase 8.B vii rest_pattern — 2026-05-27

## 概要

Plan §5.8 Phase 8.B（特徴量 vii）として、休養パターン `rest_pattern`（`interval_days` の 4 段階カテゴリ 0-3）を実装し、Layer1 単独 WF スモークを完走した。

## 実装

| 項目   | 内容                                             |
| ------ | ------------------------------------------------ |
| 特徴量 | `categorize_rest_pattern` + `merge_rest_pattern` |
| 閾値   | ≤21→0, 22-56→1, 57-168→2, >168→3                 |
| 配線   | `include_rest_pattern` フラグ                    |

## 実行

```bash
uv run task analysis:p8-rest-pattern-smoke
```

TOML: `configs/backtest/layer1_pure_P8_rest_pattern_only_20260527.toml`  
run_dir: `artifacts/backtest/layer1_pure_P8_rest_pattern_only_smoke_P8_rest_pattern_20260527/20260527-214343`

## 結果（研究スモーク）

| 指標                      | 値                                                     |
| ------------------------- | ------------------------------------------------------ |
| `decision`                | FAIL（ROI/DD ゲート — 想定内）                         |
| `mean_logloss_calibrated` | 0.2362                                                 |
| gain rank `rest_pattern`  | **52 / 57**（`interval_days` と冗長 — SHAP top-25 外） |
| `n_features`              | 57                                                     |

## 解釈

- `interval_days`（SHAP rank 2）と情報が重複し、`rest_pattern` 単独の寄与は極小。
- カテゴリ化は Decision 層または ablation 時の解釈補助として温存。Layer1 同時投入は Gate 3 で要検討。

## 参照

- [Phase 8.B vi style_consistency](./doctrine_integration_P8_style_consistency_20260527.md)
