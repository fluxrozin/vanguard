# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v53_2023_2024_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `29340`
- best_threshold: `0.36`
- best_slippage: `5.00%`
- best_roi: `0.862`
- best_n_bets: `359`
- best_max_drawdown: `-0.4%`
- best_sharpe_ratio: `-2.427`
- best_selection_score: `0.1970`
- roi_slippage_3pct: `0.846`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.862 < 1.030
- 3%劣化時ROI不足: 0.846 < 1.000

## Weight Sensitivity (Top by Profile)

- configured: score=0.1970, bet_type=win, ev=0.36, slip=5.00%, roi=0.862, n_bets=359
- roi_focus: score=0.1480, bet_type=win, ev=0.36, slip=5.00%, roi=0.862, n_bets=359
- balanced: score=0.4440, bet_type=win, ev=0.36, slip=5.00%, roi=0.862, n_bets=359
- stability_focus: score=0.6390, bet_type=win, ev=0.36, slip=5.00%, roi=0.862, n_bets=359

## Regime Decision

- lookback_months: `3`
- regime_score: `47.0`
- suggested_mode: `neutral_hold`
- window: `2023-11-26 ~ 2024-02-25`
- roi: `0.824`
- max_drawdown: `-0.2%`
- hit_rate: `18.2%`
- avg_odds: `5.94`
- bet_density(件/日): `6.70`
- thresholds: `winter=70.0, neutral=45.0`
