# Profitability Report: unified_opt_best_t82_fsd7_seed7

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `125797`
- best_threshold: `0.38`
- best_slippage: `3.00%`
- best_roi: `1.259`
- best_n_bets: `129`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `1.843`
- best_selection_score: `0.3992`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.092`
- roi_slippage_3pct: `1.259`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.987`
- safety_margin_alpha: `+0.087`
- decision: `FAIL`

## Decision Reasons

- 件数不足: 129 < 150

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `implied_prob` | 613.33 |
| 2 | `log_odds` | 561.86 |
| 3 | `te_trainer_cd` | 243.17 |
| 4 | `extra_eval_vs_market` | 170.60 |
| 5 | `extra_eval_x_odds_rank` | 146.83 |
| 6 | `interval_days` | 130.74 |
| 7 | `popularity` | 128.43 |
| 8 | `te_jockey_cd` | 126.02 |
| 9 | `odds_rank_ratio` | 103.88 |
| 10 | `trainer_career_starts` | 99.62 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.3992, bet_type=win, ev=0.38, slip=3.00%, roi=1.259, n_bets=129
- roi_focus: score=0.3257, bet_type=win, ev=0.38, slip=3.00%, roi=1.259, n_bets=129
- balanced: score=0.5328, bet_type=win, ev=0.38, slip=3.00%, roi=1.259, n_bets=129
- stability_focus: score=0.7232, bet_type=win, ev=0.38, slip=3.00%, roi=1.259, n_bets=129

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
