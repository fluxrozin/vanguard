# Profitability Report: layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_roi_proxy_linear_smoke_h27_roi_proxy_linear_20260426

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `45083`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.657`
- best_n_bets: `3105`
- best_max_drawdown: `-6.7%`
- best_sharpe_ratio: `-4.772`
- best_selection_score: `0.1667`
- roi_proxy_weight_mode: `linear`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.150`
- roi_slippage_3pct: `0.657`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.657 < 1.030
- 3%劣化時ROI不足: 0.657 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_trainer_cd` | 111.40 |
| 2 | `te_jockey_cd` | 98.40 |
| 3 | `prev_position` | 86.40 |
| 4 | `prev_speed_nishida` | 57.20 |
| 5 | `burden_ratio` | 52.80 |
| 6 | `last3f_trend_3r` | 51.00 |
| 7 | `trainer_career_win_rate` | 49.00 |
| 8 | `consistency_3r` | 48.40 |
| 9 | `avg_speed_3r` | 46.40 |
| 10 | `horse_stalker_prob` | 46.00 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`
