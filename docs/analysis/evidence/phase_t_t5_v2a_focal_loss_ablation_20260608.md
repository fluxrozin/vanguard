# Phase T T5 — v2a Focal Loss Ablation

- generated_at: **2026-06-08**
- EXT-A BCE: [`phase_t_t5_ext_a_feature_ablation_20260605.md`](./phase_t_t5_ext_a_feature_ablation_20260605.md)
- v2 design: [`phase_t_t5_v2_objective_target_design_20260605.md`](./phase_t_t5_v2_objective_target_design_20260605.md)

## 0. Verdict

| 項目                   | 結果                                                         |
| ---------------------- | ------------------------------------------------------------ |
| **ablation verdict**   | **ext_a_retained_weak_focal**                                |
| **promoted candidate** | `t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c` |
| **objective**          | focal loss (gamma=2.0)                                       |
| **feature set**        | `FT-T-PURE-EXT-A`                                            |
| **fixed policy**       | `top2_per_race`                                              |

**要点**: 特徴量は EXT-A 固定。loss のみ **weighted BCE → focal (γ=2)** を比較する。

## 1. Comparison (top2_per_race · eval 結合)

| 指標        |      focal | EXT-A BCE |   delta |
| ----------- | ---------: | --------: | ------: |
| precision   | **24.99%** |    25.13% | -0.14pp |
| race recall |  **50.0%** |     50.3% | -0.29pp |
| lift        |  **3.40x** |     3.42x |   -0.02 |

## 2. Calibration (focal v2c)

- AUC delta vs implied: **+0.0072**
- ECE: **0.0175** (EXT-A: 0.0139)

## 3. Gates

- focal_pass: **False**
- focal_beats_ext_a: **False**

## 4. Next

- promoted: `t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c` + `top2_per_race`
- next: ['document_focal_no_gain', 'continue_release_b_with_ext_a']

JSON 正本: `artifacts/monitoring/phase_t_t5_v2a_focal_loss_ablation_20260608.json`
