# Profitability Report: layer1_pure_lane_reference_full_dataset_prev_on_interval_only_smoke_h5_drop_has_prev_flag_20260424

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `45083`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.769`
- best_n_bets: `2953`
- best_max_drawdown: `-3.6%`
- best_sharpe_ratio: `-3.899`
- best_selection_score: `0.1820`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `none`
- ranking_aux_weight: `0.000`
- roi_slippage_3pct: `0.769`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.769 < 1.030
- 3%劣化時ROI不足: 0.769 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_trainer_cd` | 135.60 |
| 2 | `te_jockey_cd` | 117.00 |
| 3 | `avg_speed_3r` | 98.80 |
| 4 | `horse_show_rate` | 98.40 |
| 5 | `position_trend_3r` | 93.20 |
| 6 | `field_strength` | 77.20 |
| 7 | `horse_stalker_prob` | 59.80 |
| 8 | `interval_days` | 52.00 |
| 9 | `burden_ratio` | 51.00 |
| 10 | `starter_count` | 49.20 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`
