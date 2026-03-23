# Profitability Report: unified_opt_best_t82_fsd7_seed123

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `125797`
- best_threshold: `0.40`
- best_slippage: `5.00%`
- best_roi: `1.371`
- best_n_bets: `105`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `2.621`
- best_selection_score: `0.4811`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.092`
- roi_slippage_3pct: `1.256`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.987`
- safety_margin_alpha: `+0.087`
- decision: `FAIL`

## Decision Reasons

- 件数不足: 105 < 150

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `implied_prob` | 580.90 |
| 2 | `log_odds` | 496.00 |
| 3 | `te_trainer_cd` | 256.40 |
| 4 | `extra_eval_vs_market` | 198.33 |
| 5 | `extra_eval_x_odds_rank` | 192.48 |
| 6 | `popularity` | 165.45 |
| 7 | `te_jockey_cd` | 131.76 |
| 8 | `interval_days` | 127.69 |
| 9 | `ability_vs_market` | 117.48 |
| 10 | `odds_rank_ratio` | 103.05 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.4811, bet_type=win, ev=0.40, slip=5.00%, roi=1.371, n_bets=105
- roi_focus: score=0.4189, bet_type=win, ev=0.40, slip=5.00%, roi=1.371, n_bets=105
- balanced: score=0.5961, bet_type=win, ev=0.36, slip=5.00%, roi=1.332, n_bets=149
- stability_focus: score=0.7614, bet_type=win, ev=0.36, slip=5.00%, roi=1.332, n_bets=149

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
