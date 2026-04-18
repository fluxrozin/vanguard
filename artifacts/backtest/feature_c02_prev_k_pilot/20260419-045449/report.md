# Profitability Report: feature_c02_prev_k_pilot

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `129523`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `1.047`
- best_n_bets: `239`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `0.601`
- best_selection_score: `0.2368`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `1.047`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `PASS`

## Decision Reasons

- 採用基準を満たす

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `implied_prob` | 494.27 |
| 2 | `log_odds` | 433.13 |
| 3 | `te_trainer_cd` | 247.33 |
| 4 | `extra_eval_vs_market` | 143.07 |
| 5 | `te_jockey_cd` | 136.13 |
| 6 | `extra_eval_x_odds_rank` | 102.87 |
| 7 | `popularity` | 91.53 |
| 8 | `avg_speed_3r` | 79.87 |
| 9 | `bracket_position_ratio` | 74.07 |
| 10 | `trainer_career_starts` | 70.60 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.2368, bet_type=win, ev=0.30, slip=3.00%, roi=1.047, n_bets=239
- roi_focus: score=0.1419, bet_type=win, ev=0.30, slip=3.00%, roi=1.047, n_bets=239
- balanced: score=0.4269, bet_type=win, ev=0.30, slip=3.00%, roi=1.047, n_bets=239
- stability_focus: score=0.6637, bet_type=win, ev=0.30, slip=3.00%, roi=1.047, n_bets=239

## Regime Decision

- lookback_months: `3`
- regime_score: `25.0`
- suggested_mode: `offseason_lowrisk`
- window: `2026-01-13 ~ 2026-04-12`
- roi: `0.000`
- max_drawdown: `0.0%`
- hit_rate: `0.0%`
- avg_odds: `0.00`
- bet_density(件/日): `0.00`
- thresholds: `winter=70.0, neutral=45.0`
