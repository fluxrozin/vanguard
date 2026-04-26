# Profitability Report: layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_none_smoke_h34_ensemble_lgbm_w085_calib_none_20260426

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `80517`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.714`
- best_n_bets: `5314`
- best_max_drawdown: `-8.9%`
- best_sharpe_ratio: `-5.308`
- best_selection_score: `0.1557`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.150`
- roi_slippage_3pct: `0.714`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.714 < 1.030
- 3%劣化時ROI不足: 0.714 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_jockey_cd` | 129.89 |
| 2 | `te_trainer_cd` | 120.89 |
| 3 | `prev_position` | 117.78 |
| 4 | `horse_show_rate` | 92.11 |
| 5 | `field_strength` | 74.22 |
| 6 | `avg_speed_3r` | 66.78 |
| 7 | `burden_ratio` | 56.11 |
| 8 | `best_speed_5r` | 54.67 |
| 9 | `starter_count` | 53.56 |
| 10 | `prev_speed_nishida` | 48.11 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`
