# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_plus_ta_response_2024_2025_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `27846`
- best_threshold: `0.34`
- best_slippage: `3.00%`
- best_roi: `0.794`
- best_n_bets: `314`
- best_max_drawdown: `-0.3%`
- best_sharpe_ratio: `-4.282`
- best_selection_score: `0.1975`
- roi_slippage_3pct: `0.794`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.794 < 1.030
- 3%劣化時ROI不足: 0.794 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `consistency_3r` | 467.67 |
| 2 | `trainer_career_starts` | 466.67 |
| 3 | `speed_trend_3r` | 463.33 |
| 4 | `last3f_trend_3r` | 455.33 |
| 5 | `te_trainer_cd` | 442.67 |
| 6 | `trainer_career_win_rate` | 425.33 |
| 7 | `avg_speed_3r` | 403.00 |
| 8 | `body_weight` | 397.00 |
| 9 | `prev_speed_nishida` | 394.33 |
| 10 | `jockey_year_starts` | 382.67 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1975, bet_type=win, ev=0.34, slip=3.00%, roi=0.794, n_bets=314
- roi_focus: score=0.0992, bet_type=win, ev=0.34, slip=3.00%, roi=0.794, n_bets=314
- balanced: score=0.3958, bet_type=win, ev=0.34, slip=3.00%, roi=0.794, n_bets=314
- stability_focus: score=0.6408, bet_type=win, ev=0.34, slip=3.00%, roi=0.794, n_bets=314

## Regime Decision

- lookback_months: `3`
- regime_score: `40.8`
- suggested_mode: `offseason_lowrisk`
- window: `2024-11-24 ~ 2025-02-23`
- roi: `0.779`
- max_drawdown: `-0.1%`
- hit_rate: `14.5%`
- avg_odds: `6.45`
- bet_density(件/日): `4.18`
- thresholds: `winter=70.0, neutral=45.0`
