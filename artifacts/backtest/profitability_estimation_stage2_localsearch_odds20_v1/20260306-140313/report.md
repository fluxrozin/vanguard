# Profitability Report: profitability_estimation_stage2_localsearch_odds20_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `42918`
- best_threshold: `0.14`
- best_slippage: `1.00%`
- best_roi: `0.892`
- best_n_bets: `978`
- best_max_drawdown: `-1.6%`
- best_selection_score: `0.1883`
- roi_slippage_3pct: `0.814`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.892 < 1.030
- 3%劣化時ROI不足: 0.814 < 1.000

## Weight Sensitivity (Top by Profile)

- configured: score=0.1883, bet_type=win, ev=0.14, slip=1.00%, roi=0.892, n_bets=978
- roi_focus: score=0.1422, bet_type=win, ev=0.14, slip=1.00%, roi=0.892, n_bets=978
- balanced: score=0.4266, bet_type=win, ev=0.14, slip=1.00%, roi=0.892, n_bets=978
- stability_focus: score=0.5610, bet_type=win, ev=0.14, slip=1.00%, roi=0.892, n_bets=978
