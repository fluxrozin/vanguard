# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_only_2023_2024_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `29340`
- best_threshold: `0.38`
- best_slippage: `5.00%`
- best_roi: `0.899`
- best_n_bets: `337`
- best_max_drawdown: `-0.4%`
- best_sharpe_ratio: `-1.605`
- best_selection_score: `0.1974`
- roi_slippage_3pct: `0.907`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.899 < 1.030
- 3%劣化時ROI不足: 0.907 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `speed_trend_3r` | 465.00 |
| 2 | `last3f_trend_3r` | 453.00 |
| 3 | `te_trainer_cd` | 444.33 |
| 4 | `consistency_3r` | 434.00 |
| 5 | `trainer_career_starts` | 416.67 |
| 6 | `jockey_year_starts` | 406.67 |
| 7 | `trainer_career_win_rate` | 403.00 |
| 8 | `interval_days` | 395.00 |
| 9 | `prev_speed_nishida` | 385.00 |
| 10 | `avg_speed_3r` | 380.00 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1974, bet_type=win, ev=0.38, slip=5.00%, roi=0.899, n_bets=337
- roi_focus: score=0.1482, bet_type=win, ev=0.38, slip=5.00%, roi=0.899, n_bets=337
- balanced: score=0.4447, bet_type=win, ev=0.38, slip=5.00%, roi=0.899, n_bets=337
- stability_focus: score=0.6404, bet_type=win, ev=0.38, slip=5.00%, roi=0.899, n_bets=337

## Regime Decision

- lookback_months: `3`
- regime_score: `44.5`
- suggested_mode: `offseason_lowrisk`
- window: `2023-11-26 ~ 2024-02-25`
- roi: `0.882`
- max_drawdown: `-0.2%`
- hit_rate: `15.9%`
- avg_odds: `5.84`
- bet_density(件/日): `6.07`
- thresholds: `winter=70.0, neutral=45.0`
