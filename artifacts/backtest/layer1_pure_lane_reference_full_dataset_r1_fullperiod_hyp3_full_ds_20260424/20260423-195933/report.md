# Profitability Report: layer1_pure_lane_reference_full_dataset_r1_fullperiod_hyp3_full_ds_20260424

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `80517`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.745`
- best_n_bets: `5485`
- best_max_drawdown: `-7.4%`
- best_sharpe_ratio: `-4.806`
- best_selection_score: `0.1629`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `none`
- ranking_aux_weight: `0.000`
- roi_slippage_3pct: `0.745`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.745 < 1.030
- 3%劣化時ROI不足: 0.745 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_trainer_cd` | 153.78 |
| 2 | `horse_show_rate` | 142.56 |
| 3 | `te_jockey_cd` | 129.33 |
| 4 | `field_strength` | 97.33 |
| 5 | `interval_days` | 94.78 |
| 6 | `burden_ratio` | 67.78 |
| 7 | `starter_count` | 64.67 |
| 8 | `interval_x_relative_ability` | 58.56 |
| 9 | `horse_stalker_prob` | 51.56 |
| 10 | `pace_pressure` | 45.56 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`
