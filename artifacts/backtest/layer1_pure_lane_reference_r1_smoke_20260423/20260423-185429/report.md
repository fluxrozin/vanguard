# Profitability Report: layer1_pure_lane_reference_r1_smoke_20260423

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `45083`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.730`
- best_n_bets: `3216`
- best_max_drawdown: `-4.8%`
- best_sharpe_ratio: `-4.462`
- best_selection_score: `0.1758`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `none`
- ranking_aux_weight: `0.000`
- roi_slippage_3pct: `0.730`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.730 < 1.030
- 3%劣化時ROI不足: 0.730 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_trainer_cd` | 252.40 |
| 2 | `te_jockey_cd` | 247.00 |
| 3 | `interval_days` | 214.00 |
| 4 | `burden_ratio` | 171.80 |
| 5 | `body_weight` | 139.80 |
| 6 | `starter_count` | 116.80 |
| 7 | `horse_age` | 106.00 |
| 8 | `distance` | 103.00 |
| 9 | `horse_number` | 75.60 |
| 10 | `impost_weight` | 67.80 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`
