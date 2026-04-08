# Profitability Report: unified_opt_best_t67_fsd21_p45_cell_c_odds_off

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `128478`
- best_threshold: `0.40`
- best_slippage: `5.00%`
- best_roi: `0.734`
- best_n_bets: `418`
- best_max_drawdown: `-0.5%`
- best_sharpe_ratio: `-2.580`
- best_selection_score: `0.1973`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `0.740`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.734 < 1.030
- 3%劣化時ROI不足: 0.740 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `extra_eval_x_odds_rank` | 554.67 |
| 2 | `extra_eval_vs_market` | 469.07 |
| 3 | `ability_vs_market` | 294.47 |
| 4 | `horse_show_rate` | 258.27 |
| 5 | `starter_count` | 249.60 |
| 6 | `te_trainer_cd` | 211.33 |
| 7 | `te_jockey_cd` | 156.93 |
| 8 | `bracket_position_ratio` | 108.40 |
| 9 | `prev_position` | 102.87 |
| 10 | `prev_speed_nishida` | 89.60 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1973, bet_type=win, ev=0.40, slip=5.00%, roi=0.734, n_bets=418
- roi_focus: score=0.0991, bet_type=win, ev=0.40, slip=5.00%, roi=0.734, n_bets=418
- balanced: score=0.3955, bet_type=win, ev=0.40, slip=5.00%, roi=0.734, n_bets=418
- stability_focus: score=0.6402, bet_type=win, ev=0.40, slip=5.00%, roi=0.734, n_bets=418

## Regime Decision

- lookback_months: `3`
- regime_score: `25.7`
- suggested_mode: `offseason_lowrisk`
- window: `2026-01-06 ~ 2026-04-05`
- roi: `0.000`
- max_drawdown: `-0.1%`
- hit_rate: `0.0%`
- avg_odds: `11.95`
- bet_density(件/日): `0.54`
- thresholds: `winter=70.0, neutral=45.0`
