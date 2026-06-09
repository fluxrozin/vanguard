# Phase T T5-v2a — Positive Residual Pilot

- generated_at: **2026-06-05**
- plan: [`v38_phase_t_strong_l1_rebuild.md`](../../history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md)
- v2 design: [`phase_t_t5_v2_objective_target_design_20260605.md`](./phase_t_t5_v2_objective_target_design_20260605.md)
- v1 diagnostic: [`phase_t_t5_v1_failure_diagnostic_20260605.md`](./phase_t_t5_v1_failure_diagnostic_20260605.md)

## 0. Verdict

| 項目             | 結果                  |
| ---------------- | --------------------- |
| **pilot status** | **COMPLETE**          |
| **v2a verdict**  | **v2a_continue**      |
| **T6-B 送客**    | **保留** (pilot のみ) |

**要点**: v1 Huber の正残差検出失敗を、**分類問題**で回復できるかを見る軽量 pilot。

## 1. Candidate

- **candidate_id**: `t5_ft_pure_core_positive_residual_v2a`
- **feature_set_id**: `FT-T-PURE-CORE`
- **target**: `positive_market_residual_flag` (r > 0.05)
- **objective**: weighted_binary_cross_entropy
- **scope**: T5 pilot only · EXT-A 未使用

## 2. Preflight

- **ok**: True
- **n_feature_columns**: 59

## 3. Class balance (eval 結合)

- 正例率 (flag): **7.35%**
- 正残差率 (r>0): **7.35%**

## 4. Detection metrics (主)

| 指標                 |        v2a | v1 参考 |
| -------------------- | ---------: | ------: |
| recall@0.5           | **87.16%** | 0.0179% |
| top-3 race recall    |  **63.8%** |    4.5% |
| precision@3          | **21.27%** |       — |
| spearman(score,人気) | **-0.668** |       — |

## 5. Calibration / market delta (副)

| 指標  |    v2a | implied_norm |       Δ |
| ----- | -----: | -----------: | ------: |
| AUC   | 0.8523 |       0.8415 | +0.0108 |
| Brier | 0.0612 |       0.0579 | +0.0033 |
| ECE   | 0.0553 |            — |       — |

- **M rules**: {'M1': True, 'M2': True, 'M3': True, 'M4': False, 'M5_reference_only': True, 'all_pass': False}

## 6. v2a verdict detail

- **continue**: ['structural_checks_ok', 'recall_improved_vs_v1', 'top3_recall_improved_vs_v1', 'not_popularity_copy', 'market_degradation_acceptable', 'precision_at_k3_acceptable']
- **stop**: []
- **next**: ['threshold_topk_policy_design', 'v2b_residual_ranking_ablation', 'ext_a_after_v2a_confirm']

## 7. Artifacts

- JSON: `artifacts/monitoring/phase_t_t5_v2a_positive_residual_pilot_20260605.json`
- OOF: `artifacts/baseline_phase_t/t5_ft_pure_core_positive_residual_v2a`

JSON 正本: `artifacts/monitoring/phase_t_t5_v2a_positive_residual_pilot_20260605.json`
