# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_only_reopt_roi_proxy_linear_clip40_2023_2024_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `29340`
- best_threshold: `0.38`
- best_slippage: `5.00%`
- best_roi: `0.762`
- best_n_bets: `1742`
- best_max_drawdown: `-2.3%`
- best_sharpe_ratio: `-7.360`
- best_selection_score: `0.1830`
- roi_proxy_weight_mode: `linear`
- roi_proxy_max_odds_clip: `40.00`
- roi_proxy_normalize_weights: `True`
- roi_slippage_3pct: `0.764`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.762 < 1.030
- 3%劣化時ROI不足: 0.764 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 781.33 |
| 2 | `te_trainer_cd` | 513.33 |
| 3 | `te_jockey_cd` | 437.00 |
| 4 | `implied_prob` | 435.67 |
| 5 | `extra_eval_x_odds_rank` | 376.33 |
| 6 | `trainer_career_win_rate` | 308.33 |
| 7 | `interval_days` | 299.33 |
| 8 | `best_speed_5r` | 292.00 |
| 9 | `jockey_year_starts` | 288.67 |
| 10 | `position_trend_3r` | 279.00 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1830, bet_type=win, ev=0.38, slip=5.00%, roi=0.762, n_bets=1742
- roi_focus: score=0.1387, bet_type=win, ev=0.38, slip=5.00%, roi=0.762, n_bets=1742
- balanced: score=0.4160, bet_type=win, ev=0.38, slip=5.00%, roi=0.762, n_bets=1742
- stability_focus: score=0.5877, bet_type=win, ev=0.38, slip=5.00%, roi=0.762, n_bets=1742

## Regime Decision

- lookback_months: `3`
- regime_score: `42.1`
- suggested_mode: `offseason_lowrisk`
- window: `2023-11-26 ~ 2024-02-25`
- roi: `0.787`
- max_drawdown: `-1.1%`
- hit_rate: `5.3%`
- avg_odds: `11.82`
- bet_density(件/日): `26.00`
- thresholds: `winter=70.0, neutral=45.0`
