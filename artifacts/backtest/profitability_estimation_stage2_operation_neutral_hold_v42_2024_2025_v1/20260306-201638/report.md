# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v42_2024_2025_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `27846`
- best_threshold: `0.40`
- best_slippage: `5.00%`
- best_roi: `0.836`
- best_n_bets: `316`
- best_max_drawdown: `-0.3%`
- best_selection_score: `0.1978`
- roi_slippage_3pct: `0.868`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.836 < 1.030
- 3%劣化時ROI不足: 0.868 < 1.000

## Weight Sensitivity (Top by Profile)

- configured: score=0.1978, bet_type=win, ev=0.40, slip=5.00%, roi=0.836, n_bets=316
- roi_focus: score=0.0993, bet_type=win, ev=0.40, slip=5.00%, roi=0.836, n_bets=316
- balanced: score=0.3964, bet_type=win, ev=0.40, slip=5.00%, roi=0.836, n_bets=316
- stability_focus: score=0.6421, bet_type=win, ev=0.40, slip=5.00%, roi=0.836, n_bets=316

## Regime Decision

- lookback_months: `3`
- regime_score: `37.0`
- suggested_mode: `offseason_lowrisk`
- window: `2024-11-24 ~ 2025-02-23`
- roi: `0.699`
- max_drawdown: `-0.2%`
- hit_rate: `10.9%`
- avg_odds: `6.80`
- bet_density(件/日): `3.29`
- thresholds: `winter=70.0, neutral=45.0`
