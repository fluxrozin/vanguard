# Profitability Report: layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_smoke_h33_ensemble_lgbm_w085_20260426

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `80517`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.741`
- best_n_bets: `5270`
- best_max_drawdown: `-7.3%`
- best_sharpe_ratio: `-5.082`
- best_selection_score: `0.1637`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.150`
- roi_slippage_3pct: `0.741`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.741 < 1.030
- 3%劣化時ROI不足: 0.741 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_jockey_cd` | 130.78 |
| 2 | `te_trainer_cd` | 121.78 |
| 3 | `prev_position` | 109.33 |
| 4 | `horse_show_rate` | 89.00 |
| 5 | `field_strength` | 70.67 |
| 6 | `avg_speed_3r` | 65.22 |
| 7 | `best_speed_5r` | 54.89 |
| 8 | `burden_ratio` | 53.33 |
| 9 | `starter_count` | 52.22 |
| 10 | `prev_speed_nishida` | 43.78 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`
