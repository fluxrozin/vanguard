# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_2023_2024_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `29340`
- best_threshold: `0.26`
- best_slippage: `5.00%`
- best_roi: `0.723`
- best_n_bets: `732`
- best_max_drawdown: `-1.2%`
- best_selection_score: `0.2880`
- roi_slippage_3pct: `0.696`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.723 < 1.030
- 3%劣化時ROI不足: 0.696 < 1.000

## Weight Sensitivity (Top by Profile)

- configured: score=0.2880, bet_type=win, ev=0.26, slip=5.00%, roi=0.723, n_bets=732
- roi_focus: score=0.1910, bet_type=win, ev=0.26, slip=5.00%, roi=0.723, n_bets=732
- balanced: score=0.4320, bet_type=win, ev=0.26, slip=5.00%, roi=0.723, n_bets=732
- stability_focus: score=0.6171, bet_type=win, ev=0.26, slip=5.00%, roi=0.723, n_bets=732

## Regime Decision

- lookback_months: `3`
- regime_score: `47.8`
- suggested_mode: `neutral_hold`
- window: `2023-11-26 ~ 2024-02-25`
- roi: `0.607`
- max_drawdown: `-0.5%`
- hit_rate: `12.7%`
- avg_odds: `9.24`
- bet_density(件/日): `10.52`
- thresholds: `winter=70.0, neutral=45.0`
