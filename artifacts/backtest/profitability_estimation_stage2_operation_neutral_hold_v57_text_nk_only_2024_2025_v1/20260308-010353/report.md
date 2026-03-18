# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v57_text_nk_only_2024_2025_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `27846`
- best_threshold: `0.38`
- best_slippage: `5.00%`
- best_roi: `0.796`
- best_n_bets: `273`
- best_max_drawdown: `-0.3%`
- best_sharpe_ratio: `-2.903`
- best_selection_score: `0.1975`
- roi_slippage_3pct: `0.754`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.796 < 1.030
- 3%劣化時ROI不足: 0.754 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `consistency_3r` | 478.33 |
| 2 | `last3f_trend_3r` | 462.67 |
| 3 | `te_trainer_cd` | 462.33 |
| 4 | `trainer_career_starts` | 457.33 |
| 5 | `trainer_career_win_rate` | 434.00 |
| 6 | `speed_trend_3r` | 419.67 |
| 7 | `body_weight` | 393.00 |
| 8 | `prev_speed_nishida` | 391.67 |
| 9 | `avg_speed_3r` | 381.67 |
| 10 | `interval_days` | 374.67 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1975, bet_type=win, ev=0.38, slip=5.00%, roi=0.796, n_bets=273
- roi_focus: score=0.0992, bet_type=win, ev=0.38, slip=5.00%, roi=0.796, n_bets=273
- balanced: score=0.3959, bet_type=win, ev=0.38, slip=5.00%, roi=0.796, n_bets=273
- stability_focus: score=0.6409, bet_type=win, ev=0.38, slip=5.00%, roi=0.796, n_bets=273

## Regime Decision

- lookback_months: `3`
- regime_score: `36.4`
- suggested_mode: `offseason_lowrisk`
- window: `2024-11-24 ~ 2025-02-23`
- roi: `0.476`
- max_drawdown: `-0.2%`
- hit_rate: `10.6%`
- avg_odds: `6.69`
- bet_density(件/日): `3.04`
- thresholds: `winter=70.0, neutral=45.0`
