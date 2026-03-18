# Profitability Report: profitability_estimation_stage2_operation_offseason_lowrisk_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `26286`
- best_threshold: `0.24`
- best_slippage: `5.00%`
- best_roi: `1.079`
- best_n_bets: `451`
- best_max_drawdown: `-0.3%`
- best_selection_score: `0.4429`
- roi_slippage_3pct: `1.066`
- decision: `PASS`

## Decision Reasons

- 採用基準を満たす

## Weight Sensitivity (Top by Profile)

- configured: score=0.4429, bet_type=win, ev=0.24, slip=5.00%, roi=1.079, n_bets=451
- roi_focus: score=0.2609, bet_type=win, ev=0.24, slip=5.00%, roi=1.079, n_bets=451
- balanced: score=0.4890, bet_type=win, ev=0.24, slip=5.00%, roi=1.079, n_bets=451
- stability_focus: score=0.6695, bet_type=win, ev=0.24, slip=5.00%, roi=1.079, n_bets=451

## Regime Decision

- lookback_months: `3`
- regime_score: `46.1`
- suggested_mode: `neutral_hold`
- window: `2025-07-27 ~ 2025-10-26`
- roi: `0.925`
- max_drawdown: `-0.2%`
- hit_rate: `13.0%`
- avg_odds: `11.99`
- bet_density(件/日): `5.03`
- thresholds: `winter=70.0, neutral=45.0`
