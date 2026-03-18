# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_only_long_oof_2023_2026w11_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `125797`
- best_threshold: `0.38`
- best_slippage: `5.00%`
- best_roi: `0.733`
- best_n_bets: `671`
- best_max_drawdown: `-1.0%`
- best_sharpe_ratio: `-3.706`
- best_selection_score: `0.1922`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- roi_slippage_3pct: `0.746`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.733 < 1.030
- 3%劣化時ROI不足: 0.746 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `trainer_career_starts` | 470.80 |
| 2 | `consistency_3r` | 459.00 |
| 3 | `te_trainer_cd` | 444.70 |
| 4 | `trainer_career_win_rate` | 436.50 |
| 5 | `last3f_trend_3r` | 420.80 |
| 6 | `prev_speed_nishida` | 410.30 |
| 7 | `log_odds` | 408.90 |
| 8 | `avg_speed_3r` | 408.90 |
| 9 | `interval_days` | 399.30 |
| 10 | `speed_trend_3r` | 398.60 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1922, bet_type=win, ev=0.38, slip=5.00%, roi=0.733, n_bets=671
- roi_focus: score=0.0974, bet_type=win, ev=0.38, slip=5.00%, roi=0.733, n_bets=671
- balanced: score=0.3870, bet_type=win, ev=0.38, slip=5.00%, roi=0.733, n_bets=671
- stability_focus: score=0.6214, bet_type=win, ev=0.38, slip=5.00%, roi=0.733, n_bets=671

## Regime Decision

- lookback_months: `3`
- regime_score: `41.9`
- suggested_mode: `offseason_lowrisk`
- window: `2025-12-16 ~ 2026-03-15`
- roi: `0.819`
- max_drawdown: `-0.0%`
- hit_rate: `23.8%`
- avg_odds: `3.59`
- bet_density(件/日): `0.75`
- thresholds: `winter=70.0, neutral=45.0`
