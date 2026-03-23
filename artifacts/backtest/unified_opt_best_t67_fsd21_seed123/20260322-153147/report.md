# Profitability Report: unified_opt_best_t67_fsd21_seed123

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `125797`
- best_threshold: `0.38`
- best_slippage: `5.00%`
- best_roi: `1.266`
- best_n_bets: `128`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `2.641`
- best_selection_score: `0.4046`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `1.179`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.986`
- safety_margin_alpha: `+0.086`
- decision: `FAIL`

## Decision Reasons

- 件数不足: 128 < 150

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 436.07 |
| 2 | `implied_prob` | 427.29 |
| 3 | `te_trainer_cd` | 229.93 |
| 4 | `extra_eval_vs_market` | 195.50 |
| 5 | `te_jockey_cd` | 138.29 |
| 6 | `extra_eval_x_odds_rank` | 132.21 |
| 7 | `popularity` | 131.64 |
| 8 | `trainer_career_starts` | 82.36 |
| 9 | `jockey_year_win_rate` | 79.00 |
| 10 | `avg_speed_3r` | 75.64 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.4046, bet_type=win, ev=0.38, slip=5.00%, roi=1.266, n_bets=128
- roi_focus: score=0.3315, bet_type=win, ev=0.38, slip=5.00%, roi=1.266, n_bets=128
- balanced: score=0.5364, bet_type=win, ev=0.38, slip=5.00%, roi=1.266, n_bets=128
- stability_focus: score=0.7262, bet_type=win, ev=0.38, slip=5.00%, roi=1.266, n_bets=128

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
