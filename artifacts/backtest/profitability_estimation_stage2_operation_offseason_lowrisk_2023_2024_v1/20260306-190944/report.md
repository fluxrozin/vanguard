# Profitability Report: profitability_estimation_stage2_operation_offseason_lowrisk_2023_2024_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `29340`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.700`
- best_n_bets: `618`
- best_max_drawdown: `-1.2%`
- best_selection_score: `0.3824`
- roi_slippage_3pct: `0.700`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.700 < 1.030
- 3%劣化時ROI不足: 0.700 < 1.000

## Weight Sensitivity (Top by Profile)

- configured: score=0.3824, bet_type=win, ev=0.30, slip=3.00%, roi=0.700, n_bets=618
- roi_focus: score=0.1912, bet_type=win, ev=0.30, slip=3.00%, roi=0.700, n_bets=618
- balanced: score=0.4324, bet_type=win, ev=0.30, slip=3.00%, roi=0.700, n_bets=618
- stability_focus: score=0.6177, bet_type=win, ev=0.30, slip=3.00%, roi=0.700, n_bets=618

## Regime Decision

- lookback_months: `3`
- regime_score: `48.7`
- suggested_mode: `neutral_hold`
- window: `2023-11-26 ~ 2024-02-25`
- roi: `0.715`
- max_drawdown: `-0.4%`
- hit_rate: `14.8%`
- avg_odds: `7.92`
- bet_density(件/日): `9.52`
- thresholds: `winter=70.0, neutral=45.0`
