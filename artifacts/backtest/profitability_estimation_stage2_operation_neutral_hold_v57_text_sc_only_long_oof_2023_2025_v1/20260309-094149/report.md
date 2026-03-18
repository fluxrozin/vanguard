# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_only_long_oof_2023_2025_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `75745`
- best_threshold: `0.38`
- best_slippage: `5.00%`
- best_roi: `0.745`
- best_n_bets: `538`
- best_max_drawdown: `-0.8%`
- best_sharpe_ratio: `-3.580`
- best_selection_score: `0.1939`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- roi_slippage_3pct: `0.720`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.745 < 1.030
- 3%劣化時ROI不足: 0.720 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `trainer_career_starts` | 471.67 |
| 2 | `consistency_3r` | 455.33 |
| 3 | `te_trainer_cd` | 447.50 |
| 4 | `trainer_career_win_rate` | 435.50 |
| 5 | `last3f_trend_3r` | 427.67 |
| 6 | `speed_trend_3r` | 415.17 |
| 7 | `avg_speed_3r` | 404.00 |
| 8 | `jockey_year_starts` | 401.33 |
| 9 | `interval_days` | 391.67 |
| 10 | `best_speed_5r` | 391.33 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1939, bet_type=win, ev=0.38, slip=5.00%, roi=0.745, n_bets=538
- roi_focus: score=0.0980, bet_type=win, ev=0.38, slip=5.00%, roi=0.745, n_bets=538
- balanced: score=0.3899, bet_type=win, ev=0.38, slip=5.00%, roi=0.745, n_bets=538
- stability_focus: score=0.6277, bet_type=win, ev=0.38, slip=5.00%, roi=0.745, n_bets=538

## Regime Decision

- lookback_months: `3`
- regime_score: `36.8`
- suggested_mode: `offseason_lowrisk`
- window: `2024-11-24 ~ 2025-02-23`
- roi: `0.522`
- max_drawdown: `-0.1%`
- hit_rate: `14.6%`
- avg_odds: `4.27`
- bet_density(件/日): `1.46`
- thresholds: `winter=70.0, neutral=45.0`
