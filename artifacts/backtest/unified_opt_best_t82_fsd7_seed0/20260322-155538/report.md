# Profitability Report: unified_opt_best_t82_fsd7_seed0

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `125797`
- best_threshold: `0.40`
- best_slippage: `5.00%`
- best_roi: `1.234`
- best_n_bets: `94`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `1.759`
- best_selection_score: `0.3677`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.092`
- roi_slippage_3pct: `0.999`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.969`
- safety_margin_alpha: `+0.069`
- decision: `FAIL`

## Decision Reasons

- 3%劣化時ROI不足: 0.999 < 1.000
- 件数不足: 94 < 150

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 615.81 |
| 2 | `implied_prob` | 575.88 |
| 3 | `te_trainer_cd` | 248.38 |
| 4 | `extra_eval_vs_market` | 169.50 |
| 5 | `extra_eval_x_odds_rank` | 154.67 |
| 6 | `te_jockey_cd` | 150.17 |
| 7 | `popularity` | 118.24 |
| 8 | `interval_days` | 112.71 |
| 9 | `trainer_career_starts` | 96.24 |
| 10 | `turn_vs_overall` | 93.38 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.3677, bet_type=win, ev=0.40, slip=5.00%, roi=1.234, n_bets=94
- roi_focus: score=0.2917, bet_type=win, ev=0.40, slip=5.00%, roi=1.234, n_bets=94
- balanced: score=0.4831, bet_type=win, ev=0.40, slip=5.00%, roi=1.234, n_bets=94
- stability_focus: score=0.6916, bet_type=win, ev=0.40, slip=5.00%, roi=1.234, n_bets=94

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
