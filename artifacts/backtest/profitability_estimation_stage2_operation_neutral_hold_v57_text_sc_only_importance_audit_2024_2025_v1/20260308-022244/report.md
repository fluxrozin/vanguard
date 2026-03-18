# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_only_importance_audit_2024_2025_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `27846`
- best_threshold: `0.36`
- best_slippage: `5.00%`
- best_roi: `0.918`
- best_n_bets: `244`
- best_max_drawdown: `-0.3%`
- best_sharpe_ratio: `-1.298`
- best_selection_score: `0.1979`
- roi_slippage_3pct: `0.906`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.918 < 1.030
- 3%劣化時ROI不足: 0.906 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `consistency_3r` | 473.00 |
| 2 | `last3f_trend_3r` | 453.33 |
| 3 | `trainer_career_starts` | 448.33 |
| 4 | `te_trainer_cd` | 447.00 |
| 5 | `speed_trend_3r` | 441.00 |
| 6 | `trainer_career_win_rate` | 420.00 |
| 7 | `prev_speed_nishida` | 396.33 |
| 8 | `avg_speed_3r` | 391.00 |
| 9 | `body_weight` | 386.33 |
| 10 | `prev_last_3f` | 370.67 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Importance Audit (Permutation / SHAP)

- importance_audit_top_n: `20`
- permutation_n_repeats: `2`
- shap_sample_size: `4000`
- 詳細CSV: `feature_importance_permutation.csv` / `feature_importance_permutation_by_fold.csv` / `feature_importance_shap.csv` / `feature_importance_shap_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1979, bet_type=win, ev=0.36, slip=5.00%, roi=0.918, n_bets=244
- roi_focus: score=0.0993, bet_type=win, ev=0.36, slip=5.00%, roi=0.918, n_bets=244
- balanced: score=0.3966, bet_type=win, ev=0.36, slip=5.00%, roi=0.918, n_bets=244
- stability_focus: score=0.6424, bet_type=win, ev=0.36, slip=5.00%, roi=0.918, n_bets=244

## Regime Decision

- lookback_months: `3`
- regime_score: `37.7`
- suggested_mode: `offseason_lowrisk`
- window: `2024-11-24 ~ 2025-02-23`
- roi: `0.636`
- max_drawdown: `-0.2%`
- hit_rate: `12.0%`
- avg_odds: `6.37`
- bet_density(件/日): `3.29`
- thresholds: `winter=70.0, neutral=45.0`
