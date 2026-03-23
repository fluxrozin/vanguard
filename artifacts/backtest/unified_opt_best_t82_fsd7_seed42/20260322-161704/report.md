# Profitability Report: unified_opt_best_t82_fsd7_seed42

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `125797`
- best_threshold: `0.36`
- best_slippage: `3.00%`
- best_roi: `1.522`
- best_n_bets: `153`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `3.028`
- best_selection_score: `0.6162`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.092`
- roi_slippage_3pct: `1.522`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.993`
- safety_margin_alpha: `+0.093`
- decision: `PASS`

## Decision Reasons

- 採用基準を満たす

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 645.95 |
| 2 | `implied_prob` | 530.55 |
| 3 | `te_trainer_cd` | 266.69 |
| 4 | `extra_eval_x_odds_rank` | 149.43 |
| 5 | `extra_eval_vs_market` | 142.60 |
| 6 | `te_jockey_cd` | 135.45 |
| 7 | `popularity` | 132.17 |
| 8 | `interval_days` | 124.43 |
| 9 | `trainer_career_starts` | 105.67 |
| 10 | `ability_vs_market` | 102.83 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.6162, bet_type=win, ev=0.36, slip=3.00%, roi=1.522, n_bets=153
- roi_focus: score=0.5691, bet_type=win, ev=0.36, slip=3.00%, roi=1.522, n_bets=153
- balanced: score=0.7113, bet_type=win, ev=0.36, slip=3.00%, roi=1.522, n_bets=153
- stability_focus: score=0.8288, bet_type=win, ev=0.36, slip=3.00%, roi=1.522, n_bets=153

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
