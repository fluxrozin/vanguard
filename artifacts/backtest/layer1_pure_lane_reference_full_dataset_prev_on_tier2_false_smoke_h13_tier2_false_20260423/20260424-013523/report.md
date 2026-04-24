# Profitability Report: layer1_pure_lane_reference_full_dataset_prev_on_tier2_false_smoke_h13_tier2_false_20260423

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `45083`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.799`
- best_n_bets: `2775`
- best_max_drawdown: `-2.9%`
- best_sharpe_ratio: `-3.415`
- best_selection_score: `0.1857`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `none`
- ranking_aux_weight: `0.000`
- roi_slippage_3pct: `0.799`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.799 < 1.030
- 3%劣化時ROI不足: 0.799 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_trainer_cd` | 167.20 |
| 2 | `prev_position` | 147.00 |
| 3 | `te_jockey_cd` | 140.20 |
| 4 | `horse_show_rate` | 95.60 |
| 5 | `prev_speed_nishida` | 93.40 |
| 6 | `burden_ratio` | 72.80 |
| 7 | `starter_count` | 56.60 |
| 8 | `body_weight` | 53.40 |
| 9 | `jockey_year_starts` | 53.20 |
| 10 | `interval_days` | 51.40 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`
