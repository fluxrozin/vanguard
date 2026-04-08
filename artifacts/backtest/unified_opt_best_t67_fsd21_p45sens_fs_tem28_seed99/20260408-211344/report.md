# Profitability Report: unified_opt_best_t67_fsd21_p45sens_fs_tem28_seed99

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `124759`
- best_threshold: `0.38`
- best_slippage: `1.00%`
- best_roi: `1.145`
- best_n_bets: `175`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `1.545`
- best_selection_score: `0.3155`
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
| 1 | `log_odds` | 495.07 |
| 2 | `implied_prob` | 393.14 |
| 3 | `te_trainer_cd` | 222.93 |
| 4 | `extra_eval_vs_market` | 151.14 |
| 5 | `te_jockey_cd` | 149.07 |
| 6 | `extra_eval_x_odds_rank` | 136.36 |
| 7 | `popularity` | 116.57 |
| 8 | `avg_speed_3r` | 89.86 |
| 9 | `ability_vs_market` | 86.71 |
| 10 | `bracket_position_ratio` | 86.14 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.3155, bet_type=win, ev=0.38, slip=1.00%, roi=1.145, n_bets=175
- roi_focus: score=0.2304, bet_type=win, ev=0.38, slip=1.00%, roi=1.145, n_bets=175
- balanced: score=0.4860, bet_type=win, ev=0.38, slip=1.00%, roi=1.145, n_bets=175
- stability_focus: score=0.6985, bet_type=win, ev=0.38, slip=1.00%, roi=1.145, n_bets=175

## Regime Decision

- lookback_months: `3`
- regime_score: `25.0`
- suggested_mode: `offseason_lowrisk`
- window: `2025-12-09 ~ 2026-03-08`
- roi: `0.000`
- max_drawdown: `0.0%`
- hit_rate: `0.0%`
- avg_odds: `0.00`
- bet_density(件/日): `0.00`
- thresholds: `winter=70.0, neutral=45.0`
