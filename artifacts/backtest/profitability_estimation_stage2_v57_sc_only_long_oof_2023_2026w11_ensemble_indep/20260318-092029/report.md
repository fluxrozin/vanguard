# Profitability Report: profitability_estimation_stage2_v57_sc_only_long_oof_2023_2026w11_ensemble_indep

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `125797`
- best_threshold: `0.36`
- best_slippage: `3.00%`
- best_roi: `0.815`
- best_n_bets: `756`
- best_max_drawdown: `-0.8%`
- best_sharpe_ratio: `-2.765`
- best_selection_score: `0.1942`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- roi_slippage_3pct: `0.815`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.815 < 1.030
- 3%劣化時ROI不足: 0.815 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `consistency_3r` | 444.70 |
| 2 | `trainer_career_starts` | 431.10 |
| 3 | `trainer_career_win_rate` | 418.90 |
| 4 | `log_odds` | 417.80 |
| 5 | `te_trainer_cd` | 417.70 |
| 6 | `weight_change_rate` | 417.00 |
| 7 | `speed_trend_3r` | 402.00 |
| 8 | `avg_speed_3r` | 398.10 |
| 9 | `last3f_trend_3r` | 394.80 |
| 10 | `burden_ratio` | 391.50 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1942, bet_type=win, ev=0.36, slip=3.00%, roi=0.815, n_bets=756
- roi_focus: score=0.0981, bet_type=win, ev=0.36, slip=3.00%, roi=0.815, n_bets=756
- balanced: score=0.3904, bet_type=win, ev=0.36, slip=3.00%, roi=0.815, n_bets=756
- stability_focus: score=0.6289, bet_type=win, ev=0.36, slip=3.00%, roi=0.815, n_bets=756

## Regime Decision

- lookback_months: `3`
- regime_score: `40.1`
- suggested_mode: `offseason_lowrisk`
- window: `2025-12-16 ~ 2026-03-15`
- roi: `0.692`
- max_drawdown: `-0.0%`
- hit_rate: `20.8%`
- avg_odds: `4.11`
- bet_density(件/日): `0.86`
- thresholds: `winter=70.0, neutral=45.0`
