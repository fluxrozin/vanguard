# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_only_reopt_2023_2024_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `29340`
- best_threshold: `0.38`
- best_slippage: `3.00%`
- best_roi: `0.635`
- best_n_bets: `164`
- best_max_drawdown: `-0.3%`
- best_sharpe_ratio: `-6.684`
- best_selection_score: `0.1976`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- roi_slippage_3pct: `0.635`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.635 < 1.030
- 3%劣化時ROI不足: 0.635 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 710.67 |
| 2 | `te_trainer_cd` | 699.00 |
| 3 | `te_jockey_cd` | 544.33 |
| 4 | `implied_prob` | 517.33 |
| 5 | `trainer_career_win_rate` | 446.00 |
| 6 | `interval_days` | 368.67 |
| 7 | `speed_trend_3r` | 359.33 |
| 8 | `jockey_year_win_rate` | 354.33 |
| 9 | `last3f_trend_3r` | 314.00 |
| 10 | `consistency_3r` | 314.00 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1976, bet_type=win, ev=0.38, slip=3.00%, roi=0.635, n_bets=164
- roi_focus: score=0.1484, bet_type=win, ev=0.38, slip=3.00%, roi=0.635, n_bets=164
- balanced: score=0.4451, bet_type=win, ev=0.38, slip=3.00%, roi=0.635, n_bets=164
- stability_focus: score=0.6412, bet_type=win, ev=0.36, slip=5.00%, roi=0.647, n_bets=149

## Regime Decision

- lookback_months: `3`
- regime_score: `39.4`
- suggested_mode: `offseason_lowrisk`
- window: `2023-11-26 ~ 2024-02-25`
- roi: `0.710`
- max_drawdown: `-0.1%`
- hit_rate: `16.2%`
- avg_odds: `4.52`
- bet_density(件/日): `2.52`
- thresholds: `winter=70.0, neutral=45.0`
