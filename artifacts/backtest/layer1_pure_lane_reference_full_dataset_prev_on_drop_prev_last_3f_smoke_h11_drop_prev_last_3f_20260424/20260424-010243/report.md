# Profitability Report: layer1_pure_lane_reference_full_dataset_prev_on_drop_prev_last_3f_smoke_h11_drop_prev_last_3f_20260424

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `45083`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.595`
- best_n_bets: `2678`
- best_max_drawdown: `-5.5%`
- best_sharpe_ratio: `-9.575`
- best_selection_score: `0.1725`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `none`
- ranking_aux_weight: `0.000`
- roi_slippage_3pct: `0.595`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.595 < 1.030
- 3%劣化時ROI不足: 0.595 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_trainer_cd` | 144.20 |
| 2 | `te_jockey_cd` | 123.20 |
| 3 | `prev_position` | 113.80 |
| 4 | `horse_show_rate` | 68.60 |
| 5 | `field_strength` | 64.80 |
| 6 | `horse_stalker_prob` | 57.20 |
| 7 | `avg_speed_3r` | 56.20 |
| 8 | `prev_speed_nishida` | 51.80 |
| 9 | `burden_ratio` | 48.20 |
| 10 | `starter_count` | 46.60 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`
