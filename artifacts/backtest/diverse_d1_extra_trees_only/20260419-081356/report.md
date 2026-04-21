# Profitability Report: diverse_d1_extra_trees_only

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `129523`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.357`
- best_n_bets: `46`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `-13.379`
- best_selection_score: `0.1646`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `0.357`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.357 < 1.030
- 3%劣化時ROI不足: 0.357 < 1.000
- 件数不足: 46 < 150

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

- configured: score=0.1646, bet_type=win, ev=0.30, slip=3.00%, roi=0.357, n_bets=46
- roi_focus: score=0.0651, bet_type=win, ev=0.30, slip=3.00%, roi=0.357, n_bets=46
- balanced: score=0.2948, bet_type=win, ev=0.30, slip=3.00%, roi=0.357, n_bets=46
- stability_focus: score=0.5779, bet_type=win, ev=0.30, slip=3.00%, roi=0.357, n_bets=46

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
