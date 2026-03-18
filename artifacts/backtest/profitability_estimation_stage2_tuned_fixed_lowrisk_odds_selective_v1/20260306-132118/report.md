# Profitability Report: profitability_estimation_stage2_tuned_fixed_lowrisk_odds_selective_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `42918`
- best_threshold: `0.15`
- best_slippage: `5.00%`
- best_roi: `0.969`
- best_n_bets: `1430`
- best_max_drawdown: `-1.1%`
- best_selection_score: `0.1915`
- roi_slippage_3pct: `0.982`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.969 < 1.030
- 3%劣化時ROI不足: 0.982 < 1.000

## Weight Sensitivity (Top by Profile)

- configured: score=0.1915, bet_type=win, ev=0.15, slip=5.00%, roi=0.969, n_bets=1430
- roi_focus: score=0.1443, bet_type=win, ev=0.15, slip=5.00%, roi=0.969, n_bets=1430
- balanced: score=0.4329, bet_type=win, ev=0.15, slip=5.00%, roi=0.969, n_bets=1430
- stability_focus: score=0.5716, bet_type=win, ev=0.15, slip=5.00%, roi=0.969, n_bets=1430
