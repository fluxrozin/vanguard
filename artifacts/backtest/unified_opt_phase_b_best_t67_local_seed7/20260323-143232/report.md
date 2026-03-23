# Profitability Report: unified_opt_phase_b_best_t67_local_seed7

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `125797`
- best_threshold: `0.36`
- best_slippage: `3.00%`
- best_roi: `1.314`
- best_n_bets: `202`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `3.405`
- best_selection_score: `0.4502`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.068`
- roi_slippage_3pct: `1.314`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.995`
- safety_margin_alpha: `+0.095`
- decision: `PASS`

## Decision Reasons

- 採用基準を満たす

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 515.07 |
| 2 | `implied_prob` | 463.93 |
| 3 | `te_trainer_cd` | 280.21 |
| 4 | `te_jockey_cd` | 173.64 |
| 5 | `extra_eval_vs_market` | 142.14 |
| 6 | `trainer_career_win_rate` | 106.93 |
| 7 | `avg_speed_3r` | 106.79 |
| 8 | `interval_days` | 104.21 |
| 9 | `jockey_year_win_rate` | 101.21 |
| 10 | `bracket_position_ratio` | 95.64 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.4502, bet_type=win, ev=0.36, slip=3.00%, roi=1.314, n_bets=202
- roi_focus: score=0.3822, bet_type=win, ev=0.36, slip=3.00%, roi=1.314, n_bets=202
- balanced: score=0.5869, bet_type=win, ev=0.36, slip=3.00%, roi=1.314, n_bets=202
- stability_focus: score=0.7567, bet_type=win, ev=0.36, slip=3.00%, roi=1.314, n_bets=202

## Regime Decision

- lookback_months: `3`
- regime_score: `25.0`
- suggested_mode: `offseason_lowrisk`
- window: `2025-12-16 ~ 2026-03-15`
- roi: `0.000`
- max_drawdown: `0.0%`
- hit_rate: `0.0%`
- avg_odds: `0.00`
- bet_density(件/日): `0.00`
- thresholds: `winter=70.0, neutral=45.0`
