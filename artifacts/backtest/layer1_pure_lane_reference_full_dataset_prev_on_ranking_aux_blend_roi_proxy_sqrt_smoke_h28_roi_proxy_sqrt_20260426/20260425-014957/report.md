# Profitability Report: layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_roi_proxy_sqrt_smoke_h28_roi_proxy_sqrt_20260426

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `45083`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.858`
- best_n_bets: `3017`
- best_max_drawdown: `-4.2%`
- best_sharpe_ratio: `-1.927`
- best_selection_score: `0.1790`
- roi_proxy_weight_mode: `sqrt`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.150`
- roi_slippage_3pct: `0.858`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.858 < 1.030
- 3%劣化時ROI不足: 0.858 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_trainer_cd` | 123.40 |
| 2 | `te_jockey_cd` | 104.80 |
| 3 | `prev_position` | 90.00 |
| 4 | `burden_ratio` | 56.80 |
| 5 | `prev_speed_nishida` | 53.20 |
| 6 | `last3f_trend_3r` | 52.20 |
| 7 | `avg_speed_3r` | 51.60 |
| 8 | `consistency_3r` | 50.40 |
| 9 | `horse_stalker_prob` | 50.20 |
| 10 | `position_trend_3r` | 46.60 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`
