# Phase T T6-B — Limited Backtest (Release B)

- generated_at: **2026-06-05**
- preflight: [`phase_t_t6b_preflight_skeleton_20260605.md`](./phase_t_t6b_preflight_skeleton_20260605.md)
- EXT-A: [`phase_t_t5_ext_a_feature_ablation_20260605.md`](./phase_t_t5_ext_a_feature_ablation_20260605.md)

## 0. Verdict

| 項目                       | 結果                                                         |
| -------------------------- | ------------------------------------------------------------ |
| **T-X2**                   | **PASS**                                                     |
| **T-X3**                   | **PASS**                                                     |
| **Release B experimental** | **release_b_experimental_eligible**                          |
| **candidate**              | `t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c` |

**要点**: 本結果は **admin-only experimental** 判定のみ。**正式採用・本番候補・一般ユーザー公開は不可**である。

## 1. Combined betting metrics

- ROI: **123.75%**
- hit rate (win): **25.13%**
- hit rate (place): **55.44%**
- purchase rate: **100.0%**
- avg candidates/race: **2.00**
- Max DD: **-3.21%**
- DSR: **1.000**
- bankrupt: **False**

## 2. Baseline comparison

- promoted ROI: **123.75%**
- min baseline ROI: **79.55%**
- delta vs min: **+44.21%**
- c8 research (standard): **100.99%** (比較専用)

## 3. No-bet comparison

- no-bet profit: **0 円**
- promoted profit: **199440 円**

## 4. Gates

- T-X2 gates: {'preflight_ok': True, 'sealed_2026Q2_not_used': True, 'production_toml_flag_unchanged': True, 'promoted_oof_only': True, 'bankrupt_zero': True, 'roi_not_clearly_worse_than_baselines': True, 'monthly_no_extreme_collapse': True, 'max_dd_within_tolerance': True, 'purchase_rate_and_avg_candidates_ok': True, 'dsr_release_b_min': True}
- T-X3 checks: {'admin_only_display': True, 'experimental_research_label': True, 'no_confidence_display': True, 'no_budget_auto_scale': True, 'no_general_user_release': True, 'full_decision_log_required': True}

## 5. Next

- next: ['design_admin_only_activation', 'wire_experimental_ui_labels', 'defer_t_g6']

JSON 正本: `artifacts/monitoring/phase_t_t6b_limited_backtest_20260605.json`
