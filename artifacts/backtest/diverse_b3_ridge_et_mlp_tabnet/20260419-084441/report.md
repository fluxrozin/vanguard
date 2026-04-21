# Profitability Report: diverse_b3_ridge_et_mlp_tabnet

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `129523`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.424`
- best_n_bets: `99`
- best_max_drawdown: `-0.3%`
- best_sharpe_ratio: `-11.592`
- best_selection_score: `0.1816`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `0.424`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.424 < 1.030
- 3%劣化時ROI不足: 0.424 < 1.000
- 件数不足: 99 < 150

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 545.00 |
| 2 | `implied_prob` | 429.67 |
| 3 | `te_trainer_cd` | 234.20 |
| 4 | `te_jockey_cd` | 131.87 |
| 5 | `extra_eval_vs_market` | 120.47 |
| 6 | `extra_eval_x_odds_rank` | 111.27 |
| 7 | `popularity` | 99.40 |
| 8 | `bracket_position_ratio` | 76.80 |
| 9 | `odds_rank_ratio` | 76.60 |
| 10 | `avg_speed_3r` | 76.40 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1816, bet_type=win, ev=0.30, slip=3.00%, roi=0.424, n_bets=99
- roi_focus: score=0.0825, bet_type=win, ev=0.30, slip=3.00%, roi=0.424, n_bets=99
- balanced: score=0.3467, bet_type=win, ev=0.30, slip=3.00%, roi=0.424, n_bets=99
- stability_focus: score=0.6109, bet_type=win, ev=0.30, slip=3.00%, roi=0.424, n_bets=99

## Regime Decision

- lookback_months: `3`
- regime_score: `25.1`
- suggested_mode: `offseason_lowrisk`
- window: `2026-01-13 ~ 2026-04-12`
- roi: `0.000`
- max_drawdown: `0.0%`
- hit_rate: `0.0%`
- avg_odds: `3.20`
- bet_density(件/日): `0.04`
- thresholds: `winter=70.0, neutral=45.0`
