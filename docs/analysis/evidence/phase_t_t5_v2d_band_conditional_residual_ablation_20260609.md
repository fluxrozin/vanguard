# Phase T T5-v2d — Band Conditional Residual Ablation

- generated_at: **2026-06-08**
- proxy NG 診断:
  [`phase_t_t5_proxy_ng_month_l1_diagnostic_20260609.md`](./phase_t_t5_proxy_ng_month_l1_diagnostic_20260609.md)
- EXT-A baseline: [`phase_t_t5_ext_a_feature_ablation_20260605.md`](./phase_t_t5_ext_a_feature_ablation_20260605.md)

## 0. Verdict

| 項目                   | 結果                                                         |
| ---------------------- | ------------------------------------------------------------ |
| **ablation verdict**   | **ext_a_retained_v2d_fail**                                  |
| **promoted candidate** | `t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c` |
| **v2d hypothesis**     | **False**                                                    |
| **scope**              | eval 窓のみ · holdout 適応禁止                               |

**要点**: 人気帯 **4-6 / 7-9 / 10+** に専用 residual ヘッドを置き、
proxy NG 月の中穴帯 sign_hit 改善仮説を検証する。

## 1. Comparison (top2_per_race · eval 結合)

| 指標                 |         v2d |   EXT-A |   delta |
| -------------------- | ----------: | ------: | ------: |
| precision            |  **21.37%** |  25.13% | -3.76pp |
| race recall          |   **42.7%** |   50.3% | -7.53pp |
| lift                 |   **2.91x** |   3.42x |   -0.51 |
| ΔAUC vs 市場         | **-0.0000** | +0.0108 | -0.0109 |
| ECE                  |  **0.0134** |  0.0139 | -0.0005 |
| target band sign_hit |  **0.9102** |  0.9936 | -0.0834 |

## 2. Band sign_hit (eval · underpriced)

| band |     n | sign_hit | target |
| ---- | ----: | -------: | ------ |
| 1    |  4184 |   0.0000 | False  |
| 10+  | 19969 |   0.7955 | True   |
| 2-3  |  8362 |   1.0000 | False  |
| 4-6  | 12528 |   0.9966 | True   |
| 7-9  | 12143 |   0.9385 | True   |

## 3. Gates

- v2d_pass: **False**
- v2d_beats_ext_a: **False**
- target_band_sign_hit_gain: **False**
- ece_m4_pass: **True**

## 4. Next

- promoted: `t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c` + `top2_per_race`
- next: ['document_v2d_fail', 'v2d_show_top3_joint_target_ablation']

JSON 正本: `artifacts/monitoring/phase_t_t5_v2d_band_conditional_residual_ablation_20260609.json`
