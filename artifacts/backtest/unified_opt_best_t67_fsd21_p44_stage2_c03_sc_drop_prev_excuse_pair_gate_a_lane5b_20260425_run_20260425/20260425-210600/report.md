# Profitability Report: unified_opt_best_t67_fsd21_p44_stage2_c03_sc_drop_prev_excuse_pair_gate_a_lane5b_20260425_run_20260425

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `128478`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.964`
- best_n_bets: `246`
- best_max_drawdown: `-0.2%`
- best_sharpe_ratio: `-0.433`
- best_selection_score: `0.1991`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `0.964`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.964 < 1.030
- 3%劣化時ROI不足: 0.964 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 498.13 |
| 2 | `implied_prob` | 412.93 |
| 3 | `te_trainer_cd` | 224.33 |
| 4 | `extra_eval_vs_market` | 145.93 |
| 5 | `te_jockey_cd` | 145.07 |
| 6 | `extra_eval_x_odds_rank` | 134.67 |
| 7 | `popularity` | 110.87 |
| 8 | `odds_rank_ratio` | 90.67 |
| 9 | `ability_vs_market` | 82.60 |
| 10 | `avg_speed_3r` | 78.87 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1991, bet_type=win, ev=0.30, slip=3.00%, roi=0.964, n_bets=246
- roi_focus: score=0.0997, bet_type=win, ev=0.30, slip=3.00%, roi=0.964, n_bets=246
- balanced: score=0.3985, bet_type=win, ev=0.30, slip=3.00%, roi=0.964, n_bets=246
- stability_focus: score=0.6467, bet_type=win, ev=0.30, slip=3.00%, roi=0.964, n_bets=246

## Regime Decision

- lookback_months: `3`
- regime_score: `25.0`
- suggested_mode: `offseason_lowrisk`
- window: `2026-01-06 ~ 2026-04-05`
- roi: `0.000`
- max_drawdown: `0.0%`
- hit_rate: `0.0%`
- avg_odds: `0.00`
- bet_density(件/日): `0.00`
- thresholds: `winter=70.0, neutral=45.0`
