# Profitability Report: unified_opt_best_t67_fsd21_p45sens_fs_seed7

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `128478`
- best_threshold: `0.38`
- best_slippage: `1.00%`
- best_roi: `1.229`
- best_n_bets: `157`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `2.436`
- best_selection_score: `0.3829`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `0.000`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- 3%劣化時ROI不足: 0.000 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `implied_prob` | 513.20 |
| 2 | `log_odds` | 434.87 |
| 3 | `te_trainer_cd` | 230.53 |
| 4 | `extra_eval_vs_market` | 157.20 |
| 5 | `extra_eval_x_odds_rank` | 134.13 |
| 6 | `te_jockey_cd` | 133.60 |
| 7 | `popularity` | 101.73 |
| 8 | `avg_speed_3r` | 79.27 |
| 9 | `bracket_position_ratio` | 75.87 |
| 10 | `odds_rank_ratio` | 72.53 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.3829, bet_type=win, ev=0.38, slip=1.00%, roi=1.229, n_bets=157
- roi_focus: score=0.3062, bet_type=win, ev=0.38, slip=1.00%, roi=1.229, n_bets=157
- balanced: score=0.5367, bet_type=win, ev=0.38, slip=1.00%, roi=1.229, n_bets=157
- stability_focus: score=0.7284, bet_type=win, ev=0.38, slip=1.00%, roi=1.229, n_bets=157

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
