# Profitability Report: unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off_prev_k_pilot

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `128478`
- best_threshold: `0.40`
- best_slippage: `5.00%`
- best_roi: `0.784`
- best_n_bets: `446`
- best_max_drawdown: `-0.5%`
- best_sharpe_ratio: `-2.129`
- best_selection_score: `0.1975`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `0.736`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.784 < 1.030
- 3%劣化時ROI不足: 0.736 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `extra_eval_x_odds_rank` | 548.00 |
| 2 | `extra_eval_vs_market` | 464.20 |
| 3 | `ability_vs_market` | 299.80 |
| 4 | `horse_show_rate` | 272.53 |
| 5 | `starter_count` | 239.40 |
| 6 | `te_trainer_cd` | 206.47 |
| 7 | `te_jockey_cd` | 157.60 |
| 8 | `bracket_position_ratio` | 119.80 |
| 9 | `prev_position` | 114.20 |
| 10 | `jockey_year_win_rate` | 102.47 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1975, bet_type=win, ev=0.40, slip=5.00%, roi=0.784, n_bets=446
- roi_focus: score=0.0992, bet_type=win, ev=0.40, slip=5.00%, roi=0.784, n_bets=446
- balanced: score=0.3959, bet_type=win, ev=0.40, slip=5.00%, roi=0.784, n_bets=446
- stability_focus: score=0.6409, bet_type=win, ev=0.40, slip=5.00%, roi=0.784, n_bets=446

## Regime Decision

- lookback_months: `3`
- regime_score: `29.0`
- suggested_mode: `offseason_lowrisk`
- window: `2026-01-06 ~ 2026-04-05`
- roi: `0.413`
- max_drawdown: `-0.1%`
- hit_rate: `4.3%`
- avg_odds: `11.17`
- bet_density(件/日): `0.82`
- thresholds: `winter=70.0, neutral=45.0`
