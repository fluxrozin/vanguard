# Profitability Report: layer1_pure_lane_reference_full_dataset_prev_on_prev_k_pilot_prev_k_pilot_smoke_seed41_h7_20260424

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `45083`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.764`
- best_n_bets: `2723`
- best_max_drawdown: `-3.4%`
- best_sharpe_ratio: `-4.319`
- best_selection_score: `0.1830`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `none`
- ranking_aux_weight: `0.000`
- roi_slippage_3pct: `0.764`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.764 < 1.030
- 3%劣化時ROI不足: 0.764 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_trainer_cd` | 129.20 |
| 2 | `te_jockey_cd` | 116.40 |
| 3 | `prev_position` | 104.80 |
| 4 | `prev2_position` | 76.80 |
| 5 | `field_strength` | 66.40 |
| 6 | `prev_speed_nishida` | 54.20 |
| 7 | `horse_show_rate` | 49.40 |
| 8 | `burden_ratio` | 48.20 |
| 9 | `starter_count` | 47.00 |
| 10 | `avg_speed_3r` | 45.80 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`
