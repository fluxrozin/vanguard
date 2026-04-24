# Profitability Report: layer1_pure_lane_reference_full_dataset_prev_on_cross_true_smoke_h14_cross_true_20260423

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `45083`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.633`
- best_n_bets: `2818`
- best_max_drawdown: `-5.3%`
- best_sharpe_ratio: `-7.176`
- best_selection_score: `0.1734`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `none`
- ranking_aux_weight: `0.000`
- roi_slippage_3pct: `0.633`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.633 < 1.030
- 3%劣化時ROI不足: 0.633 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_trainer_cd` | 142.20 |
| 2 | `prev_position` | 120.40 |
| 3 | `te_jockey_cd` | 115.60 |
| 4 | `horse_show_rate` | 70.40 |
| 5 | `field_strength` | 64.20 |
| 6 | `horse_stalker_prob` | 54.20 |
| 7 | `avg_speed_3r` | 52.40 |
| 8 | `burden_ratio` | 48.60 |
| 9 | `prev_speed_nishida` | 47.80 |
| 10 | `position_trend_3r` | 46.40 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`
