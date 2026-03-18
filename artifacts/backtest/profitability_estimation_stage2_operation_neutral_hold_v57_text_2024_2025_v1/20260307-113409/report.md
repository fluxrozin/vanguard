# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v57_text_2024_2025_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `27846`
- best_threshold: `0.38`
- best_slippage: `5.00%`
- best_roi: `0.704`
- best_n_bets: `253`
- best_max_drawdown: `-0.4%`
- best_sharpe_ratio: `-4.884`
- best_selection_score: `0.1971`
- roi_slippage_3pct: `0.699`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.704 < 1.030
- 3%劣化時ROI不足: 0.699 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `consistency_3r` | 484.67 |
| 2 | `last3f_trend_3r` | 468.67 |
| 3 | `te_trainer_cd` | 451.00 |
| 4 | `trainer_career_starts` | 448.67 |
| 5 | `trainer_career_win_rate` | 423.00 |
| 6 | `speed_trend_3r` | 421.33 |
| 7 | `body_weight` | 392.00 |
| 8 | `avg_speed_3r` | 387.33 |
| 9 | `prev_speed_nishida` | 376.67 |
| 10 | `jockey_year_starts` | 374.33 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1971, bet_type=win, ev=0.38, slip=5.00%, roi=0.704, n_bets=253
- roi_focus: score=0.0990, bet_type=win, ev=0.38, slip=5.00%, roi=0.704, n_bets=253
- balanced: score=0.3952, bet_type=win, ev=0.38, slip=5.00%, roi=0.704, n_bets=253
- stability_focus: score=0.6394, bet_type=win, ev=0.38, slip=5.00%, roi=0.704, n_bets=253

## Regime Decision

- lookback_months: `3`
- regime_score: `38.4`
- suggested_mode: `offseason_lowrisk`
- window: `2024-11-24 ~ 2025-02-23`
- roi: `0.658`
- max_drawdown: `-0.2%`
- hit_rate: `13.0%`
- avg_odds: `6.25`
- bet_density(件/日): `3.29`
- thresholds: `winter=70.0, neutral=45.0`
