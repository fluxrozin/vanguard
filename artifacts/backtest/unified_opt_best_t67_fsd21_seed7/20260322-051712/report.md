# Profitability Report: unified_opt_best_t67_fsd21_seed7

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `125797`
- best_threshold: `0.40`
- best_slippage: `5.00%`
- best_roi: `1.366`
- best_n_bets: `95`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `3.431`
- best_selection_score: `0.4740`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `1.313`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.990`
- safety_margin_alpha: `+0.090`
- decision: `FAIL`

## Decision Reasons

- 件数不足: 95 < 150

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 490.14 |
| 2 | `implied_prob` | 453.14 |
| 3 | `te_trainer_cd` | 228.79 |
| 4 | `te_jockey_cd` | 138.00 |
| 5 | `extra_eval_vs_market` | 128.36 |
| 6 | `avg_speed_3r` | 92.21 |
| 7 | `popularity` | 90.00 |
| 8 | `extra_eval_x_odds_rank` | 87.79 |
| 9 | `ability_vs_market` | 83.00 |
| 10 | `jockey_year_win_rate` | 79.21 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.4740, bet_type=win, ev=0.40, slip=5.00%, roi=1.366, n_bets=95
- roi_focus: score=0.4111, bet_type=win, ev=0.40, slip=5.00%, roi=1.366, n_bets=95
- balanced: score=0.5636, bet_type=win, ev=0.40, slip=5.00%, roi=1.366, n_bets=95
- stability_focus: score=0.7390, bet_type=win, ev=0.40, slip=5.00%, roi=1.366, n_bets=95

## Regime Decision

- lookback_months: `3`
- regime_score: `25.0`
- suggested_mode: `offseason_lowrisk`
- window: `2025-12-16 ~ 2026-03-15`
- roi: `0.000`
- max_drawdown: `0.0%`
- hit_rate: `0.0%`
- avg_odds: `0.00`
- bet_density(件/日): `0.00`
- thresholds: `winter=70.0, neutral=45.0`
