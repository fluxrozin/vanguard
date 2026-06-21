# EXP-CAL-01 — 校正 shadow ablation — クローズ — 2026-06-20

- generated_at: `2026-06-20T09:58:53.167208+00:00`
- 設計: [`exp_cal01_calibration_lane_design_20260620.md`](../plans/exp_cal01_calibration_lane_design_20260620.md)

## 要点

- **目的**: deploy 専用校正を shadow BT に載せたとき、ECE と標準スロット ROI が許容内か確認する。
- **結論**: **reject_roi_degradation**
- **本番 TOML 変更**: **なし**

## 1. 対照実験

| 腕             | OOF                                                                                                                   |        ROI |     購入率 |            ECE(pt) |
| -------------- | --------------------------------------------------------------------------------------------------------------------- | ---------: | ---------: | -----------------: |
| baseline (v2c) | `artifacts/baseline_phase_t/t5_ft_pure_ext_a_snapshot_ablation_baseline_top2_calibrated_v2c/oof_predictions_full.csv` | **234.8%** |  **6.31%** |  5.648968324260404 |
| +deploy_cal    | `artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_calibrated_v3_for_audit.csv`                            |  **73.7%** | **18.73%** | 0.5605005588545805 |

## 2. 判定

| 指標     | 値                         | 基準                          |
| -------- | -------------------------- | ----------------------------- |
| ROI 差分 | **-161.1pp**               | ±5.0pp 以内                   |
| ECE 改善 | 5.088467765405824 pt       | ≥1pt 改善 · deploy ECE <2.5pt |
| 推奨     | **reject_roi_degradation** | 層 A Gate 非代替              |

JSON 正本: `artifacts/monitoring/stage1_cal01_shadow_ablation/exp_cal01_shadow_ablation_20260620.json`
