# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_plus_ta_overall_2024_2025_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `27846`
- best_threshold: `0.38`
- best_slippage: `5.00%`
- best_roi: `0.673`
- best_n_bets: `275`
- best_max_drawdown: `-0.5%`
- best_sharpe_ratio: `-5.546`
- best_selection_score: `0.1964`
- roi_slippage_3pct: `0.638`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.673 < 1.030
- 3%劣化時ROI不足: 0.638 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `consistency_3r` | 485.67 |
| 2 | `te_trainer_cd` | 453.67 |
| 3 | `trainer_career_starts` | 448.00 |
| 4 | `speed_trend_3r` | 444.67 |
| 5 | `trainer_career_win_rate` | 436.33 |
| 6 | `last3f_trend_3r` | 434.00 |
| 7 | `avg_speed_3r` | 419.33 |
| 8 | `body_weight` | 395.67 |
| 9 | `prev_speed_nishida` | 390.00 |
| 10 | `interval_days` | 376.00 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1964, bet_type=win, ev=0.38, slip=5.00%, roi=0.673, n_bets=275
- roi_focus: score=0.0988, bet_type=win, ev=0.38, slip=5.00%, roi=0.673, n_bets=275
- balanced: score=0.3940, bet_type=win, ev=0.38, slip=5.00%, roi=0.673, n_bets=275
- stability_focus: score=0.6367, bet_type=win, ev=0.38, slip=5.00%, roi=0.673, n_bets=275

## Regime Decision

- lookback_months: `3`
- regime_score: `36.8`
- suggested_mode: `offseason_lowrisk`
- window: `2024-11-24 ~ 2025-02-23`
- roi: `0.466`
- max_drawdown: `-0.2%`
- hit_rate: `10.5%`
- avg_odds: `6.43`
- bet_density(件/日): `3.39`
- thresholds: `winter=70.0, neutral=45.0`
