# Profitability Report: unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_min_odds_250

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `128478`
- best_threshold: `0.40`
- best_slippage: `5.00%`
- best_roi: `1.536`
- best_n_bets: `106`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `4.404`
- best_selection_score: `0.6134`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `1.367`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.999`
- safety_margin_alpha: `+0.099`
- decision: `FAIL`

## Decision Reasons

- 件数不足: 106 < 150

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 485.40 |
| 2 | `implied_prob` | 419.27 |
| 3 | `te_trainer_cd` | 229.47 |
| 4 | `extra_eval_vs_market` | 156.13 |
| 5 | `extra_eval_x_odds_rank` | 148.47 |
| 6 | `te_jockey_cd` | 143.80 |
| 7 | `popularity` | 122.07 |
| 8 | `ability_vs_market` | 84.47 |
| 9 | `avg_speed_3r` | 79.33 |
| 10 | `turn_vs_overall` | 74.93 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.6134, bet_type=win, ev=0.40, slip=5.00%, roi=1.536, n_bets=106
- roi_focus: score=0.5674, bet_type=win, ev=0.40, slip=5.00%, roi=1.536, n_bets=106
- balanced: score=0.6764, bet_type=win, ev=0.40, slip=5.00%, roi=1.536, n_bets=106
- stability_focus: score=0.8058, bet_type=win, ev=0.40, slip=5.00%, roi=1.536, n_bets=106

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
