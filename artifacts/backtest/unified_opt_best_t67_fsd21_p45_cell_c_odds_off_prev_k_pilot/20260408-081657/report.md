# Profitability Report: unified_opt_best_t67_fsd21_p45_cell_c_odds_off_prev_k_pilot

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `128478`
- best_threshold: `0.40`
- best_slippage: `5.00%`
- best_roi: `0.710`
- best_n_bets: `455`
- best_max_drawdown: `-0.7%`
- best_sharpe_ratio: `-2.938`
- best_selection_score: `0.1966`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `0.685`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.710 < 1.030
- 3%劣化時ROI不足: 0.685 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `extra_eval_x_odds_rank` | 538.33 |
| 2 | `extra_eval_vs_market` | 482.27 |
| 3 | `ability_vs_market` | 269.60 |
| 4 | `starter_count` | 233.67 |
| 5 | `horse_show_rate` | 231.13 |
| 6 | `te_trainer_cd` | 193.13 |
| 7 | `te_jockey_cd` | 158.53 |
| 8 | `prev_position` | 99.60 |
| 9 | `bracket_position_ratio` | 98.73 |
| 10 | `jockey_year_win_rate` | 90.33 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1966, bet_type=win, ev=0.40, slip=5.00%, roi=0.710, n_bets=455
- roi_focus: score=0.0989, bet_type=win, ev=0.40, slip=5.00%, roi=0.710, n_bets=455
- balanced: score=0.3944, bet_type=win, ev=0.40, slip=5.00%, roi=0.710, n_bets=455
- stability_focus: score=0.6376, bet_type=win, ev=0.40, slip=5.00%, roi=0.710, n_bets=455

## Regime Decision

- lookback_months: `3`
- regime_score: `26.0`
- suggested_mode: `offseason_lowrisk`
- window: `2026-01-06 ~ 2026-04-05`
- roi: `0.000`
- max_drawdown: `-0.1%`
- hit_rate: `0.0%`
- avg_odds: `11.49`
- bet_density(件/日): `0.75`
- thresholds: `winter=70.0, neutral=45.0`
