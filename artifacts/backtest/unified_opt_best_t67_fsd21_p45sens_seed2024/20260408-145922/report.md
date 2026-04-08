# Profitability Report: unified_opt_best_t67_fsd21_p45sens_seed2024

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `128478`
- best_threshold: `0.40`
- best_slippage: `5.00%`
- best_roi: `1.362`
- best_n_bets: `101`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `3.191`
- best_selection_score: `0.4731`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `1.338`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.996`
- safety_margin_alpha: `+0.096`
- decision: `FAIL`

## Decision Reasons

- 件数不足: 101 < 150

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 515.07 |
| 2 | `implied_prob` | 443.20 |
| 3 | `te_trainer_cd` | 233.67 |
| 4 | `te_jockey_cd` | 143.53 |
| 5 | `extra_eval_vs_market` | 136.73 |
| 6 | `extra_eval_x_odds_rank` | 132.73 |
| 7 | `popularity` | 87.40 |
| 8 | `bracket_position_ratio` | 74.13 |
| 9 | `trainer_career_starts` | 73.60 |
| 10 | `jockey_year_win_rate` | 72.33 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.4731, bet_type=win, ev=0.40, slip=5.00%, roi=1.362, n_bets=101
- roi_focus: score=0.4096, bet_type=win, ev=0.40, slip=5.00%, roi=1.362, n_bets=101
- balanced: score=0.5719, bet_type=win, ev=0.40, slip=3.00%, roi=1.338, n_bets=120
- stability_focus: score=0.7460, bet_type=win, ev=0.40, slip=3.00%, roi=1.338, n_bets=120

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
