# Profitability Report: layer1_pure_lane_reference_full_dataset_prev_on_mining_true_smoke_h17_mining_true_20260424

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `45083`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.663`
- best_n_bets: `2872`
- best_max_drawdown: `-4.8%`
- best_sharpe_ratio: `-7.458`
- best_selection_score: `0.1762`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `none`
- ranking_aux_weight: `0.000`
- roi_slippage_3pct: `0.663`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.663 < 1.030
- 3%劣化時ROI不足: 0.663 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_trainer_cd` | 133.40 |
| 2 | `te_jockey_cd` | 103.20 |
| 3 | `tm_score` | 98.20 |
| 4 | `dm_time_zscore` | 75.00 |
| 5 | `prev_position` | 73.80 |
| 6 | `starter_count` | 70.00 |
| 7 | `tm_score_zscore` | 65.80 |
| 8 | `burden_ratio` | 45.40 |
| 9 | `last3f_trend_3r` | 41.40 |
| 10 | `consistency_3r` | 40.80 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`
