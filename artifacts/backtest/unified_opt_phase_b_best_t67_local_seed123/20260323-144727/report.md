# Profitability Report: unified_opt_phase_b_best_t67_local_seed123

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `125797`
- best_threshold: `0.36`
- best_slippage: `1.00%`
- best_roi: `1.129`
- best_n_bets: `261`
- best_max_drawdown: `-0.2%`
- best_sharpe_ratio: `1.605`
- best_selection_score: `0.3018`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.068`
- roi_slippage_3pct: `1.082`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.995`
- safety_margin_alpha: `+0.095`
- decision: `PASS`

## Decision Reasons

- 採用基準を満たす

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `implied_prob` | 454.36 |
| 2 | `log_odds` | 436.57 |
| 3 | `te_trainer_cd` | 278.86 |
| 4 | `te_jockey_cd` | 184.29 |
| 5 | `extra_eval_vs_market` | 179.00 |
| 6 | `extra_eval_x_odds_rank` | 131.93 |
| 7 | `trainer_career_win_rate` | 116.07 |
| 8 | `popularity` | 111.00 |
| 9 | `trainer_career_starts` | 109.93 |
| 10 | `jockey_year_win_rate` | 103.86 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.3018, bet_type=win, ev=0.36, slip=1.00%, roi=1.129, n_bets=261
- roi_focus: score=0.2155, bet_type=win, ev=0.36, slip=1.00%, roi=1.129, n_bets=261
- balanced: score=0.4753, bet_type=win, ev=0.36, slip=1.00%, roi=1.129, n_bets=261
- stability_focus: score=0.6907, bet_type=win, ev=0.36, slip=1.00%, roi=1.129, n_bets=261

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
