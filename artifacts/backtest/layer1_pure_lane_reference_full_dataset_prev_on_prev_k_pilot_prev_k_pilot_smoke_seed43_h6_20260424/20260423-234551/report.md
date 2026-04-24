# Profitability Report: layer1_pure_lane_reference_full_dataset_prev_on_prev_k_pilot_prev_k_pilot_smoke_seed43_h6_20260424

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `45083`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.770`
- best_n_bets: `2713`
- best_max_drawdown: `-3.3%`
- best_sharpe_ratio: `-4.199`
- best_selection_score: `0.1835`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `none`
- ranking_aux_weight: `0.000`
- roi_slippage_3pct: `0.770`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.770 < 1.030
- 3%劣化時ROI不足: 0.770 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_trainer_cd` | 131.40 |
| 2 | `te_jockey_cd` | 106.20 |
| 3 | `prev_position` | 101.40 |
| 4 | `prev2_position` | 70.00 |
| 5 | `field_strength` | 65.20 |
| 6 | `prev_speed_nishida` | 55.40 |
| 7 | `burden_ratio` | 51.80 |
| 8 | `horse_show_rate` | 48.20 |
| 9 | `horse_stalker_prob` | 47.60 |
| 10 | `avg_speed_3r` | 46.40 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`
