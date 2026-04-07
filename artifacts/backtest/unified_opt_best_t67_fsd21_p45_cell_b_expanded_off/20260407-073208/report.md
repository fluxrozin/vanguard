# Profitability Report: unified_opt_best_t67_fsd21_p45_cell_b_expanded_off

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `128478`
- best_threshold: `0.38`
- best_slippage: `5.00%`
- best_roi: `1.259`
- best_n_bets: `129`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `2.676`
- best_selection_score: `0.3996`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `1.194`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.994`
- safety_margin_alpha: `+0.094`
- decision: `FAIL`

## Decision Reasons

- 件数不足: 129 < 150

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `implied_prob` | 522.67 |
| 2 | `log_odds` | 444.13 |
| 3 | `te_trainer_cd` | 236.53 |
| 4 | `extra_eval_x_odds_rank` | 144.27 |
| 5 | `te_jockey_cd` | 144.07 |
| 6 | `extra_eval_vs_market` | 125.00 |
| 7 | `avg_speed_3r` | 88.60 |
| 8 | `popularity` | 87.07 |
| 9 | `odds_rank_ratio` | 84.87 |
| 10 | `bracket_position_ratio` | 82.40 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.3996, bet_type=win, ev=0.38, slip=5.00%, roi=1.259, n_bets=129
- roi_focus: score=0.3266, bet_type=win, ev=0.40, slip=5.00%, roi=1.266, n_bets=112
- balanced: score=0.5335, bet_type=win, ev=0.38, slip=5.00%, roi=1.259, n_bets=129
- stability_focus: score=0.7248, bet_type=win, ev=0.38, slip=5.00%, roi=1.259, n_bets=129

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
