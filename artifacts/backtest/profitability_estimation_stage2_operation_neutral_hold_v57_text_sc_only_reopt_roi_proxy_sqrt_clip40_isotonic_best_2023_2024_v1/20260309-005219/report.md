# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_only_reopt_roi_proxy_sqrt_clip40_isotonic_best_2023_2024_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `29340`
- best_threshold: `0.38`
- best_slippage: `5.00%`
- best_roi: `0.844`
- best_n_bets: `1538`
- best_max_drawdown: `-1.6%`
- best_sharpe_ratio: `-4.444`
- best_selection_score: `0.1878`
- roi_proxy_weight_mode: `sqrt`
- roi_proxy_max_odds_clip: `40.00`
- roi_proxy_normalize_weights: `True`
- roi_slippage_3pct: `0.844`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.844 < 1.030
- 3%劣化時ROI不足: 0.844 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 625.33 |
| 2 | `consistency_3r` | 602.00 |
| 3 | `te_trainer_cd` | 593.33 |
| 4 | `jockey_year_starts` | 589.67 |
| 5 | `speed_trend_3r` | 575.67 |
| 6 | `last3f_trend_3r` | 568.67 |
| 7 | `trainer_career_win_rate` | 568.33 |
| 8 | `interval_days` | 535.00 |
| 9 | `trainer_career_starts` | 525.67 |
| 10 | `jockey_course_edge` | 513.00 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1878, bet_type=win, ev=0.38, slip=5.00%, roi=0.844, n_bets=1538
- roi_focus: score=0.1419, bet_type=win, ev=0.38, slip=5.00%, roi=0.844, n_bets=1538
- balanced: score=0.4257, bet_type=win, ev=0.38, slip=5.00%, roi=0.844, n_bets=1538
- stability_focus: score=0.6054, bet_type=win, ev=0.38, slip=5.00%, roi=0.844, n_bets=1538

## Regime Decision

- lookback_months: `3`
- regime_score: `44.0`
- suggested_mode: `offseason_lowrisk`
- window: `2023-11-26 ~ 2024-02-25`
- roi: `0.801`
- max_drawdown: `-0.8%`
- hit_rate: `7.5%`
- avg_odds: `9.98`
- bet_density(件/日): `22.15`
- thresholds: `winter=70.0, neutral=45.0`
