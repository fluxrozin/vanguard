# Profitability Report: profitability_estimation_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `42918`
- best_threshold: `0.00`
- best_slippage: `0.00%`
- best_roi: `0.831`
- best_n_bets: `5797`
- best_max_drawdown: `-114.5%`
- best_selection_score: `0.1000`
- roi_slippage_3pct: `0.836`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.831 < 1.030
- 3%劣化時ROI不足: 0.836 < 1.000
- DD超過: -1 < -0

## Weight Sensitivity (Top by Profile)

- configured: score=0.1000, bet_type=win, ev=0.02, slip=1.00%, roi=0.838, n_bets=5724
- roi_focus: score=0.0500, bet_type=win, ev=0.02, slip=1.00%, roi=0.838, n_bets=5724
- balanced: score=0.2000, bet_type=win, ev=0.02, slip=1.00%, roi=0.838, n_bets=5724
- stability_focus: score=0.1000, bet_type=win, ev=0.02, slip=1.00%, roi=0.838, n_bets=5724
