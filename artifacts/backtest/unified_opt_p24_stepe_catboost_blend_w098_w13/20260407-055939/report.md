# Profitability Report: unified_opt_p24_stepe_catboost_blend_w098_w13

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `128478`
- best_threshold: `0.40`
- best_slippage: `1.00%`
- best_roi: `1.426`
- best_n_bets: `139`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `4.091`
- best_selection_score: `0.5365`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `1.366`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.998`
- safety_margin_alpha: `+0.098`
- decision: `FAIL`

## Decision Reasons

- 件数不足: 139 < 150

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `implied_prob` | 470.47 |
| 2 | `log_odds` | 452.33 |
| 3 | `te_trainer_cd` | 240.33 |
| 4 | `extra_eval_vs_market` | 147.73 |
| 5 | `te_jockey_cd` | 133.80 |
| 6 | `extra_eval_x_odds_rank` | 105.20 |
| 7 | `popularity` | 103.60 |
| 8 | `odds_rank_ratio` | 95.47 |
| 9 | `avg_speed_3r` | 76.20 |
| 10 | `prev_speed_nishida` | 75.00 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.5365, bet_type=win, ev=0.40, slip=1.00%, roi=1.426, n_bets=139
- roi_focus: score=0.4795, bet_type=win, ev=0.40, slip=1.00%, roi=1.426, n_bets=139
- balanced: score=0.6436, bet_type=win, ev=0.40, slip=1.00%, roi=1.426, n_bets=139
- stability_focus: score=0.7898, bet_type=win, ev=0.38, slip=1.00%, roi=1.406, n_bets=158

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
