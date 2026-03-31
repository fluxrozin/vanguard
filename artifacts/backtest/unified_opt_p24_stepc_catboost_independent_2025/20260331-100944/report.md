# Profitability Report: unified_opt_p24_stepc_catboost_independent_2025

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `115633`
- best_threshold: `0.34`
- best_slippage: `3.00%`
- best_roi: `1.381`
- best_n_bets: `170`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `3.976`
- best_selection_score: `0.5043`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `1.381`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.996`
- safety_margin_alpha: `+0.096`
- decision: `PASS`

## Decision Reasons

- 採用基準を満たす

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `implied_prob` | 452.23 |
| 2 | `log_odds` | 441.46 |
| 3 | `te_trainer_cd` | 246.46 |
| 4 | `extra_eval_vs_market` | 149.54 |
| 5 | `te_jockey_cd` | 138.15 |
| 6 | `extra_eval_x_odds_rank` | 99.92 |
| 7 | `popularity` | 98.69 |
| 8 | `odds_rank_ratio` | 92.31 |
| 9 | `prev_speed_nishida` | 76.00 |
| 10 | `trainer_career_starts` | 75.46 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.5043, bet_type=win, ev=0.34, slip=3.00%, roi=1.381, n_bets=170
- roi_focus: score=0.4429, bet_type=win, ev=0.34, slip=3.00%, roi=1.381, n_bets=170
- balanced: score=0.6277, bet_type=win, ev=0.34, slip=3.00%, roi=1.381, n_bets=170
- stability_focus: score=0.7812, bet_type=win, ev=0.34, slip=3.00%, roi=1.381, n_bets=170

## Regime Decision

- lookback_months: `3`
- regime_score: `25.0`
- suggested_mode: `offseason_lowrisk`
- window: `2025-09-29 ~ 2025-12-28`
- roi: `0.000`
- max_drawdown: `0.0%`
- hit_rate: `0.0%`
- avg_odds: `0.00`
- bet_density(件/日): `0.00`
- thresholds: `winter=70.0, neutral=45.0`
