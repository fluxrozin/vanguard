# Profitability Report: layer1_pure_lane_reference_r1_fullperiod_hyp5_hyp1_20260424

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `80517`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.755`
- best_n_bets: `5726`
- best_max_drawdown: `-8.2%`
- best_sharpe_ratio: `-3.915`
- best_selection_score: `0.1590`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `none`
- ranking_aux_weight: `0.000`
- roi_slippage_3pct: `0.755`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.755 < 1.030
- 3%劣化時ROI不足: 0.755 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_jockey_cd` | 267.67 |
| 2 | `te_trainer_cd` | 264.44 |
| 3 | `interval_days` | 231.67 |
| 4 | `burden_ratio` | 167.11 |
| 5 | `horse_age` | 128.44 |
| 6 | `body_weight` | 128.22 |
| 7 | `starter_count` | 119.44 |
| 8 | `distance` | 105.67 |
| 9 | `impost_weight` | 70.67 |
| 10 | `horse_number` | 69.78 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`
