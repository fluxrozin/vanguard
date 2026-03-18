# Profitability Report: profitability_estimation_stage2_tuned_fixed_lowrisk_odds_selective_tight_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `42918`
- best_threshold: `0.20`
- best_slippage: `5.00%`
- best_roi: `0.903`
- best_n_bets: `427`
- best_max_drawdown: `-0.6%`
- best_selection_score: `0.1953`
- roi_slippage_3pct: `0.882`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.903 < 1.030
- 3%劣化時ROI不足: 0.882 < 1.000

## Weight Sensitivity (Top by Profile)

- configured: score=0.1953, bet_type=win, ev=0.20, slip=5.00%, roi=0.903, n_bets=427
- roi_focus: score=0.1469, bet_type=win, ev=0.20, slip=5.00%, roi=0.903, n_bets=427
- balanced: score=0.4406, bet_type=win, ev=0.20, slip=5.00%, roi=0.903, n_bets=427
- stability_focus: score=0.5844, bet_type=win, ev=0.20, slip=5.00%, roi=0.903, n_bets=427
