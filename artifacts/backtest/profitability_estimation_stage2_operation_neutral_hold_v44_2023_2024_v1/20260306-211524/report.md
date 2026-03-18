# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v44_2023_2024_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `29340`
- best_threshold: `0.36`
- best_slippage: `5.00%`
- best_roi: `0.790`
- best_n_bets: `398`
- best_max_drawdown: `-0.5%`
- best_sharpe_ratio: `-4.338`
- best_selection_score: `0.1959`
- roi_slippage_3pct: `0.772`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.790 < 1.030
- 3%劣化時ROI不足: 0.772 < 1.000

## Weight Sensitivity (Top by Profile)

- configured: score=0.1959, bet_type=win, ev=0.36, slip=5.00%, roi=0.790, n_bets=398
- roi_focus: score=0.1473, bet_type=win, ev=0.36, slip=5.00%, roi=0.790, n_bets=398
- balanced: score=0.4418, bet_type=win, ev=0.36, slip=5.00%, roi=0.790, n_bets=398
- stability_focus: score=0.6350, bet_type=win, ev=0.36, slip=5.00%, roi=0.790, n_bets=398

## Regime Decision

- lookback_months: `3`
- regime_score: `46.8`
- suggested_mode: `neutral_hold`
- window: `2023-11-26 ~ 2024-02-25`
- roi: `0.747`
- max_drawdown: `-0.2%`
- hit_rate: `17.0%`
- avg_odds: `6.12`
- bet_density(件/日): `7.19`
- thresholds: `winter=70.0, neutral=45.0`
