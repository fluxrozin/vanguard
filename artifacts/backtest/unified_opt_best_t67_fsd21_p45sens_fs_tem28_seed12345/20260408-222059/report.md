# Profitability Report: unified_opt_best_t67_fsd21_p45sens_fs_tem28_seed12345

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `124759`
- best_threshold: `0.38`
- best_slippage: `1.00%`
- best_roi: `1.149`
- best_n_bets: `167`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `1.548`
- best_selection_score: `0.3182`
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
| 1 | `implied_prob` | 473.50 |
| 2 | `log_odds` | 442.93 |
| 3 | `te_trainer_cd` | 229.07 |
| 4 | `extra_eval_x_odds_rank` | 148.64 |
| 5 | `extra_eval_vs_market` | 135.07 |
| 6 | `te_jockey_cd` | 134.71 |
| 7 | `popularity` | 102.64 |
| 8 | `avg_speed_3r` | 89.43 |
| 9 | `bracket_position_ratio` | 86.21 |
| 10 | `ability_vs_market` | 83.07 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.3182, bet_type=win, ev=0.38, slip=1.00%, roi=1.149, n_bets=167
- roi_focus: score=0.2334, bet_type=win, ev=0.38, slip=1.00%, roi=1.149, n_bets=167
- balanced: score=0.4881, bet_type=win, ev=0.38, slip=1.00%, roi=1.149, n_bets=167
- stability_focus: score=0.6997, bet_type=win, ev=0.38, slip=1.00%, roi=1.149, n_bets=167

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
