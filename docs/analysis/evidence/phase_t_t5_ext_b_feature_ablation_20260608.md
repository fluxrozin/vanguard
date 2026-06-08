# Phase T T5 — EXT-B Feature Ablation

- generated_at: **2026-06-08**
- EXT-A v2c: [`phase_t_t5_ext_a_feature_ablation_20260605.md`](./phase_t_t5_ext_a_feature_ablation_20260605.md)
- T4 設計: [`phase_t_t4_feature_redesign_20260605.md`](./phase_t_t4_feature_redesign_20260605.md) §8.1

## 0. Verdict

| 項目                   | 結果                                                                                                |
| ---------------------- | --------------------------------------------------------------------------------------------------- |
| **ablation verdict**   | **ext_a_retained**                                                                                  |
| **promoted candidate** | `t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c`                                        |
| **feature set**        | `FT-T-PURE-EXT-B`                                                                                   |
| **fixed policy**       | `top2_per_race`                                                                                     |
| **T6-B 送客**          | **CLOSED** — [`phase_t_t6b_handoff_closure_20260608.md`](./phase_t_t6b_handoff_closure_20260608.md) |

**要点**: v2a 分類 + v2c 校正 + top2 を固定し、**FT-T-PURE-EXT-A → FT-T-PURE-EXT-B**（頭数・展開クロス特徴）の差のみを比較する。

## 1. Comparison (top2_per_race · eval 結合)

| 指標                 |      EXT-B | EXT-A v2c |   delta |
| -------------------- | ---------: | --------: | ------: |
| precision            | **24.95%** |    25.13% | -0.18pp |
| race recall          |  **49.9%** |     50.3% | -0.36pp |
| lift                 |  **3.39x** |     3.42x |   -0.02 |
| avg cand/race        |       2.00 |      2.00 |       — |
| spearman(score,人気) |     -0.670 |    -0.666 |       — |

## 2. Calibration (EXT-B v2c)

- AUC delta vs implied: **+0.0107** (EXT-A: +0.0108)
- ECE: **0.0140** (EXT-A: 0.0139)

## 3. Gates

- ext_b_pass: **True**
- ext_b_beats_ext_a: **False**
- ece_m4_pass: **True**

## 4. Next

- promoted: `t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c` + `top2_per_race`
- next: ['document_ext_b_no_gain', 'continue_release_b_with_ext_a']

JSON 正本: `artifacts/monitoring/phase_t_t5_ext_b_feature_ablation_20260608.json`
