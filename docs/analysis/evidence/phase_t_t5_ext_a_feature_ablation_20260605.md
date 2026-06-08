# Phase T T5 — EXT-A Feature Ablation

- generated_at: **2026-06-05**
- CORE v2c: [`phase_t_t5_v2c_calibration_20260605.md`](./phase_t_t5_v2c_calibration_20260605.md)
- T6-B preflight: [`phase_t_t6b_preflight_skeleton_20260605.md`](./phase_t_t6b_preflight_skeleton_20260605.md)

## 0. Verdict

| 項目                   | 結果                                                                                                |
| ---------------------- | --------------------------------------------------------------------------------------------------- |
| **ablation verdict**   | **ext_a_promoted**                                                                                  |
| **promoted candidate** | `t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c`                                        |
| **feature set**        | `FT-T-PURE-EXT-A`                                                                                   |
| **fixed policy**       | `top2_per_race`                                                                                     |
| **T6-B 送客**          | **CLOSED** — [`phase_t_t6b_handoff_closure_20260608.md`](./phase_t_t6b_handoff_closure_20260608.md) |

**要点**: v2a 分類 + v2c 校正 + top2 を固定し、**FT-T-PURE-CORE → FT-T-PURE-EXT-A** の特徴量差のみを比較する。

## 1. Comparison (top2_per_race · eval 結合)

| 指標                 |      EXT-A | CORE v2c |   delta |
| -------------------- | ---------: | -------: | ------: |
| precision            | **25.13%** |   25.00% | +0.13pp |
| race recall          |  **50.3%** |    50.0% | +0.26pp |
| lift                 |  **3.42x** |    3.40x |   +0.02 |
| avg cand/race        |       2.00 |     2.00 |       — |
| spearman(score,人気) |     -0.666 |   -0.668 |       — |

## 2. Calibration (EXT-A v2c)

- AUC delta vs implied: **+0.0108** (CORE: +0.0107)
- ECE: **0.0139** (CORE: 0.0141)

## 3. Gates

- ext_a_pass: **True**
- ext_a_beats_core: **True**
- ece_m4_pass: **True**

## 4. Next

- promoted: `t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c` + `top2_per_race`
- next: ['t6_b_preflight', 't6_b_limited_bt', 't_x2_eval']

JSON 正本: `artifacts/monitoring/phase_t_t5_ext_a_feature_ablation_20260605.json`
