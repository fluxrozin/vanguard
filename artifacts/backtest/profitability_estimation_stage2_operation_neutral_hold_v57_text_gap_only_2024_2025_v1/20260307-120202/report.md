# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v57_text_gap_only_2024_2025_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `27846`
- best_threshold: `0.36`
- best_slippage: `5.00%`
- best_roi: `0.663`
- best_n_bets: `259`
- best_max_drawdown: `-0.5%`
- best_sharpe_ratio: `-5.291`
- best_selection_score: `0.1965`
- roi_slippage_3pct: `0.651`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.663 < 1.030
- 3%劣化時ROI不足: 0.651 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `consistency_3r` | 481.00 |
| 2 | `last3f_trend_3r` | 479.67 |
| 3 | `te_trainer_cd` | 465.00 |
| 4 | `speed_trend_3r` | 460.33 |
| 5 | `trainer_career_starts` | 451.00 |
| 6 | `trainer_career_win_rate` | 438.00 |
| 7 | `avg_speed_3r` | 417.00 |
| 8 | `body_weight` | 396.67 |
| 9 | `jockey_year_starts` | 396.33 |
| 10 | `prev_last_3f` | 392.67 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1965, bet_type=win, ev=0.36, slip=5.00%, roi=0.663, n_bets=259
- roi_focus: score=0.0988, bet_type=win, ev=0.36, slip=5.00%, roi=0.663, n_bets=259
- balanced: score=0.3942, bet_type=win, ev=0.36, slip=5.00%, roi=0.663, n_bets=259
- stability_focus: score=0.6372, bet_type=win, ev=0.36, slip=5.00%, roi=0.663, n_bets=259

## Regime Decision

- lookback_months: `3`
- regime_score: `36.3`
- suggested_mode: `offseason_lowrisk`
- window: `2024-11-24 ~ 2025-02-23`
- roi: `0.410`
- max_drawdown: `-0.2%`
- hit_rate: `10.5%`
- avg_odds: `6.16`
- bet_density(件/日): `3.07`
- thresholds: `winter=70.0, neutral=45.0`
