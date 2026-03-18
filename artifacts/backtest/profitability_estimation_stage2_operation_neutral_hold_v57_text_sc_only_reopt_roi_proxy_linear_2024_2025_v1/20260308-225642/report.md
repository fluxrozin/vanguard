# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_only_reopt_roi_proxy_linear_2024_2025_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `27846`
- best_threshold: `0.34`
- best_slippage: `3.00%`
- best_roi: `0.655`
- best_n_bets: `1586`
- best_max_drawdown: `-2.8%`
- best_sharpe_ratio: `-10.261`
- best_selection_score: `0.1794`
- roi_proxy_weight_mode: `linear`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- roi_slippage_3pct: `0.655`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.655 < 1.030
- 3%劣化時ROI不足: 0.655 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 673.67 |
| 2 | `implied_prob` | 564.33 |
| 3 | `te_trainer_cd` | 498.00 |
| 4 | `te_jockey_cd` | 402.67 |
| 5 | `trainer_career_starts` | 338.33 |
| 6 | `extra_eval_x_odds_rank` | 331.67 |
| 7 | `trainer_career_win_rate` | 329.33 |
| 8 | `jockey_year_starts` | 263.33 |
| 9 | `body_weight` | 253.00 |
| 10 | `popularity` | 244.00 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1794, bet_type=win, ev=0.34, slip=3.00%, roi=0.655, n_bets=1586
- roi_focus: score=0.0931, bet_type=win, ev=0.34, slip=3.00%, roi=0.655, n_bets=1586
- balanced: score=0.3656, bet_type=win, ev=0.34, slip=3.00%, roi=0.655, n_bets=1586
- stability_focus: score=0.5743, bet_type=win, ev=0.34, slip=3.00%, roi=0.655, n_bets=1586

## Regime Decision

- lookback_months: `3`
- regime_score: `40.6`
- suggested_mode: `offseason_lowrisk`
- window: `2024-11-24 ~ 2025-02-23`
- roi: `0.553`
- max_drawdown: `-1.4%`
- hit_rate: `3.4%`
- avg_odds: `12.39`
- bet_density(件/日): `23.89`
- thresholds: `winter=70.0, neutral=45.0`
