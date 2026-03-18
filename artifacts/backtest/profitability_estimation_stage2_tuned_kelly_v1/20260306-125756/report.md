# Profitability Report: profitability_estimation_stage2_tuned_kelly_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fractional_kelly`
- best_bet_type: `win`
- rows(predictions): `42918`
- best_threshold: `0.04`
- best_slippage: `0.00%`
- best_roi: `0.563`
- best_n_bets: `3067`
- best_max_drawdown: `-358.3%`
- best_selection_score: `0.1000`
- roi_slippage_3pct: `0.548`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.563 < 1.030
- 3%劣化時ROI不足: 0.548 < 1.000
- DD超過: -358.3% < -20.0%

## Weight Sensitivity (Top by Profile)

- configured: score=0.1000, bet_type=win, ev=0.10, slip=0.00%, roi=0.563, n_bets=3065
- roi_focus: score=0.0500, bet_type=win, ev=0.10, slip=0.00%, roi=0.563, n_bets=3065
- balanced: score=0.2000, bet_type=win, ev=0.10, slip=0.00%, roi=0.563, n_bets=3065
- stability_focus: score=0.1000, bet_type=win, ev=0.10, slip=0.00%, roi=0.563, n_bets=3065
