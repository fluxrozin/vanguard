# Profitability Report: diverse_c02_d1_ridge_et

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `129523`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.881`
- best_n_bets: `32`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `-1.133`
- best_selection_score: `0.1604`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `0.881`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.881 < 1.030
- 3%劣化時ROI不足: 0.881 < 1.000
- 件数不足: 32 < 150

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 485.40 |
| 2 | `implied_prob` | 419.27 |
| 3 | `te_trainer_cd` | 229.47 |
| 4 | `extra_eval_vs_market` | 156.13 |
| 5 | `extra_eval_x_odds_rank` | 148.47 |
| 6 | `te_jockey_cd` | 143.80 |
| 7 | `popularity` | 122.07 |
| 8 | `ability_vs_market` | 84.47 |
| 9 | `avg_speed_3r` | 79.33 |
| 10 | `turn_vs_overall` | 74.93 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1604, bet_type=win, ev=0.30, slip=3.00%, roi=0.881, n_bets=32
- roi_focus: score=0.0606, bet_type=win, ev=0.30, slip=3.00%, roi=0.881, n_bets=32
- balanced: score=0.2815, bet_type=win, ev=0.30, slip=3.00%, roi=0.881, n_bets=32
- stability_focus: score=0.5703, bet_type=win, ev=0.30, slip=3.00%, roi=0.881, n_bets=32

## Regime Decision

- lookback_months: `3`
- regime_score: `25.1`
- suggested_mode: `offseason_lowrisk`
- window: `2026-01-13 ~ 2026-04-12`
- roi: `0.000`
- max_drawdown: `0.0%`
- hit_rate: `0.0%`
- avg_odds: `3.01`
- bet_density(件/日): `0.04`
- thresholds: `winter=70.0, neutral=45.0`
