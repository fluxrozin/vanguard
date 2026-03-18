# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v2_2024_2025_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `27846`
- best_threshold: `0.32`
- best_slippage: `5.00%`
- best_roi: `0.802`
- best_n_bets: `389`
- best_max_drawdown: `-0.4%`
- best_selection_score: `0.2460`
- roi_slippage_3pct: `0.826`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.802 < 1.030
- 3%劣化時ROI不足: 0.826 < 1.000

## Weight Sensitivity (Top by Profile)

- configured: score=0.2460, bet_type=win, ev=0.32, slip=5.00%, roi=0.802, n_bets=389
- roi_focus: score=0.1480, bet_type=win, ev=0.32, slip=5.00%, roi=0.802, n_bets=389
- balanced: score=0.4440, bet_type=win, ev=0.32, slip=5.00%, roi=0.802, n_bets=389
- stability_focus: score=0.6390, bet_type=win, ev=0.32, slip=5.00%, roi=0.802, n_bets=389

## Regime Decision

- lookback_months: `3`
- regime_score: `40.2`
- suggested_mode: `offseason_lowrisk`
- window: `2024-11-24 ~ 2025-02-23`
- roi: `0.763`
- max_drawdown: `-0.2%`
- hit_rate: `13.6%`
- avg_odds: `7.29`
- bet_density(件/日): `4.21`
- thresholds: `winter=70.0, neutral=45.0`
