# Profitability Report: layer1_pure_lane_reference_full_dataset_prev_on_interval_only_interval_only_smoke_seed43_h6_20260424

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `45083`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.786`
- best_n_bets: `2944`
- best_max_drawdown: `-3.8%`
- best_sharpe_ratio: `-3.759`
- best_selection_score: `0.1810`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `none`
- ranking_aux_weight: `0.000`
- roi_slippage_3pct: `0.786`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.786 < 1.030
- 3%劣化時ROI不足: 0.786 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_trainer_cd` | 144.20 |
| 2 | `te_jockey_cd` | 118.80 |
| 3 | `avg_speed_3r` | 101.60 |
| 4 | `position_trend_3r` | 96.40 |
| 5 | `horse_show_rate` | 93.00 |
| 6 | `field_strength` | 72.60 |
| 7 | `horse_stalker_prob` | 60.40 |
| 8 | `interval_days` | 55.00 |
| 9 | `starter_count` | 52.40 |
| 10 | `burden_ratio` | 49.00 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`
