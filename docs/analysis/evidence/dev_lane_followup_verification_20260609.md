# 開発レーン フォローアップ検証 — DEV-1〜4 · AUD-6〜10

- generated_at: `2026-06-09T01:16:55.929776+00:00`
- approach: `dev_lane_followup_verification`

## 0. Verdict

| 項目        | 結果     |
| ----------- | -------- |
| **verdict** | **PASS** |

## 1. DEV-1 rank_ratio / zone 分布

- available: **True**
- oof_path: `artifacts/baseline_phase_t/t5_ft_pure_ext_a_positive_residual_v2d_show_top3_top2_calibrated_v2c/oof_predictions_eval_2024_2025.csv`
- n_rows: **27846**
- zone_share A/B/C: **0.2258493140846082 / 0.33990519284636933 / 0.4342454930690225**
- layer1_banned: **True** · zone_filter_prod: **False**

## 2. DEV-2 guardrail_multiplier

- unit_cases_pass: **True**
- auto_halt_auto_stop_unchanged: **True**

## 3. DEV-3 P4-OPT pipeline

- summary_path: `artifacts/portfolio_sim_shadow/p4_opt_pipeline_20260609/p4_opt_pipeline_20260609.json`
- run_optimization: **True**
- opt2_status: **PASS**
- opt4_status: **PASS**

## 4. DEV-4 裁量予算 vessel (API 配線)

- api_wired: **True**
- isolated_vessel: **True**

## 5. AUD-6〜10 未反映 BT

- bt_status: **COMPLETE**
- complete_count: **5**
- json: `artifacts/monitoring/phase_p1_unreflected_impl_bt_20260609.json`

## 6. Checks

- dev1_zone_distribution: **True**
- dev2_guardrail_multiplier: **True**
- dev3_p4_opt_pipeline: **True**
- dev4_discretionary_api: **True**
- aud_6_10_bt: **True**
- production_toml_unchanged: **True**

JSON 正本: `artifacts/monitoring/dev_lane_followup_verification_20260609.json`
