# Profitability Report: unified_opt_best_t67_fsd21_seed42

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `125797`
- best_threshold: `0.34`
- best_slippage: `3.00%`
- best_roi: `1.381`
- best_n_bets: `170`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `3.976`
- best_selection_score: `0.5041`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `1.381`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.992`
- safety_margin_alpha: `+0.092`
- decision: `PASS`

## Decision Reasons

- 採用基準を満たす

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `implied_prob` | 459.21 |
| 2 | `log_odds` | 449.29 |
| 3 | `te_trainer_cd` | 243.29 |
| 4 | `extra_eval_vs_market` | 148.86 |
| 5 | `te_jockey_cd` | 134.64 |
| 6 | `extra_eval_x_odds_rank` | 102.29 |
| 7 | `popularity` | 101.21 |
| 8 | `odds_rank_ratio` | 93.93 |
| 9 | `prev_speed_nishida` | 75.93 |
| 10 | `avg_speed_3r` | 75.79 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.5041, bet_type=win, ev=0.34, slip=3.00%, roi=1.381, n_bets=170
- roi_focus: score=0.4428, bet_type=win, ev=0.34, slip=3.00%, roi=1.381, n_bets=170
- balanced: score=0.6272, bet_type=win, ev=0.34, slip=3.00%, roi=1.381, n_bets=170
- stability_focus: score=0.7802, bet_type=win, ev=0.34, slip=3.00%, roi=1.381, n_bets=170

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
