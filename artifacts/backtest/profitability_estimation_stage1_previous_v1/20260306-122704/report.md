# Profitability Report: profitability_estimation_stage1_previous_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `42918`
- best_threshold: `0.00`
- best_slippage: `0.00%`
- best_roi: `0.457`
- best_n_bets: `6240`
- best_max_drawdown: `-341.5%`
- best_selection_score: `0.1000`
- roi_slippage_3pct: `0.553`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.457 < 1.030
- 3%劣化時ROI不足: 0.553 < 1.000
- DD超過: -341.5% < -20.0%

## Weight Sensitivity (Top by Profile)

- configured: score=0.1000, bet_type=place, ev=0.02, slip=5.00%, roi=0.553, n_bets=6227
- roi_focus: score=0.0500, bet_type=place, ev=0.02, slip=5.00%, roi=0.553, n_bets=6227
- balanced: score=0.2000, bet_type=place, ev=0.02, slip=5.00%, roi=0.553, n_bets=6227
- stability_focus: score=0.1000, bet_type=place, ev=0.02, slip=5.00%, roi=0.553, n_bets=6227
