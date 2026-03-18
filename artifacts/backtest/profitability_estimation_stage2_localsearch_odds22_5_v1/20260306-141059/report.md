# Profitability Report: profitability_estimation_stage2_localsearch_odds22_5_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `42918`
- best_threshold: `0.19`
- best_slippage: `1.00%`
- best_roi: `0.946`
- best_n_bets: `1068`
- best_max_drawdown: `-1.1%`
- best_selection_score: `0.1917`
- roi_slippage_3pct: `0.918`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.946 < 1.030
- 3%劣化時ROI不足: 0.918 < 1.000

## Weight Sensitivity (Top by Profile)

- configured: score=0.1917, bet_type=win, ev=0.19, slip=1.00%, roi=0.946, n_bets=1068
- roi_focus: score=0.1445, bet_type=win, ev=0.19, slip=1.00%, roi=0.946, n_bets=1068
- balanced: score=0.4334, bet_type=win, ev=0.19, slip=1.00%, roi=0.946, n_bets=1068
- stability_focus: score=0.5723, bet_type=win, ev=0.19, slip=1.00%, roi=0.946, n_bets=1068
