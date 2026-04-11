# Profitability Report: unified_opt_best_t67_fsd21_p44_drop_sc_prev_excuse_type_ord

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `128478`
- best_threshold: `0.38`
- best_slippage: `3.00%`
- best_roi: `1.307`
- best_n_bets: `138`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `3.051`
- best_selection_score: `0.4412`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `1.307`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.995`
- safety_margin_alpha: `+0.095`
- decision: `FAIL`

## Decision Reasons

- 件数不足: 138 < 150

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 484.67 |
| 2 | `implied_prob` | 475.33 |
| 3 | `te_trainer_cd` | 236.73 |
| 4 | `extra_eval_vs_market` | 144.27 |
| 5 | `te_jockey_cd` | 132.93 |
| 6 | `extra_eval_x_odds_rank` | 124.67 |
| 7 | `popularity` | 100.40 |
| 8 | `avg_speed_3r` | 78.47 |
| 9 | `trainer_career_starts` | 75.60 |
| 10 | `bracket_position_ratio` | 75.13 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.4412, bet_type=win, ev=0.38, slip=3.00%, roi=1.307, n_bets=138
- roi_focus: score=0.3723, bet_type=win, ev=0.38, slip=3.00%, roi=1.307, n_bets=138
- balanced: score=0.5713, bet_type=win, ev=0.38, slip=3.00%, roi=1.307, n_bets=138
- stability_focus: score=0.7473, bet_type=win, ev=0.38, slip=3.00%, roi=1.307, n_bets=138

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
