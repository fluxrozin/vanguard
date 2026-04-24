# Profitability Report: layer1_pure_lane_reference_full_dataset_prev_on_prev3_no_interval_days_smoke_h8_prev3_no_interval_20260424

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `45083`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.564`
- best_n_bets: `2571`
- best_max_drawdown: `-5.8%`
- best_sharpe_ratio: `-10.986`
- best_selection_score: `0.1710`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `none`
- ranking_aux_weight: `0.000`
- roi_slippage_3pct: `0.564`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.564 < 1.030
- 3%劣化時ROI不足: 0.564 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_trainer_cd` | 143.20 |
| 2 | `te_jockey_cd` | 124.60 |
| 3 | `prev_position` | 116.40 |
| 4 | `horse_show_rate` | 69.80 |
| 5 | `field_strength` | 65.20 |
| 6 | `horse_stalker_prob` | 60.80 |
| 7 | `avg_speed_3r` | 57.40 |
| 8 | `prev_speed_nishida` | 51.00 |
| 9 | `starter_count` | 49.60 |
| 10 | `burden_ratio` | 47.60 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`
