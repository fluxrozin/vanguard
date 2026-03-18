# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_only_2020_2025_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `230971`
- best_threshold: `0.34`
- best_slippage: `5.00%`
- best_roi: `0.906`
- best_n_bets: `933`
- best_max_drawdown: `-0.5%`
- best_sharpe_ratio: `-1.207`
- best_selection_score: `0.1962`
- roi_slippage_3pct: `0.893`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.906 < 1.030
- 3%劣化時ROI不足: 0.893 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `last3f_trend_3r` | 496.11 |
| 2 | `consistency_3r` | 486.61 |
| 3 | `trainer_career_starts` | 486.50 |
| 4 | `interval_days` | 442.17 |
| 5 | `trainer_career_win_rate` | 436.67 |
| 6 | `te_trainer_cd` | 434.56 |
| 7 | `prev_speed_nishida` | 424.39 |
| 8 | `log_odds` | 418.39 |
| 9 | `avg_speed_3r` | 417.78 |
| 10 | `speed_trend_3r` | 415.78 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1962, bet_type=win, ev=0.34, slip=5.00%, roi=0.906, n_bets=933
- roi_focus: score=0.0987, bet_type=win, ev=0.34, slip=5.00%, roi=0.906, n_bets=933
- balanced: score=0.3937, bet_type=win, ev=0.34, slip=5.00%, roi=0.906, n_bets=933
- stability_focus: score=0.6361, bet_type=win, ev=0.34, slip=5.00%, roi=0.906, n_bets=933

## Regime Decision

- lookback_months: `3`
- regime_score: `36.0`
- suggested_mode: `offseason_lowrisk`
- window: `2024-11-24 ~ 2025-02-23`
- roi: `0.595`
- max_drawdown: `-0.1%`
- hit_rate: `15.0%`
- avg_odds: `4.51`
- bet_density(件/日): `0.71`
- thresholds: `winter=70.0, neutral=45.0`
