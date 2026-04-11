# Profitability Report: unified_opt_best_t67_fsd21_p44_drop_sc_improvement

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `128478`
- best_threshold: `0.40`
- best_slippage: `5.00%`
- best_roi: `1.324`
- best_n_bets: `98`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `2.819`
- best_selection_score: `0.4417`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `1.241`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.996`
- safety_margin_alpha: `+0.096`
- decision: `FAIL`

## Decision Reasons

- 件数不足: 98 < 150

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 485.87 |
| 2 | `implied_prob` | 473.47 |
| 3 | `te_trainer_cd` | 238.13 |
| 4 | `extra_eval_vs_market` | 144.13 |
| 5 | `te_jockey_cd` | 134.00 |
| 6 | `extra_eval_x_odds_rank` | 124.87 |
| 7 | `popularity` | 100.40 |
| 8 | `avg_speed_3r` | 78.47 |
| 9 | `bracket_position_ratio` | 74.93 |
| 10 | `trainer_career_starts` | 74.60 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.4417, bet_type=win, ev=0.40, slip=5.00%, roi=1.324, n_bets=98
- roi_focus: score=0.3745, bet_type=win, ev=0.40, slip=5.00%, roi=1.324, n_bets=98
- balanced: score=0.5557, bet_type=win, ev=0.40, slip=2.00%, roi=1.299, n_bets=127
- stability_focus: score=0.7375, bet_type=win, ev=0.40, slip=2.00%, roi=1.299, n_bets=127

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
