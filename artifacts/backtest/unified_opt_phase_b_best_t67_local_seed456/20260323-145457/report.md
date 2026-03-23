# Profitability Report: unified_opt_phase_b_best_t67_local_seed456

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `125797`
- best_threshold: `0.40`
- best_slippage: `3.00%`
- best_roi: `1.424`
- best_n_bets: `153`
- best_max_drawdown: `-0.2%`
- best_sharpe_ratio: `3.947`
- best_selection_score: `0.5376`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.068`
- roi_slippage_3pct: `1.424`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.997`
- safety_margin_alpha: `+0.097`
- decision: `PASS`

## Decision Reasons

- 採用基準を満たす

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 502.29 |
| 2 | `implied_prob` | 479.36 |
| 3 | `te_trainer_cd` | 293.21 |
| 4 | `te_jockey_cd` | 183.50 |
| 5 | `extra_eval_vs_market` | 123.29 |
| 6 | `trainer_career_win_rate` | 110.57 |
| 7 | `trainer_career_starts` | 103.29 |
| 8 | `avg_speed_3r` | 102.57 |
| 9 | `relative_ability` | 98.71 |
| 10 | `interval_days` | 93.36 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.5376, bet_type=win, ev=0.40, slip=3.00%, roi=1.424, n_bets=153
- roi_focus: score=0.4808, bet_type=win, ev=0.40, slip=3.00%, roi=1.424, n_bets=153
- balanced: score=0.6521, bet_type=win, ev=0.40, slip=3.00%, roi=1.424, n_bets=153
- stability_focus: score=0.7937, bet_type=win, ev=0.40, slip=3.00%, roi=1.424, n_bets=153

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
