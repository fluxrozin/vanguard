# Phase T T5-v2b — Residual Ranking Ablation

- generated_at: **2026-06-05**
- v2a pilot: [`phase_t_t5_v2a_positive_residual_pilot_20260605.md`](./phase_t_t5_v2a_positive_residual_pilot_20260605.md)
- policy: [`phase_t_t5_v2a_threshold_topk_policy_20260605.md`](./phase_t_t5_v2a_threshold_topk_policy_20260605.md)

## 0. Verdict

| 項目                   | 結果                                    |
| ---------------------- | --------------------------------------- |
| **ablation verdict**   | **v2a_retained_weak_v2b**               |
| **promoted candidate** | `t5_ft_pure_core_positive_residual_v2a` |
| **fixed policy**       | `top2_per_race`                         |
| **T6-B 送客**          | **保留**                                |

**要点**: v2a 分類 vs v2b LambdaRank を **top2_per_race 固定**で比較する。

## 1. Comparison (top2_per_race · eval 結合)

| 指標                 |        v2b |    v2a |   delta |
| -------------------- | ---------: | -----: | ------: |
| precision            | **24.76%** | 25.00% | -0.24pp |
| race recall          |  **49.5%** |  50.0% | -0.48pp |
| lift                 |  **3.37x** |  3.40x |   -0.03 |
| avg cand/race        |       2.00 |   2.00 |       — |
| spearman(score,人気) |     -0.644 | -0.668 |       — |

## 2. Calibration (v2b)

- AUC delta vs implied: **-0.0133** (v2a: +0.0108)
- ECE: **0.0180**

## 3. Gates

- v2b_pass: **False**
- v2b_beats_v2a: **False**

## 4. Next

- promoted: `t5_ft_pure_core_positive_residual_v2a` + `top2_per_race`
- next: ['v2c_calibration_on_v2a', 'optional_v2b_target_revisit']

JSON 正本: `artifacts/monitoring/phase_t_t5_v2b_residual_ranking_ablation_20260605.json`
