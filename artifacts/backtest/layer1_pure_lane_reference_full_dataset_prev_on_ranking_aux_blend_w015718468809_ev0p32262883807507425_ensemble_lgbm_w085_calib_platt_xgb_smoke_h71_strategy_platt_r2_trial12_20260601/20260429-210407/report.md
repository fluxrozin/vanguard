# Profitability Report: layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w015718468809_ev0p32262883807507425_ensemble_lgbm_w085_calib_platt_xgb_smoke_h71_strategy_platt_r2_trial12_20260601

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `45083`
- best_threshold: `0.32`
- best_slippage: `3.00%`
- best_roi: `0.715`
- best_n_bets: `2707`
- best_max_drawdown: `-4.2%`
- best_sharpe_ratio: `-4.970`
- best_selection_score: `0.1789`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.157`
- roi_slippage_3pct: `0.715`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.715 < 1.030
- 3%劣化時ROI不足: 0.715 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_trainer_cd` | 138.40 |
| 2 | `te_jockey_cd` | 127.20 |
| 3 | `prev_position` | 116.40 |
| 4 | `horse_show_rate` | 75.60 |
| 5 | `field_strength` | 64.40 |
| 6 | `avg_speed_3r` | 55.00 |
| 7 | `horse_stalker_prob` | 54.60 |
| 8 | `burden_ratio` | 52.20 |
| 9 | `starter_count` | 51.80 |
| 10 | `prev_speed_nishida` | 44.80 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`
