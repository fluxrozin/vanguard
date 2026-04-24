# Profitability Report: layer1_pure_lane_reference_full_dataset_prev_on_interval_only_prev_k_pilot_smoke_h19_interval_only_prev_k_pilot_20260424

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `45083`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.693`
- best_n_bets: `2790`
- best_max_drawdown: `-4.8%`
- best_sharpe_ratio: `-6.121`
- best_selection_score: `0.1760`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `none`
- ranking_aux_weight: `0.000`
- roi_slippage_3pct: `0.693`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.693 < 1.030
- 3%劣化時ROI不足: 0.693 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_trainer_cd` | 140.40 |
| 2 | `prev1_position` | 119.40 |
| 3 | `te_jockey_cd` | 116.40 |
| 4 | `prev2_position` | 71.80 |
| 5 | `avg_speed_3r` | 67.00 |
| 6 | `field_strength` | 62.60 |
| 7 | `burden_ratio` | 50.20 |
| 8 | `starter_count` | 49.80 |
| 9 | `horse_show_rate` | 48.40 |
| 10 | `interval_days` | 42.60 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`
