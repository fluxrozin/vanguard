# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v52_2023_2024_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `29340`
- best_threshold: `0.36`
- best_slippage: `5.00%`
- best_roi: `0.848`
- best_n_bets: `341`
- best_max_drawdown: `-0.4%`
- best_sharpe_ratio: `-2.635`
- best_selection_score: `0.1970`
- roi_slippage_3pct: `0.845`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.848 < 1.030
- 3%劣化時ROI不足: 0.845 < 1.000

## Weight Sensitivity (Top by Profile)

- configured: score=0.1970, bet_type=win, ev=0.36, slip=5.00%, roi=0.848, n_bets=341
- roi_focus: score=0.1480, bet_type=win, ev=0.36, slip=5.00%, roi=0.848, n_bets=341
- balanced: score=0.4440, bet_type=win, ev=0.36, slip=5.00%, roi=0.848, n_bets=341
- stability_focus: score=0.6390, bet_type=win, ev=0.36, slip=5.00%, roi=0.848, n_bets=341

## Regime Decision

- lookback_months: `3`
- regime_score: `45.2`
- suggested_mode: `neutral_hold`
- window: `2023-11-26 ~ 2024-02-25`
- roi: `0.797`
- max_drawdown: `-0.2%`
- hit_rate: `16.4%`
- avg_odds: `6.20`
- bet_density(件/日): `6.33`
- thresholds: `winter=70.0, neutral=45.0`
