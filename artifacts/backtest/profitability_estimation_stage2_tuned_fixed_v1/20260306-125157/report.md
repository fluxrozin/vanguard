# Profitability Report: profitability_estimation_stage2_tuned_fixed_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `42918`
- best_threshold: `0.04`
- best_slippage: `0.00%`
- best_roi: `0.529`
- best_n_bets: `3132`
- best_max_drawdown: `-29.1%`
- best_selection_score: `0.1000`
- roi_slippage_3pct: `0.520`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.529 < 1.030
- 3%劣化時ROI不足: 0.520 < 1.000
- DD超過: -29.1% < -20.0%

## Weight Sensitivity (Top by Profile)

- configured: score=0.1000, bet_type=win, ev=0.10, slip=0.00%, roi=0.529, n_bets=3130
- roi_focus: score=0.0500, bet_type=win, ev=0.10, slip=0.00%, roi=0.529, n_bets=3130
- balanced: score=0.2000, bet_type=win, ev=0.10, slip=0.00%, roi=0.529, n_bets=3130
- stability_focus: score=0.1000, bet_type=win, ev=0.10, slip=0.00%, roi=0.529, n_bets=3130
