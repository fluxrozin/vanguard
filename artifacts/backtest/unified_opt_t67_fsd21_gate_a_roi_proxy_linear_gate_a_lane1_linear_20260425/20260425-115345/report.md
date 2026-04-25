# Profitability Report: unified_opt_t67_fsd21_gate_a_roi_proxy_linear_gate_a_lane1_linear_20260425

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `129523`
- best_threshold: `0.30`
- best_slippage: `0.00%`
- best_roi: `0.810`
- best_n_bets: `9471`
- best_max_drawdown: `-9.6%`
- best_sharpe_ratio: `-5.241`
- best_selection_score: `0.1518`
- roi_proxy_weight_mode: `linear`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `0.810`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.810 < 1.030
- 3%劣化時ROI不足: 0.810 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 314.20 |
| 2 | `implied_prob` | 267.07 |
| 3 | `te_trainer_cd` | 226.47 |
| 4 | `te_jockey_cd` | 171.53 |
| 5 | `extra_eval_x_odds_rank` | 137.20 |
| 6 | `trainer_career_win_rate` | 114.00 |
| 7 | `interval_days` | 103.80 |
| 8 | `jockey_year_win_rate` | 99.00 |
| 9 | `prev_position` | 98.80 |
| 10 | `trainer_career_starts` | 98.07 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1518, bet_type=win, ev=0.30, slip=0.00%, roi=0.810, n_bets=9471
- roi_focus: score=0.0839, bet_type=win, ev=0.30, slip=0.00%, roi=0.810, n_bets=9471
- balanced: score=0.3196, bet_type=win, ev=0.30, slip=0.00%, roi=0.810, n_bets=9471
- stability_focus: score=0.4731, bet_type=win, ev=0.30, slip=0.00%, roi=0.810, n_bets=9471

## Regime Decision

- lookback_months: `3`
- regime_score: `60.8`
- suggested_mode: `neutral_hold`
- window: `2026-01-13 ~ 2026-04-12`
- roi: `0.991`
- max_drawdown: `-0.8%`
- hit_rate: `5.2%`
- avg_odds: `13.29`
- bet_density(件/日): `31.78`
- thresholds: `winter=70.0, neutral=45.0`
