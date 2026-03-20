# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_only_long_oof_2023_2026w11_rank_aux_w010_odds_tight_ev_mix

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `125797`
- best_threshold: `0.40`
- best_slippage: `5.00%`
- best_roi: `0.858`
- best_n_bets: `549`
- best_max_drawdown: `-0.5%`
- best_sharpe_ratio: `-1.862`
- best_selection_score: `0.1961`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.100`
- roi_slippage_3pct: `0.851`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.858 < 1.030
- 3%劣化時ROI不足: 0.851 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `consistency_3r` | 386.70 |
| 2 | `trainer_career_starts` | 376.20 |
| 3 | `log_odds` | 373.90 |
| 4 | `te_trainer_cd` | 367.90 |
| 5 | `trainer_career_win_rate` | 365.40 |
| 6 | `last3f_trend_3r` | 364.00 |
| 7 | `sire_distance_aptitude` | 362.30 |
| 8 | `speed_trend_3r` | 359.10 |
| 9 | `avg_speed_3r` | 351.40 |
| 10 | `weight_change_rate` | 344.90 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1961, bet_type=win, ev=0.40, slip=5.00%, roi=0.858, n_bets=549
- roi_focus: score=0.0987, bet_type=win, ev=0.40, slip=5.00%, roi=0.858, n_bets=549
- balanced: score=0.3935, bet_type=win, ev=0.40, slip=5.00%, roi=0.858, n_bets=549
- stability_focus: score=0.6357, bet_type=win, ev=0.40, slip=5.00%, roi=0.858, n_bets=549

## Regime Decision

- lookback_months: `3`
- regime_score: `33.7`
- suggested_mode: `offseason_lowrisk`
- window: `2025-12-16 ~ 2026-03-15`
- roi: `0.450`
- max_drawdown: `-0.0%`
- hit_rate: `12.5%`
- avg_odds: `3.59`
- bet_density(件/日): `0.29`
- thresholds: `winter=70.0, neutral=45.0`
