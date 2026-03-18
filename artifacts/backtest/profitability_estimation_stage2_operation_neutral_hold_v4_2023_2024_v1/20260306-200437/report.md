# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v4_2023_2024_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `29340`
- best_threshold: `0.36`
- best_slippage: `5.00%`
- best_roi: `0.821`
- best_n_bets: `389`
- best_max_drawdown: `-0.5%`
- best_selection_score: `0.1964`
- roi_slippage_3pct: `0.811`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.821 < 1.030
- 3%劣化時ROI不足: 0.811 < 1.000

## Weight Sensitivity (Top by Profile)

- configured: score=0.1964, bet_type=win, ev=0.36, slip=5.00%, roi=0.821, n_bets=389
- roi_focus: score=0.1476, bet_type=win, ev=0.36, slip=5.00%, roi=0.821, n_bets=389
- balanced: score=0.4428, bet_type=win, ev=0.36, slip=5.00%, roi=0.821, n_bets=389
- stability_focus: score=0.6369, bet_type=win, ev=0.36, slip=5.00%, roi=0.821, n_bets=389

## Regime Decision

- lookback_months: `3`
- regime_score: `47.2`
- suggested_mode: `neutral_hold`
- window: `2023-11-26 ~ 2024-02-25`
- roi: `0.784`
- max_drawdown: `-0.2%`
- hit_rate: `17.8%`
- avg_odds: `5.90`
- bet_density(件/日): `7.07`
- thresholds: `winter=70.0, neutral=45.0`
