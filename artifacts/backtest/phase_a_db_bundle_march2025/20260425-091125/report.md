# Profitability Report: phase_a_db_bundle_march2025

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `92655`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.793`
- best_n_bets: `6581`
- best_max_drawdown: `-7.2%`
- best_sharpe_ratio: `-2.979`
- best_selection_score: `0.1638`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `none`
- ranking_aux_weight: `0.000`
- roi_slippage_3pct: `0.793`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.793 < 1.030
- 3%劣化時ROI不足: 0.793 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_jockey_cd` | 274.40 |
| 2 | `te_trainer_cd` | 248.13 |
| 3 | `interval_days` | 214.07 |
| 4 | `burden_ratio` | 155.07 |
| 5 | `body_weight` | 153.80 |
| 6 | `horse_age` | 137.80 |
| 7 | `starter_count` | 118.60 |
| 8 | `distance` | 93.87 |
| 9 | `impost_weight` | 78.87 |
| 10 | `horse_number` | 76.13 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`
