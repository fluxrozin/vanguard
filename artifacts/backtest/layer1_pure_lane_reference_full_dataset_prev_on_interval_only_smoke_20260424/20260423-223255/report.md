# Profitability Report: layer1_pure_lane_reference_full_dataset_prev_on_interval_only_smoke_20260424

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `45083`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.704`
- best_n_bets: `3004`
- best_max_drawdown: `-4.7%`
- best_sharpe_ratio: `-5.841`
- best_selection_score: `0.1764`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `none`
- ranking_aux_weight: `0.000`
- roi_slippage_3pct: `0.704`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.704 < 1.030
- 3%劣化時ROI不足: 0.704 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_trainer_cd` | 137.00 |
| 2 | `te_jockey_cd` | 118.40 |
| 3 | `avg_speed_3r` | 104.40 |
| 4 | `horse_show_rate` | 98.20 |
| 5 | `position_trend_3r` | 92.40 |
| 6 | `field_strength` | 74.80 |
| 7 | `horse_stalker_prob` | 63.40 |
| 8 | `interval_days` | 55.80 |
| 9 | `burden_ratio` | 53.80 |
| 10 | `starter_count` | 51.60 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`
