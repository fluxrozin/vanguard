# Profitability Report: unified_opt_best_t67_fsd21_p45sens_fs_seed314

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `128478`
- best_threshold: `0.38`
- best_slippage: `1.00%`
- best_roi: `1.099`
- best_n_bets: `173`
- best_max_drawdown: `-0.2%`
- best_sharpe_ratio: `1.141`
- best_selection_score: `0.2788`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `0.000`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- 3%劣化時ROI不足: 0.000 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 510.93 |
| 2 | `implied_prob` | 446.33 |
| 3 | `te_trainer_cd` | 238.67 |
| 4 | `te_jockey_cd` | 139.60 |
| 5 | `extra_eval_vs_market` | 132.27 |
| 6 | `extra_eval_x_odds_rank` | 117.40 |
| 7 | `popularity` | 109.80 |
| 8 | `avg_speed_3r` | 80.20 |
| 9 | `bracket_position_ratio` | 78.93 |
| 10 | `jockey_year_win_rate` | 77.47 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.2788, bet_type=win, ev=0.38, slip=1.00%, roi=1.099, n_bets=173
- roi_focus: score=0.1892, bet_type=win, ev=0.38, slip=1.00%, roi=1.099, n_bets=173
- balanced: score=0.4584, bet_type=win, ev=0.38, slip=1.00%, roi=1.099, n_bets=173
- stability_focus: score=0.6820, bet_type=win, ev=0.38, slip=1.00%, roi=1.099, n_bets=173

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
