# Profitability Report: profitability_estimation_stage2_recent_robust_shift_plus1m_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `26074`
- best_threshold: `0.17`
- best_slippage: `0.00%`
- best_roi: `0.938`
- best_n_bets: `1285`
- best_max_drawdown: `-2.0%`
- best_selection_score: `0.1849`
- roi_slippage_3pct: `0.941`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.938 < 1.030
- 3%劣化時ROI不足: 0.941 < 1.000

## Weight Sensitivity (Top by Profile)

- configured: score=0.1849, bet_type=win, ev=0.17, slip=0.00%, roi=0.938, n_bets=1285
- roi_focus: score=0.1399, bet_type=win, ev=0.17, slip=0.00%, roi=0.938, n_bets=1285
- balanced: score=0.4197, bet_type=win, ev=0.17, slip=0.00%, roi=0.938, n_bets=1285
- stability_focus: score=0.5495, bet_type=win, ev=0.17, slip=0.00%, roi=0.938, n_bets=1285
