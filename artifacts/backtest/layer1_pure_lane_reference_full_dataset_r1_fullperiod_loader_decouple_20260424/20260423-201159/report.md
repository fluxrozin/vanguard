# Profitability Report: layer1_pure_lane_reference_full_dataset_r1_fullperiod_loader_decouple_20260424

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `80517`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.726`
- best_n_bets: `5509`
- best_max_drawdown: `-8.0%`
- best_sharpe_ratio: `-5.263`
- best_selection_score: `0.1598`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `none`
- ranking_aux_weight: `0.000`
- roi_slippage_3pct: `0.726`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.726 < 1.030
- 3%劣化時ROI不足: 0.726 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_trainer_cd` | 150.56 |
| 2 | `horse_show_rate` | 137.89 |
| 3 | `te_jockey_cd` | 136.00 |
| 4 | `interval_days` | 90.11 |
| 5 | `field_strength` | 89.44 |
| 6 | `burden_ratio` | 65.00 |
| 7 | `starter_count` | 64.44 |
| 8 | `horse_stalker_prob` | 56.89 |
| 9 | `interval_x_relative_ability` | 50.56 |
| 10 | `weight_change_rate` | 42.44 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`
