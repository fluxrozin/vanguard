# Profitability Report: unified_opt_phase_b_best_t67_local_seed0

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `125797`
- best_threshold: `0.40`
- best_slippage: `5.00%`
- best_roi: `1.230`
- best_n_bets: `141`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `2.506`
- best_selection_score: `0.3798`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.068`
- roi_slippage_3pct: `1.180`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.995`
- safety_margin_alpha: `+0.095`
- decision: `FAIL`

## Decision Reasons

- 件数不足: 141 < 150

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 507.64 |
| 2 | `implied_prob` | 423.79 |
| 3 | `te_trainer_cd` | 286.14 |
| 4 | `te_jockey_cd` | 181.43 |
| 5 | `extra_eval_vs_market` | 149.50 |
| 6 | `trainer_career_win_rate` | 105.86 |
| 7 | `extra_eval_x_odds_rank` | 103.79 |
| 8 | `consistency_3r` | 98.64 |
| 9 | `interval_days` | 98.29 |
| 10 | `bracket_position_ratio` | 93.21 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.3798, bet_type=win, ev=0.40, slip=5.00%, roi=1.230, n_bets=141
- roi_focus: score=0.3035, bet_type=win, ev=0.40, slip=5.00%, roi=1.230, n_bets=141
- balanced: score=0.5272, bet_type=win, ev=0.40, slip=5.00%, roi=1.230, n_bets=141
- stability_focus: score=0.7207, bet_type=win, ev=0.40, slip=5.00%, roi=1.230, n_bets=141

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
