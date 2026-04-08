# Profitability Report: unified_opt_best_t67_fsd21_p45sens_seed21

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `128478`
- best_threshold: `0.40`
- best_slippage: `5.00%`
- best_roi: `1.220`
- best_n_bets: `123`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `2.045`
- best_selection_score: `0.3659`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `1.189`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.996`
- safety_margin_alpha: `+0.096`
- decision: `FAIL`

## Decision Reasons

- 件数不足: 123 < 150

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 472.80 |
| 2 | `implied_prob` | 413.13 |
| 3 | `te_trainer_cd` | 227.73 |
| 4 | `extra_eval_x_odds_rank` | 156.67 |
| 5 | `extra_eval_vs_market` | 138.33 |
| 6 | `te_jockey_cd` | 129.60 |
| 7 | `popularity` | 120.53 |
| 8 | `ability_vs_market` | 105.33 |
| 9 | `odds_rank_ratio` | 97.20 |
| 10 | `avg_speed_3r` | 73.87 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.3659, bet_type=win, ev=0.40, slip=5.00%, roi=1.220, n_bets=123
- roi_focus: score=0.2883, bet_type=win, ev=0.40, slip=5.00%, roi=1.220, n_bets=123
- balanced: score=0.5217, bet_type=win, ev=0.40, slip=1.00%, roi=1.205, n_bets=171
- stability_focus: score=0.7192, bet_type=win, ev=0.40, slip=1.00%, roi=1.205, n_bets=171

## Regime Decision

- lookback_months: `3`
- regime_score: `25.0`
- suggested_mode: `offseason_lowrisk`
- window: `2026-01-06 ~ 2026-04-05`
- roi: `0.000`
- max_drawdown: `0.0%`
- hit_rate: `0.0%`
- avg_odds: `0.00`
- bet_density(件/日): `0.00`
- thresholds: `winter=70.0, neutral=45.0`
