# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v46_2024_2025_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `27846`
- best_threshold: `0.36`
- best_slippage: `5.00%`
- best_roi: `0.899`
- best_n_bets: `293`
- best_max_drawdown: `-0.3%`
- best_sharpe_ratio: `-1.333`
- best_selection_score: `0.1979`
- roi_slippage_3pct: `0.917`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.899 < 1.030
- 3%劣化時ROI不足: 0.917 < 1.000

## Weight Sensitivity (Top by Profile)

- configured: score=0.1979, bet_type=win, ev=0.36, slip=5.00%, roi=0.899, n_bets=293
- roi_focus: score=0.0993, bet_type=win, ev=0.36, slip=5.00%, roi=0.899, n_bets=293
- balanced: score=0.3965, bet_type=win, ev=0.36, slip=5.00%, roi=0.899, n_bets=293
- stability_focus: score=0.6423, bet_type=win, ev=0.36, slip=5.00%, roi=0.899, n_bets=293

## Regime Decision

- lookback_months: `3`
- regime_score: `35.6`
- suggested_mode: `offseason_lowrisk`
- window: `2024-11-24 ~ 2025-02-23`
- roi: `0.722`
- max_drawdown: `-0.2%`
- hit_rate: `9.1%`
- avg_odds: `6.74`
- bet_density(件/日): `3.14`
- thresholds: `winter=70.0, neutral=45.0`
