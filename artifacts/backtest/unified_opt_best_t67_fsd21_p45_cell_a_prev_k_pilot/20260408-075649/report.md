# Profitability Report: unified_opt_best_t67_fsd21_p45_cell_a_prev_k_pilot

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `128478`
- best_threshold: `0.40`
- best_slippage: `5.00%`
- best_roi: `1.309`
- best_n_bets: `129`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `2.969`
- best_selection_score: `0.4392`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `1.229`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.992`
- safety_margin_alpha: `+0.092`
- decision: `FAIL`

## Decision Reasons

- 件数不足: 129 < 150

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `implied_prob` | 464.27 |
| 2 | `log_odds` | 445.93 |
| 3 | `te_trainer_cd` | 246.20 |
| 4 | `extra_eval_x_odds_rank` | 188.40 |
| 5 | `extra_eval_vs_market` | 140.00 |
| 6 | `te_jockey_cd` | 134.27 |
| 7 | `popularity` | 98.33 |
| 8 | `bracket_position_ratio` | 85.47 |
| 9 | `odds_rank_ratio` | 81.00 |
| 10 | `avg_speed_3r` | 79.80 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.4392, bet_type=win, ev=0.40, slip=5.00%, roi=1.309, n_bets=129
- roi_focus: score=0.3705, bet_type=win, ev=0.40, slip=5.00%, roi=1.309, n_bets=129
- balanced: score=0.5630, bet_type=win, ev=0.40, slip=5.00%, roi=1.309, n_bets=129
- stability_focus: score=0.7415, bet_type=win, ev=0.40, slip=5.00%, roi=1.309, n_bets=129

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
