# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_2024_2025_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `27846`
- best_threshold: `0.24`
- best_slippage: `5.00%`
- best_roi: `0.764`
- best_n_bets: `579`
- best_max_drawdown: `-0.7%`
- best_selection_score: `0.2932`
- roi_slippage_3pct: `0.769`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.764 < 1.030
- 3%劣化時ROI不足: 0.769 < 1.000

## Weight Sensitivity (Top by Profile)

- configured: score=0.2932, bet_type=win, ev=0.24, slip=5.00%, roi=0.764, n_bets=579
- roi_focus: score=0.1949, bet_type=win, ev=0.24, slip=5.00%, roi=0.764, n_bets=579
- balanced: score=0.4399, bet_type=win, ev=0.24, slip=5.00%, roi=0.764, n_bets=579
- stability_focus: score=0.6314, bet_type=win, ev=0.24, slip=5.00%, roi=0.764, n_bets=579

## Regime Decision

- lookback_months: `3`
- regime_score: `42.5`
- suggested_mode: `offseason_lowrisk`
- window: `2024-11-24 ~ 2025-02-23`
- roi: `0.796`
- max_drawdown: `-0.2%`
- hit_rate: `12.2%`
- avg_odds: `10.64`
- bet_density(件/日): `6.46`
- thresholds: `winter=70.0, neutral=45.0`
