# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v57_text_kb_only_2024_2025_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `27846`
- best_threshold: `0.38`
- best_slippage: `5.00%`
- best_roi: `0.897`
- best_n_bets: `262`
- best_max_drawdown: `-0.2%`
- best_sharpe_ratio: `-1.564`
- best_selection_score: `0.1983`
- roi_slippage_3pct: `0.931`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.897 < 1.030
- 3%劣化時ROI不足: 0.931 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `consistency_3r` | 478.67 |
| 2 | `te_trainer_cd` | 477.00 |
| 3 | `trainer_career_starts` | 460.33 |
| 4 | `last3f_trend_3r` | 452.00 |
| 5 | `speed_trend_3r` | 421.67 |
| 6 | `trainer_career_win_rate` | 417.67 |
| 7 | `prev_speed_nishida` | 408.67 |
| 8 | `avg_speed_3r` | 394.67 |
| 9 | `body_weight` | 379.33 |
| 10 | `jockey_year_starts` | 371.67 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1983, bet_type=win, ev=0.38, slip=5.00%, roi=0.897, n_bets=262
- roi_focus: score=0.0994, bet_type=win, ev=0.38, slip=5.00%, roi=0.897, n_bets=262
- balanced: score=0.3971, bet_type=win, ev=0.38, slip=5.00%, roi=0.897, n_bets=262
- stability_focus: score=0.6437, bet_type=win, ev=0.38, slip=5.00%, roi=0.897, n_bets=262

## Regime Decision

- lookback_months: `3`
- regime_score: `37.2`
- suggested_mode: `offseason_lowrisk`
- window: `2024-11-24 ~ 2025-02-23`
- roi: `0.564`
- max_drawdown: `-0.2%`
- hit_rate: `11.8%`
- avg_odds: `6.63`
- bet_density(件/日): `3.04`
- thresholds: `winter=70.0, neutral=45.0`
