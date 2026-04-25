# Profitability Report: phase_a_db_bundle_smoke_20260425

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `34562`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.720`
- best_n_bets: `2504`
- best_max_drawdown: `-4.1%`
- best_sharpe_ratio: `-4.145`
- best_selection_score: `0.1796`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `none`
- ranking_aux_weight: `0.000`
- roi_slippage_3pct: `0.720`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.720 < 1.030
- 3%劣化時ROI不足: 0.720 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_trainer_cd` | 257.83 |
| 2 | `te_jockey_cd` | 245.33 |
| 3 | `interval_days` | 213.17 |
| 4 | `burden_ratio` | 170.00 |
| 5 | `body_weight` | 150.00 |
| 6 | `starter_count` | 107.83 |
| 7 | `distance` | 100.50 |
| 8 | `horse_age` | 98.83 |
| 9 | `horse_number` | 74.83 |
| 10 | `impost_weight` | 70.33 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`
