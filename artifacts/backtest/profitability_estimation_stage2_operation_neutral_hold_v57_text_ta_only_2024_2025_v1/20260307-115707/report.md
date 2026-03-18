# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v57_text_ta_only_2024_2025_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `27846`
- best_threshold: `0.38`
- best_slippage: `5.00%`
- best_roi: `0.903`
- best_n_bets: `263`
- best_max_drawdown: `-0.3%`
- best_sharpe_ratio: `-1.296`
- best_selection_score: `0.1981`
- roi_slippage_3pct: `0.872`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.903 < 1.030
- 3%劣化時ROI不足: 0.872 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `last3f_trend_3r` | 471.67 |
| 2 | `consistency_3r` | 467.00 |
| 3 | `te_trainer_cd` | 464.33 |
| 4 | `trainer_career_starts` | 457.00 |
| 5 | `speed_trend_3r` | 456.00 |
| 6 | `trainer_career_win_rate` | 431.67 |
| 7 | `avg_speed_3r` | 404.00 |
| 8 | `jockey_year_starts` | 400.67 |
| 9 | `body_weight` | 388.33 |
| 10 | `prev_speed_nishida` | 366.67 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1981, bet_type=win, ev=0.38, slip=5.00%, roi=0.903, n_bets=263
- roi_focus: score=0.0994, bet_type=win, ev=0.38, slip=5.00%, roi=0.903, n_bets=263
- balanced: score=0.3968, bet_type=win, ev=0.38, slip=5.00%, roi=0.903, n_bets=263
- stability_focus: score=0.6429, bet_type=win, ev=0.38, slip=5.00%, roi=0.903, n_bets=263

## Regime Decision

- lookback_months: `3`
- regime_score: `34.0`
- suggested_mode: `offseason_lowrisk`
- window: `2024-11-24 ~ 2025-02-23`
- roi: `0.470`
- max_drawdown: `-0.2%`
- hit_rate: `7.4%`
- avg_odds: `6.67`
- bet_density(件/日): `2.89`
- thresholds: `winter=70.0, neutral=45.0`
