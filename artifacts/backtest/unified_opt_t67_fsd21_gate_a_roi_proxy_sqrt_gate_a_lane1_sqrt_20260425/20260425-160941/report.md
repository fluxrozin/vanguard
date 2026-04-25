# Profitability Report: unified_opt_t67_fsd21_gate_a_roi_proxy_sqrt_gate_a_lane1_sqrt_20260425

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `129523`
- best_threshold: `0.40`
- best_slippage: `5.00%`
- best_roi: `0.807`
- best_n_bets: `8989`
- best_max_drawdown: `-9.0%`
- best_sharpe_ratio: `-6.209`
- best_selection_score: `0.1550`
- roi_proxy_weight_mode: `sqrt`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `0.803`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.807 < 1.030
- 3%劣化時ROI不足: 0.803 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 344.80 |
| 2 | `implied_prob` | 302.47 |
| 3 | `te_trainer_cd` | 245.60 |
| 4 | `te_jockey_cd` | 192.80 |
| 5 | `trainer_career_win_rate` | 123.27 |
| 6 | `bracket_position_ratio` | 120.13 |
| 7 | `extra_eval_x_odds_rank` | 119.47 |
| 8 | `trainer_career_starts` | 111.60 |
| 9 | `interval_days` | 103.73 |
| 10 | `consistency_3r` | 95.00 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1550, bet_type=win, ev=0.40, slip=5.00%, roi=0.807, n_bets=8989
- roi_focus: score=0.0850, bet_type=win, ev=0.40, slip=5.00%, roi=0.807, n_bets=8989
- balanced: score=0.3250, bet_type=win, ev=0.40, slip=5.00%, roi=0.807, n_bets=8989
- stability_focus: score=0.4851, bet_type=win, ev=0.40, slip=5.00%, roi=0.807, n_bets=8989

## Regime Decision

- lookback_months: `3`
- regime_score: `42.8`
- suggested_mode: `offseason_lowrisk`
- window: `2026-01-13 ~ 2026-04-12`
- roi: `0.898`
- max_drawdown: `-0.9%`
- hit_rate: `5.9%`
- avg_odds: `12.13`
- bet_density(件/日): `30.74`
- thresholds: `winter=70.0, neutral=45.0`
