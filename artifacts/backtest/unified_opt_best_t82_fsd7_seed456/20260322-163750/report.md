# Profitability Report: unified_opt_best_t82_fsd7_seed456

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `125797`
- best_threshold: `0.32`
- best_slippage: `5.00%`
- best_roi: `1.156`
- best_n_bets: `171`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `1.074`
- best_selection_score: `0.3233`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.092`
- roi_slippage_3pct: `1.065`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.964`
- safety_margin_alpha: `+0.064`
- decision: `PASS`

## Decision Reasons

- 採用基準を満たす

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 585.17 |
| 2 | `implied_prob` | 575.71 |
| 3 | `te_trainer_cd` | 261.55 |
| 4 | `popularity` | 151.02 |
| 5 | `te_jockey_cd` | 149.00 |
| 6 | `extra_eval_vs_market` | 141.98 |
| 7 | `interval_days` | 122.33 |
| 8 | `extra_eval_x_odds_rank` | 120.83 |
| 9 | `trainer_career_starts` | 99.10 |
| 10 | `consistency_3r` | 95.71 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.3233, bet_type=win, ev=0.32, slip=5.00%, roi=1.156, n_bets=171
- roi_focus: score=0.2396, bet_type=win, ev=0.32, slip=5.00%, roi=1.156, n_bets=171
- balanced: score=0.4915, bet_type=win, ev=0.32, slip=5.00%, roi=1.156, n_bets=171
- stability_focus: score=0.7003, bet_type=win, ev=0.32, slip=5.00%, roi=1.156, n_bets=171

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
