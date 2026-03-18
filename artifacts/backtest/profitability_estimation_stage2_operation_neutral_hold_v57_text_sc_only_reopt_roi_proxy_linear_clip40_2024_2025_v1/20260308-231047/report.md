# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_only_reopt_roi_proxy_linear_clip40_2024_2025_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `27846`
- best_threshold: `0.38`
- best_slippage: `5.00%`
- best_roi: `0.676`
- best_n_bets: `1559`
- best_max_drawdown: `-2.5%`
- best_sharpe_ratio: `-8.490`
- best_selection_score: `0.1809`
- roi_proxy_weight_mode: `linear`
- roi_proxy_max_odds_clip: `40.00`
- roi_proxy_normalize_weights: `True`
- roi_slippage_3pct: `0.721`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.676 < 1.030
- 3%劣化時ROI不足: 0.721 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 660.67 |
| 2 | `implied_prob` | 556.33 |
| 3 | `te_trainer_cd` | 489.67 |
| 4 | `te_jockey_cd` | 416.67 |
| 5 | `trainer_career_win_rate` | 340.67 |
| 6 | `extra_eval_x_odds_rank` | 340.00 |
| 7 | `trainer_career_starts` | 320.00 |
| 8 | `body_weight` | 271.33 |
| 9 | `popularity` | 268.00 |
| 10 | `best_speed_5r` | 232.67 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1809, bet_type=win, ev=0.38, slip=5.00%, roi=0.676, n_bets=1559
- roi_focus: score=0.0936, bet_type=win, ev=0.38, slip=5.00%, roi=0.676, n_bets=1559
- balanced: score=0.3681, bet_type=win, ev=0.38, slip=5.00%, roi=0.676, n_bets=1559
- stability_focus: score=0.5799, bet_type=win, ev=0.38, slip=5.00%, roi=0.676, n_bets=1559

## Regime Decision

- lookback_months: `3`
- regime_score: `40.1`
- suggested_mode: `offseason_lowrisk`
- window: `2024-11-24 ~ 2025-02-23`
- roi: `0.509`
- max_drawdown: `-1.5%`
- hit_rate: `3.0%`
- avg_odds: `12.28`
- bet_density(件/日): `23.50`
- thresholds: `winter=70.0, neutral=45.0`
