# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v47_2024_2025_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `27846`
- best_threshold: `0.34`
- best_slippage: `3.00%`
- best_roi: `0.908`
- best_n_bets: `310`
- best_max_drawdown: `-0.3%`
- best_sharpe_ratio: `-1.299`
- best_selection_score: `0.1978`
- roi_slippage_3pct: `0.908`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.908 < 1.030
- 3%劣化時ROI不足: 0.908 < 1.000

## Weight Sensitivity (Top by Profile)

- configured: score=0.1978, bet_type=win, ev=0.34, slip=3.00%, roi=0.908, n_bets=310
- roi_focus: score=0.0993, bet_type=win, ev=0.34, slip=3.00%, roi=0.908, n_bets=310
- balanced: score=0.3963, bet_type=win, ev=0.34, slip=3.00%, roi=0.908, n_bets=310
- stability_focus: score=0.6419, bet_type=win, ev=0.34, slip=3.00%, roi=0.908, n_bets=310

## Regime Decision

- lookback_months: `3`
- regime_score: `43.1`
- suggested_mode: `offseason_lowrisk`
- window: `2024-11-24 ~ 2025-02-23`
- roi: `0.924`
- max_drawdown: `-0.1%`
- hit_rate: `12.5%`
- avg_odds: `6.60`
- bet_density(件/日): `3.43`
- thresholds: `winter=70.0, neutral=45.0`
