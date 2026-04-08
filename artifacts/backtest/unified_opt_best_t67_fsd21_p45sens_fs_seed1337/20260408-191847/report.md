# Profitability Report: unified_opt_best_t67_fsd21_p45sens_fs_seed1337

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `128478`
- best_threshold: `0.38`
- best_slippage: `1.00%`
- best_roi: `1.176`
- best_n_bets: `161`
- best_max_drawdown: `-0.2%`
- best_sharpe_ratio: `1.870`
- best_selection_score: `0.3403`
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
| 1 | `implied_prob` | 496.07 |
| 2 | `log_odds` | 467.80 |
| 3 | `te_trainer_cd` | 209.67 |
| 4 | `te_jockey_cd` | 134.53 |
| 5 | `extra_eval_x_odds_rank` | 117.93 |
| 6 | `extra_eval_vs_market` | 113.07 |
| 7 | `popularity` | 111.27 |
| 8 | `odds_rank_ratio` | 80.47 |
| 9 | `bracket_position_ratio` | 77.53 |
| 10 | `trainer_career_starts` | 77.40 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.3403, bet_type=win, ev=0.38, slip=1.00%, roi=1.176, n_bets=161
- roi_focus: score=0.2585, bet_type=win, ev=0.38, slip=1.00%, roi=1.176, n_bets=161
- balanced: score=0.5046, bet_type=win, ev=0.38, slip=1.00%, roi=1.176, n_bets=161
- stability_focus: score=0.7089, bet_type=win, ev=0.38, slip=1.00%, roi=1.176, n_bets=161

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
