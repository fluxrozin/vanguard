# Profitability Report: neutral_hold_auto_tune_t0010_2023_2024

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `29340`
- best_threshold: `0.36`
- best_slippage: `5.00%`
- best_roi: `0.830`
- best_n_bets: `345`
- best_max_drawdown: `-0.4%`
- best_sharpe_ratio: `-2.914`
- best_selection_score: `0.1968`
- roi_slippage_3pct: `0.818`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.830 < 1.030
- 3%劣化時ROI不足: 0.818 < 1.000

## Weight Sensitivity (Top by Profile)

- configured: score=0.1968, bet_type=win, ev=0.36, slip=5.00%, roi=0.830, n_bets=345
- roi_focus: score=0.1478, bet_type=win, ev=0.36, slip=5.00%, roi=0.830, n_bets=345
- balanced: score=0.4435, bet_type=win, ev=0.36, slip=5.00%, roi=0.830, n_bets=345
- stability_focus: score=0.6381, bet_type=win, ev=0.36, slip=5.00%, roi=0.830, n_bets=345

## Regime Decision

- lookback_months: `3`
- regime_score: `45.2`
- suggested_mode: `neutral_hold`
- window: `2023-11-26 ~ 2024-02-25`
- roi: `0.792`
- max_drawdown: `-0.2%`
- hit_rate: `16.3%`
- avg_odds: `6.30`
- bet_density(件/日): `6.37`
- thresholds: `winter=70.0, neutral=45.0`
