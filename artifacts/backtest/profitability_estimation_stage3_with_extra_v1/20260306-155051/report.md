# Profitability Report: profitability_estimation_stage3_with_extra_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `42918`
- best_threshold: `0.00`
- best_slippage: `0.00%`
- best_roi: `0.438`
- best_n_bets: `6243`
- best_max_drawdown: `-354.1%`
- best_selection_score: `0.1000`
- roi_slippage_3pct: `0.555`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.438 < 1.030
- 3%劣化時ROI不足: 0.555 < 1.000
- DD超過: -354.1% < -20.0%

## Weight Sensitivity (Top by Profile)

- configured: score=0.1000, bet_type=place, ev=0.00, slip=5.00%, roi=0.555, n_bets=6233
- roi_focus: score=0.0500, bet_type=place, ev=0.00, slip=5.00%, roi=0.555, n_bets=6233
- balanced: score=0.2000, bet_type=place, ev=0.00, slip=5.00%, roi=0.555, n_bets=6233
- stability_focus: score=0.1000, bet_type=place, ev=0.00, slip=5.00%, roi=0.555, n_bets=6233
