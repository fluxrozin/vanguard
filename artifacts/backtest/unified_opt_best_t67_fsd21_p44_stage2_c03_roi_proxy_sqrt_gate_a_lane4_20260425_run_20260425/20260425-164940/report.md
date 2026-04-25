# Profitability Report: unified_opt_best_t67_fsd21_p44_stage2_c03_roi_proxy_sqrt_gate_a_lane4_20260425_run_20260425

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `128478`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.784`
- best_n_bets: `9179`
- best_max_drawdown: `-10.0%`
- best_sharpe_ratio: `-7.284`
- best_selection_score: `0.1502`
- roi_proxy_weight_mode: `sqrt`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `0.784`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.784 < 1.030
- 3%劣化時ROI不足: 0.784 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 351.20 |
| 2 | `implied_prob` | 271.00 |
| 3 | `te_trainer_cd` | 248.33 |
| 4 | `te_jockey_cd` | 182.13 |
| 5 | `bracket_position_ratio` | 132.93 |
| 6 | `extra_eval_x_odds_rank` | 124.73 |
| 7 | `trainer_career_win_rate` | 122.00 |
| 8 | `trainer_career_starts` | 105.87 |
| 9 | `consistency_3r` | 99.07 |
| 10 | `jockey_year_win_rate` | 94.33 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1502, bet_type=win, ev=0.30, slip=3.00%, roi=0.784, n_bets=9179
- roi_focus: score=0.0834, bet_type=win, ev=0.30, slip=3.00%, roi=0.784, n_bets=9179
- balanced: score=0.3171, bet_type=win, ev=0.30, slip=3.00%, roi=0.784, n_bets=9179
- stability_focus: score=0.4676, bet_type=win, ev=0.30, slip=3.00%, roi=0.784, n_bets=9179

## Regime Decision

- lookback_months: `3`
- regime_score: `42.3`
- suggested_mode: `offseason_lowrisk`
- window: `2026-01-06 ~ 2026-04-05`
- roi: `0.758`
- max_drawdown: `-1.0%`
- hit_rate: `5.3%`
- avg_odds: `12.34`
- bet_density(件/日): `30.11`
- thresholds: `winter=70.0, neutral=45.0`
