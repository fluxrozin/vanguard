# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_plus_ta_response_2023_2024_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `29340`
- best_threshold: `0.34`
- best_slippage: `3.00%`
- best_roi: `0.933`
- best_n_bets: `397`
- best_max_drawdown: `-0.4%`
- best_sharpe_ratio: `-1.201`
- best_selection_score: `0.1970`
- roi_slippage_3pct: `0.933`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.933 < 1.030
- 3%劣化時ROI不足: 0.933 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `consistency_3r` | 470.33 |
| 2 | `speed_trend_3r` | 440.00 |
| 3 | `te_trainer_cd` | 428.00 |
| 4 | `last3f_trend_3r` | 427.00 |
| 5 | `trainer_career_starts` | 419.67 |
| 6 | `trainer_career_win_rate` | 412.67 |
| 7 | `jockey_year_starts` | 409.33 |
| 8 | `avg_speed_3r` | 397.67 |
| 9 | `interval_days` | 396.33 |
| 10 | `log_odds` | 390.67 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1970, bet_type=win, ev=0.34, slip=3.00%, roi=0.933, n_bets=397
- roi_focus: score=0.1480, bet_type=win, ev=0.34, slip=3.00%, roi=0.933, n_bets=397
- balanced: score=0.4439, bet_type=win, ev=0.34, slip=3.00%, roi=0.933, n_bets=397
- stability_focus: score=0.6389, bet_type=win, ev=0.34, slip=3.00%, roi=0.933, n_bets=397

## Regime Decision

- lookback_months: `3`
- regime_score: `50.6`
- suggested_mode: `neutral_hold`
- window: `2023-11-26 ~ 2024-02-25`
- roi: `0.922`
- max_drawdown: `-0.2%`
- hit_rate: `17.4%`
- avg_odds: `6.04`
- bet_density(件/日): `6.59`
- thresholds: `winter=70.0, neutral=45.0`
