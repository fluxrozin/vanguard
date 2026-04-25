# Profitability Report: unified_opt_t67_fsd21_calib_platt_smoke_202510

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `107461`
- best_threshold: `0.40`
- best_slippage: `0.00%`
- best_roi: `0.820`
- best_n_bets: `2402`
- best_max_drawdown: `-2.2%`
- best_sharpe_ratio: `-10.545`
- best_selection_score: `0.1891`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `0.947`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.820 < 1.030
- 3%劣化時ROI不足: 0.947 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 465.83 |
| 2 | `implied_prob` | 419.58 |
| 3 | `te_trainer_cd` | 254.00 |
| 4 | `te_jockey_cd` | 172.92 |
| 5 | `extra_eval_vs_market` | 132.33 |
| 6 | `extra_eval_x_odds_rank` | 88.75 |
| 7 | `turn_vs_overall` | 81.17 |
| 8 | `ability_vs_market` | 79.50 |
| 9 | `jockey_year_win_rate` | 78.17 |
| 10 | `popularity` | 77.08 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1891, bet_type=win, ev=0.40, slip=0.00%, roi=0.820, n_bets=2402
- roi_focus: score=0.0964, bet_type=win, ev=0.40, slip=0.00%, roi=0.820, n_bets=2402
- balanced: score=0.3818, bet_type=win, ev=0.40, slip=0.00%, roi=0.820, n_bets=2402
- stability_focus: score=0.6099, bet_type=win, ev=0.40, slip=0.00%, roi=0.820, n_bets=2402

## Regime Decision

- lookback_months: `3`
- regime_score: `59.5`
- suggested_mode: `neutral_hold`
- window: `2025-07-27 ~ 2025-10-26`
- roi: `0.732`
- max_drawdown: `-0.4%`
- hit_rate: `43.7%`
- avg_odds: `2.98`
- bet_density(件/日): `10.34`
- thresholds: `winter=70.0, neutral=45.0`
