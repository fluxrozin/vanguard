# Profitability Report: layer1_pure_lane_reference_full_dataset_r1_fullperiod_full_ds_20260423

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `80517`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.736`
- best_n_bets: `5536`
- best_max_drawdown: `-8.1%`
- best_sharpe_ratio: `-5.202`
- best_selection_score: `0.1597`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `none`
- ranking_aux_weight: `0.000`
- roi_slippage_3pct: `0.736`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.736 < 1.030
- 3%劣化時ROI不足: 0.736 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_trainer_cd` | 143.78 |
| 2 | `horse_show_rate` | 141.44 |
| 3 | `te_jockey_cd` | 139.11 |
| 4 | `interval_days` | 97.56 |
| 5 | `field_strength` | 94.44 |
| 6 | `relative_ability` | 79.00 |
| 7 | `burden_ratio` | 70.78 |
| 8 | `starter_count` | 64.44 |
| 9 | `horse_stalker_prob` | 55.78 |
| 10 | `pace_pressure` | 48.00 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`
