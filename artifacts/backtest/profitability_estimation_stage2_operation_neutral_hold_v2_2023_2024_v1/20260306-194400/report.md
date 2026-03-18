# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v2_2023_2024_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `29340`
- best_threshold: `0.28`
- best_slippage: `5.00%`
- best_roi: `0.745`
- best_n_bets: `543`
- best_max_drawdown: `-0.9%`
- best_selection_score: `0.2407`
- roi_slippage_3pct: `0.750`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.745 < 1.030
- 3%劣化時ROI不足: 0.750 < 1.000

## Weight Sensitivity (Top by Profile)

- configured: score=0.2407, bet_type=win, ev=0.28, slip=5.00%, roi=0.745, n_bets=543
- roi_focus: score=0.1453, bet_type=win, ev=0.28, slip=5.00%, roi=0.745, n_bets=543
- balanced: score=0.4360, bet_type=win, ev=0.28, slip=5.00%, roi=0.745, n_bets=543
- stability_focus: score=0.6244, bet_type=win, ev=0.28, slip=5.00%, roi=0.745, n_bets=543

## Regime Decision

- lookback_months: `3`
- regime_score: `48.2`
- suggested_mode: `neutral_hold`
- window: `2023-11-26 ~ 2024-02-25`
- roi: `0.763`
- max_drawdown: `-0.3%`
- hit_rate: `15.5%`
- avg_odds: `7.12`
- bet_density(件/日): `8.85`
- thresholds: `winter=70.0, neutral=45.0`
