# Profitability Report: unified_opt_phase_b_best_t67_local_seed42

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `125797`
- best_threshold: `0.34`
- best_slippage: `5.00%`
- best_roi: `1.370`
- best_n_bets: `199`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `3.838`
- best_selection_score: `0.4948`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.068`
- roi_slippage_3pct: `1.358`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.994`
- safety_margin_alpha: `+0.094`
- decision: `PASS`

## Decision Reasons

- 採用基準を満たす

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 475.64 |
| 2 | `implied_prob` | 464.50 |
| 3 | `te_trainer_cd` | 292.50 |
| 4 | `te_jockey_cd` | 172.64 |
| 5 | `extra_eval_vs_market` | 158.64 |
| 6 | `trainer_career_win_rate` | 118.00 |
| 7 | `trainer_career_starts` | 101.00 |
| 8 | `interval_days` | 99.79 |
| 9 | `jockey_year_win_rate` | 98.50 |
| 10 | `avg_speed_3r` | 91.64 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.4948, bet_type=win, ev=0.34, slip=5.00%, roi=1.370, n_bets=199
- roi_focus: score=0.4325, bet_type=win, ev=0.34, slip=5.00%, roi=1.370, n_bets=199
- balanced: score=0.6202, bet_type=win, ev=0.34, slip=5.00%, roi=1.370, n_bets=199
- stability_focus: score=0.7756, bet_type=win, ev=0.34, slip=5.00%, roi=1.370, n_bets=199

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
