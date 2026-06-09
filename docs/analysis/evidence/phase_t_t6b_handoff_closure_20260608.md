# Phase T T6-B — Handoff Closure (Release B)

- generated_at: **2026-06-08**
- plan: [`v38_phase_t_strong_l1_rebuild.md`](../../history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md)
- T6-B BT: [`phase_t_t6b_limited_backtest_20260605.md`](./phase_t_t6b_limited_backtest_20260605.md)

## 0. Verdict

| 項目                   | 結果                                                         |
| ---------------------- | ------------------------------------------------------------ |
| **verdict**            | **t6_b_handoff_closed**                                      |
| **handoff_status**     | **CLOSED**                                                   |
| **release scope**      | `Release_B_admin_only_experimental`                          |
| **promoted candidate** | `t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c` |
| **feature set**        | `FT-T-PURE-EXT-A`                                            |
| **policy**             | `top2_per_race`                                              |

**要点**: T5 ablation 完了後、**EXT-A v2c + top2** を T6-B 正式送客候補として確定する。
正式本番採用 (T-G6) とは別レーンである。

## 1. Ablation 確定

| ablation        | verdict                     | promoted                                                     |
| --------------- | --------------------------- | ------------------------------------------------------------ |
| EXT-A           | `ext_a_promoted`            | `t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c` |
| EXT-B           | `ext_a_retained`            | `t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c` |
| focal (gamma=2) | `ext_a_retained_weak_focal` | `t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c` |

- research-only: ['FT-T-PURE-EXT-B', 'focal_loss_gamma_2']

## 2. T6-B gates

- T-X2: **True**
- T-X3: **True**
- experimental eligible: **release_b_experimental_eligible**

## 3. Release B readiness chain

- activation design: **ready**
- runtime guard: **ready**
- dry-run activation: **PASS**
- dry-run log review: **PASS**

## 4. Prerequisite chain

| step                           | artifact                                                                               |
| ------------------------------ | -------------------------------------------------------------------------------------- |
| T-X1 v2c                       | `artifacts/monitoring/phase_t_t5_v2c_calibration_20260605.json`                        |
| T5 EXT-A ablation              | `artifacts/monitoring/phase_t_t5_ext_a_feature_ablation_20260605.json`                 |
| T5 EXT-B ablation              | `artifacts/monitoring/phase_t_t5_ext_b_feature_ablation_20260608.json`                 |
| T5 focal ablation              | `artifacts/monitoring/phase_t_t5_v2a_focal_loss_ablation_20260608.json`                |
| T6-B preflight                 | `artifacts/monitoring/phase_t_t6b_preflight_skeleton_20260605.json`                    |
| T6-B limited BT                | `artifacts/monitoring/phase_t_t6b_limited_backtest_20260605.json`                      |
| Release B activation design    | `artifacts/monitoring/phase_t_release_b_admin_only_activation_design_20260605.json`    |
| Release B runtime guard        | `artifacts/monitoring/phase_t_release_b_runtime_guard_20260605.json`                   |
| Release B dry-run activation   | `artifacts/monitoring/phase_t_release_b_dry_run_activation_20260605.json`              |
| Release B dry-run log review   | `artifacts/monitoring/phase_t_release_b_dry_run_log_review_20260605.json`              |
| Release B live micro readiness | `artifacts/monitoring/phase_t_release_b_live_micro_experiment_readiness_20260608.json` |

## 5. Checks

- t6_b_eligible: **True**
- promoted_candidate_consistent: **True**
- live_micro_readiness_pass: **True**
- t_g6_deferred: **True**

## Next

- T5 ablation レーンは EXT-A で確定. EXT-B / focal は research-only.
- T6-B 限定 BT は T-X2/T-X3 PASS 済み.
- Release B は admin-only experimental. T-G6 / Release C は別工程.
- 本番 TOML / production_flag は変更しない.

- continue_race_day_manual_purchase_ops — [`phase_t_release_b_live_micro_ops_20260608.md`](./phase_t_release_b_live_micro_ops_20260608.md)
- defer_t_g6_until_sealed_2026Q3

JSON 正本: `artifacts/monitoring/phase_t_t6b_handoff_closure_20260608.json`
