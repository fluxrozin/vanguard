# Profitability Report: layer1_pure_lane_reference_full_dataset_prev_on_synthetic_true_smoke_h16_synthetic_true_20260424

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `45083`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `1.794`
- best_n_bets: `3025`
- best_max_drawdown: `-0.3%`
- best_sharpe_ratio: `8.207`
- best_selection_score: `0.8337`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `none`
- ranking_aux_weight: `0.000`
- roi_slippage_3pct: `1.794`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `PASS`

## Decision Reasons

- 採用基準を満たす

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_trainer_cd` | 147.00 |
| 2 | `running_style_ord` | 119.80 |
| 3 | `prev_position` | 114.60 |
| 4 | `te_jockey_cd` | 113.80 |
| 5 | `horse_show_rate` | 69.00 |
| 6 | `avg_speed_3r` | 60.40 |
| 7 | `prev_speed_nishida` | 48.00 |
| 8 | `field_strength` | 46.40 |
| 9 | `burden_ratio` | 43.20 |
| 10 | `prev_last_3f` | 40.40 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`
