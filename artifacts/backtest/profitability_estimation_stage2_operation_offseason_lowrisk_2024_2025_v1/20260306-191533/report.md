# Profitability Report: profitability_estimation_stage2_operation_offseason_lowrisk_2024_2025_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `27846`
- best_threshold: `0.30`
- best_slippage: `5.00%`
- best_roi: `0.809`
- best_n_bets: `452`
- best_max_drawdown: `-0.4%`
- best_selection_score: `0.3933`
- roi_slippage_3pct: `0.789`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.809 < 1.030
- 3%劣化時ROI不足: 0.789 < 1.000

## Weight Sensitivity (Top by Profile)

- configured: score=0.3933, bet_type=win, ev=0.30, slip=5.00%, roi=0.809, n_bets=452
- roi_focus: score=0.1967, bet_type=win, ev=0.30, slip=5.00%, roi=0.809, n_bets=452
- balanced: score=0.4433, bet_type=win, ev=0.30, slip=5.00%, roi=0.809, n_bets=452
- stability_focus: score=0.6377, bet_type=win, ev=0.30, slip=5.00%, roi=0.809, n_bets=452

## Regime Decision

- lookback_months: `3`
- regime_score: `41.3`
- suggested_mode: `offseason_lowrisk`
- window: `2024-11-24 ~ 2025-02-23`
- roi: `0.828`
- max_drawdown: `-0.2%`
- hit_rate: `13.6%`
- avg_odds: `8.49`
- bet_density(件/日): `5.00`
- thresholds: `winter=70.0, neutral=45.0`
