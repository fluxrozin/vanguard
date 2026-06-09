# Phase T T5-v2e — 低確率帯局所校正 Ablation

- generated_at: **2026-06-09**
- base raw OOF: **`t5_ft_pure_ext_a_positive_residual_v2d_show_top3_top2_calibrated_v2c`** の raw 系
- 方針: **detection_score_raw 維持** · v2c Platt 上に低確率帯のみ補正

## 0. Verdict

| 項目                   | 結果                                                                   |
| ---------------------- | ---------------------------------------------------------------------- |
| **verdict**            | **v2c_baseline_retained_v2e_fail**                                     |
| **promoted method**    | **`low_prob_popularity_band_scale`**                                   |
| **promoted candidate** | `t5_ft_pure_ext_a_positive_residual_v2d_show_top3_top2_calibrated_v2c` |
| **ROI gate**           | False                                                                  |

## 1. 方式比較 (eval)

| method                         |    ECE | low_bin gap pt | Δlow_bin | std ROI | cons ROI | pass |
| ------------------------------ | -----: | -------------: | -------: | ------: | -------: | ---- |
| v2c_foldwise_platt             | 0.0140 |           1.58 |    +0.00 |  132.4% |    98.4% | True |
| low_prob_global_scale          | 0.0116 |           0.54 |    -1.04 |  158.1% |    92.7% | True |
| low_prob_quantile_bin12_scale  | 0.0124 |           1.75 |    +0.16 |  130.0% |    99.5% | True |
| low_prob_odds_band_scale       | 0.0108 |           0.54 |    -1.05 |  163.4% |    93.6% | True |
| low_prob_popularity_band_scale | 0.0105 |           0.53 |    -1.06 |  173.6% |    93.9% | True |

**best**: `low_prob_popularity_band_scale` · ECE **0.0105**
· low_bin **0.53 pt**

## 2. Gates (best)

- method_pass: **True**
- low_bin improved: **True**
- detection preserved: **True**

## 3. Next

- next: ['document_v2e_fail']

JSON 正本: `artifacts/monitoring/phase_t_t5_v2e_low_prob_calibration_ablation_20260609.json`
