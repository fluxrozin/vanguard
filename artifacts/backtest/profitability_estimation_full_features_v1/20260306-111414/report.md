# Profitability Report: profitability_estimation_full_features_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `42918`
- best_threshold: `0.00`
- best_slippage: `0.00%`
- best_roi: `0.535`
- best_n_bets: `6234`
- best_max_drawdown: `-241.9%`
- best_selection_score: `0.1000`
- roi_slippage_3pct: `0.571`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.535 < 1.030
- 3%劣化時ROI不足: 0.571 < 1.000
- DD超過: -241.9% < -20.0%

## Weight Sensitivity (Top by Profile)

- configured: score=0.1000, bet_type=place, ev=0.06, slip=0.00%, roi=0.571, n_bets=6223
- roi_focus: score=0.0500, bet_type=place, ev=0.06, slip=0.00%, roi=0.571, n_bets=6223
- balanced: score=0.2000, bet_type=place, ev=0.06, slip=0.00%, roi=0.571, n_bets=6223
- stability_focus: score=0.1000, bet_type=place, ev=0.06, slip=0.00%, roi=0.571, n_bets=6223
