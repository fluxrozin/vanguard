# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v4_2024_2025_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `27846`
- best_threshold: `0.36`
- best_slippage: `5.00%`
- best_roi: `0.886`
- best_n_bets: `318`
- best_max_drawdown: `-0.3%`
- best_selection_score: `0.1979`
- roi_slippage_3pct: `0.926`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.886 < 1.030
- 3%劣化時ROI不足: 0.926 < 1.000

## Weight Sensitivity (Top by Profile)

- configured: score=0.1979, bet_type=win, ev=0.36, slip=5.00%, roi=0.886, n_bets=318
- roi_focus: score=0.1486, bet_type=win, ev=0.36, slip=5.00%, roi=0.886, n_bets=318
- balanced: score=0.4458, bet_type=win, ev=0.36, slip=5.00%, roi=0.886, n_bets=318
- stability_focus: score=0.6424, bet_type=win, ev=0.36, slip=5.00%, roi=0.886, n_bets=318

## Regime Decision

- lookback_months: `3`
- regime_score: `37.5`
- suggested_mode: `offseason_lowrisk`
- window: `2024-11-24 ~ 2025-02-23`
- roi: `0.718`
- max_drawdown: `-0.2%`
- hit_rate: `11.2%`
- avg_odds: `6.25`
- bet_density(件/日): `3.50`
- thresholds: `winter=70.0, neutral=45.0`
