# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v43_2024_2025_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `27846`
- best_threshold: `0.36`
- best_slippage: `5.00%`
- best_roi: `0.907`
- best_n_bets: `285`
- best_max_drawdown: `-0.3%`
- best_sharpe_ratio: `-1.205`
- best_selection_score: `0.1980`
- roi_slippage_3pct: `0.930`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.907 < 1.030
- 3%劣化時ROI不足: 0.930 < 1.000

## Weight Sensitivity (Top by Profile)

- configured: score=0.1980, bet_type=win, ev=0.36, slip=5.00%, roi=0.907, n_bets=285
- roi_focus: score=0.0993, bet_type=win, ev=0.36, slip=5.00%, roi=0.907, n_bets=285
- balanced: score=0.3967, bet_type=win, ev=0.36, slip=5.00%, roi=0.907, n_bets=285
- stability_focus: score=0.6428, bet_type=win, ev=0.36, slip=5.00%, roi=0.907, n_bets=285

## Regime Decision

- lookback_months: `3`
- regime_score: `35.6`
- suggested_mode: `offseason_lowrisk`
- window: `2024-11-24 ~ 2025-02-23`
- roi: `0.730`
- max_drawdown: `-0.2%`
- hit_rate: `9.2%`
- avg_odds: `6.79`
- bet_density(件/日): `3.11`
- thresholds: `winter=70.0, neutral=45.0`
