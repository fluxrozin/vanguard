# Profitability Report: layer1_pure_lane_reference_full_dataset_prev_on_drop_prev_position_smoke_h10_drop_prev_position_20260424

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `45083`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.881`
- best_n_bets: `2868`
- best_max_drawdown: `-2.5%`
- best_sharpe_ratio: `-1.705`
- best_selection_score: `0.1876`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `none`
- ranking_aux_weight: `0.000`
- roi_slippage_3pct: `0.881`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.881 < 1.030
- 3%劣化時ROI不足: 0.881 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_trainer_cd` | 133.40 |
| 2 | `te_jockey_cd` | 118.20 |
| 3 | `horse_show_rate` | 92.80 |
| 4 | `position_trend_3r` | 84.80 |
| 5 | `prev_speed_nishida` | 80.20 |
| 6 | `field_strength` | 75.80 |
| 7 | `horse_stalker_prob` | 65.20 |
| 8 | `avg_speed_3r` | 62.40 |
| 9 | `burden_ratio` | 51.60 |
| 10 | `interval_days` | 51.00 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`
