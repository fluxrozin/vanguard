# Phase T T6-proxy drift guard 再確認

- generated_at: `2026-06-08T17:58:11.620517+00:00`
- candidate: **`t5_ft_pure_ext_a_positive_residual_v2d_show_top3_cal_drift_guard_top2_calibrated_v2d`**
- prior: **`t5_ft_pure_ext_a_positive_residual_v2d_show_top3_top2_calibrated_v2c`**
- baseline: **`t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c`**
- drift guard ablation:
  [`phase_t_t5_v2d_calibration_drift_guard_ablation_20260609.md`](./phase_t_t5_v2d_calibration_drift_guard_ablation_20260609.md)

## 0. Verdict

| 項目                          | 結果                                            |
| ----------------------------- | ----------------------------------------------- |
| **recheck verdict**           | **drift_guard_proxy_not_improved_vs_show_top3** |
| **pipeline (proceed 正本)**   | **PASS**                                        |
| **proceed (proxy)**           | **True**                                        |
| **adoption_reference (参考)** | **NG**                                          |
| **drift guard standard ROI**  | **110.7%**                                      |
| **vs show/top3 delta**        | **-16.8pp**                                     |
| **vs EXT-A proxy delta**      | **+23.4pp**                                     |

## 1. show/top3 との月別比較 (standard · doctrine BT)

| 月      | drift guard | show/top3 |   delta |
| ------- | ----------: | --------: | ------: |
| 2024-03 |       96.2% |    132.9% | -36.7pp |
| 2024-04 |       74.8% |     96.9% | -22.1pp |
| 2024-05 |       79.5% |     46.8% | +32.6pp |
| 2024-06 |      134.7% |    156.0% | -21.3pp |
| 2024-07 |      185.5% |    257.3% | -71.8pp |

## 2. pipeline (proceed 正本)

| チェック      | 結果 |
| ------------- | ---- |
| proxy BT 完走 | True |
| 標準 破産なし | True |
| DSR ≥ 0.80    | True |
| PBO ≤ 0.50    | True |

## 3. 月別 (drift guard · standard)

| 月      |    ROI | 判定 |
| ------- | -----: | ---- |
| 2024-03 |  96.2% | PASS |
| 2024-04 |  74.8% | NG   |
| 2024-05 |  79.5% | NG   |
| 2024-06 | 134.7% | PASS |
| 2024-07 | 185.5% | PASS |

## 4. doctrine_reference

| preset       | 合計 ROI | 備考 |
| ------------ | -------: | ---- |
| standard     |   110.7% | 参考 |
| conservative |   105.3% | 参考 |

## 5. 注意

- L1=t5_ft_pure_ext_a_positive_residual_v2d_show_top3_cal_drift_guard_top2_calibrated_v2d · proxy holdout=proxy_gap_2024H1 再確認。
- prior=t5_ft_pure_ext_a_positive_residual_v2d_show_top3_top2_calibrated_v2c · baseline=t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c。
- T-G6-proxy proceed は pipeline 正本。adoption_reference は参考。
- 正式 Release C は sealed_2026Q3 + T-G6 を維持。
- standard doctrine ROI delta vs show/top3: -16.8pp。
- standard doctrine ROI delta vs EXT-A proxy: +23.4pp。
- recheck_verdict: drift_guard_proxy_not_improved_vs_show_top3。

JSON 正本: `artifacts/monitoring/phase_t_t6_proxy_drift_guard_recheck_20260609.json`
