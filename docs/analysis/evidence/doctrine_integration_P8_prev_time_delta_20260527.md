# Doctrine Integration P8 — Phase 8.C viii prev_time_delta — 2026-05-27

## 概要

Plan §5.8 Phase 8.C（特徴量 viii）として、前走勝ち馬との時計差 `prev_time_delta` を実装し、Layer1 単独 WF スモークを完走した。

## 実装

| 項目   | 内容                                                    |
| ------ | ------------------------------------------------------- |
| 特徴量 | `build_prev_time_delta_frame` + `merge_prev_time_delta` |
| 信号   | `prev_time_behind_winner_sec`（prev_rank=1）            |
| 配線   | `include_prev_time_delta` フラグ                        |

## 実行

```bash
uv run task analysis:p8-prev-time-delta-smoke
```

TOML: `configs/backtest/layer1_pure_P8_prev_time_delta_only_20260527.toml`  
run_dir: `artifacts/backtest/layer1_pure_P8_prev_time_delta_only_smoke_P8_prev_time_delta_20260527/20260527-220707`

## 結果（研究スモーク）

| 指標                        | 値                             |
| --------------------------- | ------------------------------ |
| `decision`                  | FAIL（ROI/DD ゲート — 想定内） |
| `mean_logloss_calibrated`   | 0.2365                         |
| gain rank `prev_time_delta` | **13 / 57**                    |
| SHAP rank `prev_time_delta` | 29 / 57（top-25 外）           |
| perm rank `prev_time_delta` | 8 / 57                         |
| `n_features`                | 57                             |

## 解釈

- gain では中位（13位）だが SHAP は top-25 外。`prev_last_3f` / `prev_speed_nishida` との情報重複が疑われる。
- Decision 層 v0.2 列としては `decision_contract.py` に既登録済み。Layer1 同時投入は Gate 3 で要検討。

## 参照

- [Phase 8.B vii rest_pattern](./doctrine_integration_P8_rest_pattern_20260527.md)
- [Phase 8.C x form_peak_index](./doctrine_integration_P8_form_peak_index_20260527.md)
