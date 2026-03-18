# Profitability Report: profitability_estimation_stage2_localsearch_odds27_5_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `42918`
- best_threshold: `0.22`
- best_slippage: `3.00%`
- best_roi: `0.908`
- best_n_bets: `1743`
- best_max_drawdown: `-2.5%`
- best_selection_score: `0.1814`
- roi_slippage_3pct: `0.908`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.908 < 1.030
- 3%劣化時ROI不足: 0.908 < 1.000

## Weight Sensitivity (Top by Profile)

- configured: score=0.1814, bet_type=win, ev=0.22, slip=3.00%, roi=0.908, n_bets=1743
- roi_focus: score=0.1376, bet_type=win, ev=0.22, slip=3.00%, roi=0.908, n_bets=1743
- balanced: score=0.4128, bet_type=win, ev=0.22, slip=3.00%, roi=0.908, n_bets=1743
- stability_focus: score=0.5379, bet_type=win, ev=0.22, slip=3.00%, roi=0.908, n_bets=1743
