# Profitability Report: unified_opt_t67_fsd21_calib_isotonic_isotonic_full_20260425

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `129523`
- best_threshold: `0.36`
- best_slippage: `5.00%`
- best_roi: `0.833`
- best_n_bets: `308`
- best_max_drawdown: `-0.3%`
- best_sharpe_ratio: `-2.154`
- best_selection_score: `0.1987`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `0.890`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.833 < 1.030
- 3%劣化時ROI不足: 0.890 < 1.000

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

- configured: score=0.1987, bet_type=win, ev=0.36, slip=5.00%, roi=0.833, n_bets=308
- roi_focus: score=0.0996, bet_type=win, ev=0.36, slip=5.00%, roi=0.833, n_bets=308
- balanced: score=0.3978, bet_type=win, ev=0.36, slip=5.00%, roi=0.833, n_bets=308
- stability_focus: score=0.6451, bet_type=win, ev=0.36, slip=5.00%, roi=0.833, n_bets=308

## Regime Decision

- lookback_months: `3`
- regime_score: `25.0`
- suggested_mode: `offseason_lowrisk`
- window: `2026-01-13 ~ 2026-04-12`
- roi: `0.000`
- max_drawdown: `0.0%`
- hit_rate: `0.0%`
- avg_odds: `0.00`
- bet_density(件/日): `0.00`
- thresholds: `winter=70.0, neutral=45.0`
