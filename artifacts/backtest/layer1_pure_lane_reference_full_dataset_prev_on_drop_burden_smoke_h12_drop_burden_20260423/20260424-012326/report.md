# Profitability Report: layer1_pure_lane_reference_full_dataset_prev_on_drop_burden_smoke_h12_drop_burden_20260423

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `45083`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.667`
- best_n_bets: `2775`
- best_max_drawdown: `-5.0%`
- best_sharpe_ratio: `-7.118`
- best_selection_score: `0.1752`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `none`
- ranking_aux_weight: `0.000`
- roi_slippage_3pct: `0.667`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.667 < 1.030
- 3%劣化時ROI不足: 0.667 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_trainer_cd` | 143.60 |
| 2 | `te_jockey_cd` | 117.80 |
| 3 | `prev_position` | 116.60 |
| 4 | `horse_show_rate` | 72.00 |
| 5 | `field_strength` | 65.60 |
| 6 | `body_weight` | 62.60 |
| 7 | `avg_speed_3r` | 59.00 |
| 8 | `horse_stalker_prob` | 58.00 |
| 9 | `prev_speed_nishida` | 50.00 |
| 10 | `starter_count` | 49.00 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`
