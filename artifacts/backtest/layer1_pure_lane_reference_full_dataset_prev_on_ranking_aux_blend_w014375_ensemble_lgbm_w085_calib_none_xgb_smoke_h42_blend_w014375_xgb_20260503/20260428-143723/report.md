# Profitability Report: layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w014375_ensemble_lgbm_w085_calib_none_xgb_smoke_h42_blend_w014375_xgb_20260503

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `45083`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.588`
- best_n_bets: `2910`
- best_max_drawdown: `-6.4%`
- best_sharpe_ratio: `-9.746`
- best_selection_score: `0.1681`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.144`
- roi_slippage_3pct: `0.588`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.588 < 1.030
- 3%劣化時ROI不足: 0.588 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_jockey_cd` | 128.80 |
| 2 | `te_trainer_cd` | 127.20 |
| 3 | `prev_position` | 118.20 |
| 4 | `horse_show_rate` | 75.60 |
| 5 | `field_strength` | 67.20 |
| 6 | `avg_speed_3r` | 64.20 |
| 7 | `horse_stalker_prob` | 60.40 |
| 8 | `burden_ratio` | 54.20 |
| 9 | `prev_speed_nishida` | 53.20 |
| 10 | `starter_count` | 52.40 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`
