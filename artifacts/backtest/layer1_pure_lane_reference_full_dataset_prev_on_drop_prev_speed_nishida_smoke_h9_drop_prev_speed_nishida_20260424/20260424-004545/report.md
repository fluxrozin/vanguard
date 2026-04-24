# Profitability Report: layer1_pure_lane_reference_full_dataset_prev_on_drop_prev_speed_nishida_smoke_h9_drop_prev_speed_nishida_20260424

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `45083`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.717`
- best_n_bets: `2794`
- best_max_drawdown: `-4.4%`
- best_sharpe_ratio: `-5.243`
- best_selection_score: `0.1778`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `none`
- ranking_aux_weight: `0.000`
- roi_slippage_3pct: `0.717`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.717 < 1.030
- 3%劣化時ROI不足: 0.717 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_trainer_cd` | 145.60 |
| 2 | `te_jockey_cd` | 124.00 |
| 3 | `prev_position` | 115.00 |
| 4 | `avg_speed_3r` | 72.20 |
| 5 | `horse_show_rate` | 71.60 |
| 6 | `field_strength` | 64.60 |
| 7 | `horse_stalker_prob` | 53.80 |
| 8 | `starter_count` | 50.80 |
| 9 | `burden_ratio` | 48.80 |
| 10 | `position_trend_3r` | 47.40 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`
