# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v57_text_kb_nk_split_2024_2025_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `27846`
- best_threshold: `0.38`
- best_slippage: `5.00%`
- best_roi: `0.554`
- best_n_bets: `237`
- best_max_drawdown: `-0.5%`
- best_sharpe_ratio: `-8.411`
- best_selection_score: `0.1960`
- roi_slippage_3pct: `0.542`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.554 < 1.030
- 3%劣化時ROI不足: 0.542 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `consistency_3r` | 457.00 |
| 2 | `te_trainer_cd` | 450.00 |
| 3 | `speed_trend_3r` | 444.67 |
| 4 | `trainer_career_starts` | 442.67 |
| 5 | `last3f_trend_3r` | 433.67 |
| 6 | `trainer_career_win_rate` | 432.00 |
| 7 | `avg_speed_3r` | 387.33 |
| 8 | `prev_speed_nishida` | 383.67 |
| 9 | `body_weight` | 376.67 |
| 10 | `best_speed_5r` | 364.00 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1960, bet_type=win, ev=0.38, slip=5.00%, roi=0.554, n_bets=237
- roi_focus: score=0.0987, bet_type=win, ev=0.38, slip=5.00%, roi=0.554, n_bets=237
- balanced: score=0.3933, bet_type=win, ev=0.38, slip=5.00%, roi=0.554, n_bets=237
- stability_focus: score=0.6353, bet_type=win, ev=0.38, slip=5.00%, roi=0.554, n_bets=237

## Regime Decision

- lookback_months: `3`
- regime_score: `34.0`
- suggested_mode: `offseason_lowrisk`
- window: `2024-11-24 ~ 2025-02-23`
- roi: `0.347`
- max_drawdown: `-0.2%`
- hit_rate: `7.8%`
- avg_odds: `6.39`
- bet_density(件/日): `2.75`
- thresholds: `winter=70.0, neutral=45.0`
