# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v57_text_2023_2024_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `29340`
- best_threshold: `0.38`
- best_slippage: `5.00%`
- best_roi: `0.898`
- best_n_bets: `319`
- best_max_drawdown: `-0.3%`
- best_sharpe_ratio: `-1.725`
- best_selection_score: `0.1974`
- roi_slippage_3pct: `0.894`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.898 < 1.030
- 3%劣化時ROI不足: 0.894 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `consistency_3r` | 451.33 |
| 2 | `speed_trend_3r` | 439.67 |
| 3 | `last3f_trend_3r` | 438.00 |
| 4 | `te_trainer_cd` | 423.67 |
| 5 | `trainer_career_starts` | 413.33 |
| 6 | `trainer_career_win_rate` | 403.67 |
| 7 | `interval_days` | 395.00 |
| 8 | `jockey_year_starts` | 389.00 |
| 9 | `best_speed_5r` | 372.67 |
| 10 | `avg_speed_3r` | 367.33 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1974, bet_type=win, ev=0.38, slip=5.00%, roi=0.898, n_bets=319
- roi_focus: score=0.1483, bet_type=win, ev=0.38, slip=5.00%, roi=0.898, n_bets=319
- balanced: score=0.4448, bet_type=win, ev=0.38, slip=5.00%, roi=0.898, n_bets=319
- stability_focus: score=0.6405, bet_type=win, ev=0.38, slip=5.00%, roi=0.898, n_bets=319

## Regime Decision

- lookback_months: `3`
- regime_score: `43.4`
- suggested_mode: `offseason_lowrisk`
- window: `2023-11-26 ~ 2024-02-25`
- roi: `0.865`
- max_drawdown: `-0.2%`
- hit_rate: `15.6%`
- avg_odds: `5.89`
- bet_density(件/日): `5.44`
- thresholds: `winter=70.0, neutral=45.0`
