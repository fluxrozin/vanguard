# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v52_2020_2025_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `230971`
- best_threshold: `0.38`
- best_slippage: `5.00%`
- best_roi: `0.928`
- best_n_bets: `824`
- best_max_drawdown: `-0.5%`
- best_sharpe_ratio: `-0.812`
- best_selection_score: `0.1964`
- roi_slippage_3pct: `0.881`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.928 < 1.030
- 3%劣化時ROI不足: 0.881 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `trainer_career_starts` | 512.72 |
| 2 | `consistency_3r` | 499.39 |
| 3 | `last3f_trend_3r` | 489.22 |
| 4 | `trainer_career_win_rate` | 467.11 |
| 5 | `interval_days` | 462.50 |
| 6 | `prev_speed_nishida` | 448.33 |
| 7 | `te_trainer_cd` | 445.50 |
| 8 | `speed_trend_3r` | 439.00 |
| 9 | `log_odds` | 436.06 |
| 10 | `jockey_year_starts` | 431.17 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1964, bet_type=win, ev=0.38, slip=5.00%, roi=0.928, n_bets=824
- roi_focus: score=0.0988, bet_type=win, ev=0.38, slip=5.00%, roi=0.928, n_bets=824
- balanced: score=0.3940, bet_type=win, ev=0.38, slip=5.00%, roi=0.928, n_bets=824
- stability_focus: score=0.6368, bet_type=win, ev=0.38, slip=5.00%, roi=0.928, n_bets=824

## Regime Decision

- lookback_months: `3`
- regime_score: `37.6`
- suggested_mode: `offseason_lowrisk`
- window: `2024-11-24 ~ 2025-02-23`
- roi: `0.571`
- max_drawdown: `-0.0%`
- hit_rate: `17.6%`
- avg_odds: `4.87`
- bet_density(件/日): `0.61`
- thresholds: `winter=70.0, neutral=45.0`
