# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v55_2023_2024_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `29340`
- best_threshold: `0.36`
- best_slippage: `5.00%`
- best_roi: `0.855`
- best_n_bets: `350`
- best_max_drawdown: `-0.4%`
- best_sharpe_ratio: `-2.516`
- best_selection_score: `0.1970`
- roi_slippage_3pct: `0.852`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.855 < 1.030
- 3%劣化時ROI不足: 0.852 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `speed_trend_3r` | 465.00 |
| 2 | `te_trainer_cd` | 446.33 |
| 3 | `trainer_career_starts` | 444.67 |
| 4 | `consistency_3r` | 444.33 |
| 5 | `last3f_trend_3r` | 438.00 |
| 6 | `trainer_career_win_rate` | 432.00 |
| 7 | `interval_days` | 404.33 |
| 8 | `jockey_year_starts` | 400.00 |
| 9 | `jockey_course_edge` | 398.33 |
| 10 | `best_speed_5r` | 395.67 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1970, bet_type=win, ev=0.36, slip=5.00%, roi=0.855, n_bets=350
- roi_focus: score=0.1480, bet_type=win, ev=0.36, slip=5.00%, roi=0.855, n_bets=350
- balanced: score=0.4441, bet_type=win, ev=0.36, slip=5.00%, roi=0.855, n_bets=350
- stability_focus: score=0.6391, bet_type=win, ev=0.36, slip=5.00%, roi=0.855, n_bets=350

## Regime Decision

- lookback_months: `3`
- regime_score: `46.3`
- suggested_mode: `neutral_hold`
- window: `2023-11-26 ~ 2024-02-25`
- roi: `0.810`
- max_drawdown: `-0.2%`
- hit_rate: `17.4%`
- avg_odds: `6.05`
- bet_density(件/日): `6.59`
- thresholds: `winter=70.0, neutral=45.0`
