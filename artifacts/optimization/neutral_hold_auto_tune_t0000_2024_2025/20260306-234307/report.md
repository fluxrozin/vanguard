# Profitability Report: neutral_hold_auto_tune_t0000_2024_2025

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `27846`
- best_threshold: `0.34`
- best_slippage: `3.00%`
- best_roi: `0.901`
- best_n_bets: `315`
- best_max_drawdown: `-0.3%`
- best_sharpe_ratio: `-1.411`
- best_selection_score: `0.1977`
- roi_slippage_3pct: `0.901`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.901 < 1.030
- 3%劣化時ROI不足: 0.901 < 1.000

## Weight Sensitivity (Top by Profile)

- configured: score=0.1977, bet_type=win, ev=0.34, slip=3.00%, roi=0.901, n_bets=315
- roi_focus: score=0.0992, bet_type=win, ev=0.34, slip=3.00%, roi=0.901, n_bets=315
- balanced: score=0.3962, bet_type=win, ev=0.34, slip=3.00%, roi=0.901, n_bets=315
- stability_focus: score=0.6417, bet_type=win, ev=0.34, slip=3.00%, roi=0.901, n_bets=315

## Regime Decision

- lookback_months: `3`
- regime_score: `41.2`
- suggested_mode: `offseason_lowrisk`
- window: `2024-11-24 ~ 2025-02-23`
- roi: `0.914`
- max_drawdown: `-0.1%`
- hit_rate: `12.4%`
- avg_odds: `6.56`
- bet_density(件/日): `3.46`
- thresholds: `winter=70.0, neutral=45.0`
