# Profitability Report: layer1_pure_lane_reference_full_dataset_prev_on_r1_smoke_prev_on_seed41_h7_20260424

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `45083`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.627`
- best_n_bets: `2673`
- best_max_drawdown: `-5.3%`
- best_sharpe_ratio: `-8.121`
- best_selection_score: `0.1735`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `none`
- ranking_aux_weight: `0.000`
- roi_slippage_3pct: `0.627`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.627 < 1.030
- 3%劣化時ROI不足: 0.627 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_trainer_cd` | 142.80 |
| 2 | `te_jockey_cd` | 122.60 |
| 3 | `prev_position` | 118.80 |
| 4 | `horse_show_rate` | 73.60 |
| 5 | `field_strength` | 63.80 |
| 6 | `avg_speed_3r` | 56.00 |
| 7 | `horse_stalker_prob` | 54.40 |
| 8 | `burden_ratio` | 54.40 |
| 9 | `prev_speed_nishida` | 50.00 |
| 10 | `starter_count` | 46.40 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`
