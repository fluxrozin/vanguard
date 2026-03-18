# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v57_text_kb_only_2023_2024_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `29340`
- best_threshold: `0.38`
- best_slippage: `5.00%`
- best_roi: `0.749`
- best_n_bets: `356`
- best_max_drawdown: `-0.6%`
- best_sharpe_ratio: `-4.247`
- best_selection_score: `0.1954`
- roi_slippage_3pct: `0.767`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.749 < 1.030
- 3%劣化時ROI不足: 0.767 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `speed_trend_3r` | 458.00 |
| 2 | `last3f_trend_3r` | 445.00 |
| 3 | `trainer_career_starts` | 440.33 |
| 4 | `consistency_3r` | 435.33 |
| 5 | `te_trainer_cd` | 409.67 |
| 6 | `jockey_year_starts` | 401.00 |
| 7 | `trainer_career_win_rate` | 397.00 |
| 8 | `interval_days` | 392.33 |
| 9 | `prev_speed_nishida` | 392.00 |
| 10 | `best_speed_5r` | 371.00 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1954, bet_type=win, ev=0.38, slip=5.00%, roi=0.749, n_bets=356
- roi_focus: score=0.1469, bet_type=win, ev=0.38, slip=5.00%, roi=0.749, n_bets=356
- balanced: score=0.4408, bet_type=win, ev=0.38, slip=5.00%, roi=0.749, n_bets=356
- stability_focus: score=0.6332, bet_type=win, ev=0.38, slip=5.00%, roi=0.749, n_bets=356

## Regime Decision

- lookback_months: `3`
- regime_score: `43.4`
- suggested_mode: `offseason_lowrisk`
- window: `2023-11-26 ~ 2024-02-25`
- roi: `0.542`
- max_drawdown: `-0.4%`
- hit_rate: `13.6%`
- avg_odds: `5.62`
- bet_density(件/日): `6.56`
- thresholds: `winter=70.0, neutral=45.0`
