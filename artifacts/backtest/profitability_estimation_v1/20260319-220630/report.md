# Profitability Report: profitability_estimation_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `42918`
- best_threshold: `0.00`
- best_slippage: `0.00%`
- best_roi: `0.876`
- best_n_bets: `5760`
- best_max_drawdown: `-76.0%`
- best_sharpe_ratio: `-3.545`
- best_selection_score: `0.1000`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- roi_slippage_3pct: `0.886`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.876 < 1.030
- 3%劣化時ROI不足: 0.886 < 1.000
- DD超過: -76.0% < -20.0%

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `interval_days` | 1514.75 |
| 2 | `te_trainer_cd` | 1453.75 |
| 3 | `burden_ratio` | 1372.50 |
| 4 | `te_jockey_cd` | 1354.00 |
| 5 | `extra_eval_vs_market` | 1329.00 |
| 6 | `body_weight` | 1116.25 |
| 7 | `extra_eval_x_odds_rank` | 1008.75 |
| 8 | `post_dm_rank` | 762.75 |
| 9 | `horse_number` | 692.75 |
| 10 | `distance` | 587.75 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1000, bet_type=win, ev=0.04, slip=5.00%, roi=0.887, n_bets=5440
- roi_focus: score=0.0500, bet_type=win, ev=0.04, slip=5.00%, roi=0.887, n_bets=5440
- balanced: score=0.2000, bet_type=win, ev=0.04, slip=5.00%, roi=0.887, n_bets=5440
- stability_focus: score=0.1000, bet_type=win, ev=0.04, slip=5.00%, roi=0.887, n_bets=5440
