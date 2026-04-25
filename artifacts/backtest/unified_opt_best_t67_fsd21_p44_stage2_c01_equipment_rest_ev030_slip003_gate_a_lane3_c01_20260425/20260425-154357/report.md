# Profitability Report: unified_opt_best_t67_fsd21_p44_stage2_c01_equipment_rest_ev030_slip003_gate_a_lane3_c01_20260425

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `128478`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.938`
- best_n_bets: `242`
- best_max_drawdown: `-0.2%`
- best_sharpe_ratio: `-0.792`
- best_selection_score: `0.1989`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `0.938`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.938 < 1.030
- 3%劣化時ROI不足: 0.938 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `implied_prob` | 505.80 |
| 2 | `log_odds` | 473.80 |
| 3 | `te_trainer_cd` | 233.47 |
| 4 | `te_jockey_cd` | 148.27 |
| 5 | `extra_eval_vs_market` | 127.67 |
| 6 | `extra_eval_x_odds_rank` | 103.93 |
| 7 | `popularity` | 100.73 |
| 8 | `avg_speed_3r` | 82.07 |
| 9 | `ability_vs_market` | 75.07 |
| 10 | `bracket_position_ratio` | 73.60 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1989, bet_type=win, ev=0.30, slip=3.00%, roi=0.938, n_bets=242
- roi_focus: score=0.0996, bet_type=win, ev=0.30, slip=3.00%, roi=0.938, n_bets=242
- balanced: score=0.3982, bet_type=win, ev=0.30, slip=3.00%, roi=0.938, n_bets=242
- stability_focus: score=0.6461, bet_type=win, ev=0.30, slip=3.00%, roi=0.938, n_bets=242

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
