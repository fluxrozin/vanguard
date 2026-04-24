# Profitability Report: layer1_pure_lane_reference_full_dataset_prev_on_expanded_true_smoke_h18_expanded_true_20260424

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `45083`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.665`
- best_n_bets: `2817`
- best_max_drawdown: `-5.2%`
- best_sharpe_ratio: `-6.351`
- best_selection_score: `0.1741`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `none`
- ranking_aux_weight: `0.000`
- roi_slippage_3pct: `0.665`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.665 < 1.030
- 3%劣化時ROI不足: 0.665 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_trainer_cd` | 132.60 |
| 2 | `te_jockey_cd` | 120.40 |
| 3 | `prev_position` | 108.00 |
| 4 | `field_strength` | 64.40 |
| 5 | `horse_show_rate` | 55.80 |
| 6 | `horse_stalker_prob` | 54.80 |
| 7 | `avg_speed_3r` | 53.60 |
| 8 | `prev_speed_nishida` | 49.80 |
| 9 | `burden_ratio` | 49.60 |
| 10 | `starter_count` | 44.00 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`
