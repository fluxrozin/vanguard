# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_only_reopt_2024_2025_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `27846`
- best_threshold: `0.34`
- best_slippage: `3.00%`
- best_roi: `0.452`
- best_n_bets: `166`
- best_max_drawdown: `-0.4%`
- best_sharpe_ratio: `-13.000`
- best_selection_score: `0.1967`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- roi_slippage_3pct: `0.452`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.452 < 1.030
- 3%劣化時ROI不足: 0.452 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `te_trainer_cd` | 718.33 |
| 2 | `implied_prob` | 638.33 |
| 3 | `log_odds` | 626.00 |
| 4 | `te_jockey_cd` | 479.33 |
| 5 | `trainer_career_win_rate` | 461.67 |
| 6 | `trainer_career_starts` | 366.00 |
| 7 | `consistency_3r` | 321.67 |
| 8 | `jockey_year_win_rate` | 315.33 |
| 9 | `last3f_trend_3r` | 308.67 |
| 10 | `jockey_year_starts` | 290.33 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1967, bet_type=win, ev=0.34, slip=3.00%, roi=0.452, n_bets=166
- roi_focus: score=0.0989, bet_type=win, ev=0.34, slip=3.00%, roi=0.452, n_bets=166
- balanced: score=0.3945, bet_type=win, ev=0.34, slip=3.00%, roi=0.452, n_bets=166
- stability_focus: score=0.6383, bet_type=win, ev=0.36, slip=3.00%, roi=0.450, n_bets=149

## Regime Decision

- lookback_months: `3`
- regime_score: `31.8`
- suggested_mode: `offseason_lowrisk`
- window: `2024-11-24 ~ 2025-02-23`
- roi: `0.333`
- max_drawdown: `-0.1%`
- hit_rate: `7.0%`
- avg_odds: `5.93`
- bet_density(件/日): `1.54`
- thresholds: `winter=70.0, neutral=45.0`
