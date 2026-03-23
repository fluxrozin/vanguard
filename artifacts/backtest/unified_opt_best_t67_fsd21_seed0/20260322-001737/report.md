# Profitability Report: unified_opt_best_t67_fsd21_seed0

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `125797`
- best_threshold: `0.40`
- best_slippage: `5.00%`
- best_roi: `1.345`
- best_n_bets: `106`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `3.016`
- best_selection_score: `0.4607`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `1.246`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.988`
- safety_margin_alpha: `+0.088`
- decision: `FAIL`

## Decision Reasons

- 件数不足: 106 < 150

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 467.43 |
| 2 | `implied_prob` | 416.86 |
| 3 | `te_trainer_cd` | 235.07 |
| 4 | `extra_eval_vs_market` | 152.36 |
| 5 | `te_jockey_cd` | 137.71 |
| 6 | `extra_eval_x_odds_rank` | 129.07 |
| 7 | `popularity` | 122.86 |
| 8 | `turn_vs_overall` | 79.21 |
| 9 | `bracket_position_ratio` | 75.86 |
| 10 | `avg_speed_3r` | 74.93 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.4607, bet_type=win, ev=0.40, slip=5.00%, roi=1.345, n_bets=106
- roi_focus: score=0.3958, bet_type=win, ev=0.40, slip=5.00%, roi=1.345, n_bets=106
- balanced: score=0.5617, bet_type=win, ev=0.40, slip=5.00%, roi=1.345, n_bets=106
- stability_focus: score=0.7384, bet_type=win, ev=0.40, slip=5.00%, roi=1.345, n_bets=106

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
