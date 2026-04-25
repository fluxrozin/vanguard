# Profitability Report: unified_opt_t67_fsd21_calib_platt_platt_full_20260425

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `129523`
- best_threshold: `0.40`
- best_slippage: `0.00%`
- best_roi: `0.813`
- best_n_bets: `2775`
- best_max_drawdown: `-2.6%`
- best_sharpe_ratio: `-10.846`
- best_selection_score: `0.1869`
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

- ROI不足: 0.813 < 1.030
- 3%劣化時ROI不足: 0.947 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 481.67 |
| 2 | `implied_prob` | 452.47 |
| 3 | `te_trainer_cd` | 236.93 |
| 4 | `te_jockey_cd` | 158.47 |
| 5 | `extra_eval_vs_market` | 128.73 |
| 6 | `extra_eval_x_odds_rank` | 95.27 |
| 7 | `popularity` | 83.80 |
| 8 | `ability_vs_market` | 77.47 |
| 9 | `avg_speed_3r` | 77.27 |
| 10 | `turn_vs_overall` | 75.47 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1869, bet_type=win, ev=0.40, slip=0.00%, roi=0.813, n_bets=2775
- roi_focus: score=0.0956, bet_type=win, ev=0.40, slip=0.00%, roi=0.813, n_bets=2775
- balanced: score=0.3782, bet_type=win, ev=0.40, slip=0.00%, roi=0.813, n_bets=2775
- stability_focus: score=0.6019, bet_type=win, ev=0.40, slip=0.00%, roi=0.813, n_bets=2775

## Regime Decision

- lookback_months: `3`
- regime_score: `55.7`
- suggested_mode: `neutral_hold`
- window: `2026-01-13 ~ 2026-04-12`
- roi: `0.774`
- max_drawdown: `-0.2%`
- hit_rate: `48.5%`
- avg_odds: `2.98`
- bet_density(件/日): `7.33`
- thresholds: `winter=70.0, neutral=45.0`
