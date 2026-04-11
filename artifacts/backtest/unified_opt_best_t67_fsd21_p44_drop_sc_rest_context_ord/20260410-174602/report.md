# Profitability Report: unified_opt_best_t67_fsd21_p44_drop_sc_rest_context_ord

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `128478`
- best_threshold: `0.38`
- best_slippage: `5.00%`
- best_roi: `1.354`
- best_n_bets: `117`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `3.529`
- best_selection_score: `0.4715`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `1.288`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.994`
- safety_margin_alpha: `+0.094`
- decision: `FAIL`

## Decision Reasons

- 件数不足: 117 < 150

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 487.27 |
| 2 | `implied_prob` | 475.20 |
| 3 | `te_trainer_cd` | 237.87 |
| 4 | `extra_eval_vs_market` | 142.93 |
| 5 | `te_jockey_cd` | 133.73 |
| 6 | `extra_eval_x_odds_rank` | 124.93 |
| 7 | `popularity` | 100.80 |
| 8 | `avg_speed_3r` | 78.73 |
| 9 | `trainer_career_starts` | 75.20 |
| 10 | `bracket_position_ratio` | 75.07 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.4715, bet_type=win, ev=0.38, slip=5.00%, roi=1.354, n_bets=117
- roi_focus: score=0.4073, bet_type=win, ev=0.38, slip=5.00%, roi=1.354, n_bets=117
- balanced: score=0.5783, bet_type=win, ev=0.38, slip=5.00%, roi=1.354, n_bets=117
- stability_focus: score=0.7496, bet_type=win, ev=0.38, slip=5.00%, roi=1.354, n_bets=117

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
