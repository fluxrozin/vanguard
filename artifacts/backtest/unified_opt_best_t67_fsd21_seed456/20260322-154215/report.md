# Profitability Report: unified_opt_best_t67_fsd21_seed456

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `125797`
- best_threshold: `0.36`
- best_slippage: `5.00%`
- best_roi: `1.356`
- best_n_bets: `114`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `3.655`
- best_selection_score: `0.4718`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `1.323`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.990`
- safety_margin_alpha: `+0.090`
- decision: `FAIL`

## Decision Reasons

- 件数不足: 114 < 150

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 507.43 |
| 2 | `implied_prob` | 472.64 |
| 3 | `te_trainer_cd` | 240.43 |
| 4 | `te_jockey_cd` | 149.36 |
| 5 | `extra_eval_vs_market` | 120.21 |
| 6 | `extra_eval_x_odds_rank` | 105.71 |
| 7 | `trainer_career_starts` | 84.21 |
| 8 | `avg_speed_3r` | 81.43 |
| 9 | `bracket_position_ratio` | 72.00 |
| 10 | `ability_vs_market` | 69.43 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.4718, bet_type=win, ev=0.36, slip=5.00%, roi=1.356, n_bets=114
- roi_focus: score=0.4082, bet_type=win, ev=0.36, slip=5.00%, roi=1.356, n_bets=114
- balanced: score=0.5825, bet_type=win, ev=0.34, slip=5.00%, roi=1.340, n_bets=130
- stability_focus: score=0.7529, bet_type=win, ev=0.30, slip=5.00%, roi=1.307, n_bets=177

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
