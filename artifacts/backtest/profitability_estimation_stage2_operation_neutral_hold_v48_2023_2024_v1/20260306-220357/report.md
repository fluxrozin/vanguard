# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v48_2023_2024_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `29340`
- best_threshold: `0.36`
- best_slippage: `5.00%`
- best_roi: `0.789`
- best_n_bets: `360`
- best_max_drawdown: `-0.5%`
- best_sharpe_ratio: `-3.972`
- best_selection_score: `0.1962`
- roi_slippage_3pct: `0.786`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.789 < 1.030
- 3%劣化時ROI不足: 0.786 < 1.000

## Weight Sensitivity (Top by Profile)

- configured: score=0.1962, bet_type=win, ev=0.36, slip=5.00%, roi=0.789, n_bets=360
- roi_focus: score=0.1475, bet_type=win, ev=0.36, slip=5.00%, roi=0.789, n_bets=360
- balanced: score=0.4424, bet_type=win, ev=0.36, slip=5.00%, roi=0.789, n_bets=360
- stability_focus: score=0.6361, bet_type=win, ev=0.36, slip=5.00%, roi=0.789, n_bets=360

## Regime Decision

- lookback_months: `3`
- regime_score: `44.7`
- suggested_mode: `offseason_lowrisk`
- window: `2023-11-26 ~ 2024-02-25`
- roi: `0.751`
- max_drawdown: `-0.2%`
- hit_rate: `15.4%`
- avg_odds: `6.54`
- bet_density(件/日): `6.48`
- thresholds: `winter=70.0, neutral=45.0`
