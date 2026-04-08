# Profitability Report: unified_opt_best_t67_fsd21_p45sens_fs_tem28_seed2024

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `124759`
- best_threshold: `0.38`
- best_slippage: `1.00%`
- best_roi: `1.159`
- best_n_bets: `153`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `1.763`
- best_selection_score: `0.3270`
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
| 1 | `log_odds` | 510.50 |
| 2 | `implied_prob` | 432.71 |
| 3 | `te_trainer_cd` | 235.29 |
| 4 | `te_jockey_cd` | 145.07 |
| 5 | `extra_eval_vs_market` | 137.00 |
| 6 | `extra_eval_x_odds_rank` | 130.07 |
| 7 | `popularity` | 85.14 |
| 8 | `trainer_career_starts` | 75.64 |
| 9 | `bracket_position_ratio` | 73.36 |
| 10 | `jockey_year_win_rate` | 72.86 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.3270, bet_type=win, ev=0.38, slip=1.00%, roi=1.159, n_bets=153
- roi_focus: score=0.2433, bet_type=win, ev=0.38, slip=1.00%, roi=1.159, n_bets=153
- balanced: score=0.4947, bet_type=win, ev=0.38, slip=1.00%, roi=1.159, n_bets=153
- stability_focus: score=0.7036, bet_type=win, ev=0.38, slip=1.00%, roi=1.159, n_bets=153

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
