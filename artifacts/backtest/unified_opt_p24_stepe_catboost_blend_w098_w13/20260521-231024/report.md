# Profitability Report: unified_opt_p24_stepe_catboost_blend_w098_w13

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `134499`
- best_threshold: `0.38`
- best_slippage: `3.00%`
- best_roi: `1.317`
- best_n_bets: `125`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `3.203`
- best_selection_score: `0.4446`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `1.317`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.994`
- safety_margin_alpha: `+0.094`
- decision: `FAIL`

## Decision Reasons

- 件数不足: 125 < 150

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 508.00 |
| 2 | `implied_prob` | 484.67 |
| 3 | `te_trainer_cd` | 220.07 |
| 4 | `te_jockey_cd` | 142.47 |
| 5 | `extra_eval_vs_market` | 131.53 |
| 6 | `extra_eval_x_odds_rank` | 103.53 |
| 7 | `popularity` | 90.13 |
| 8 | `trainer_career_starts` | 76.73 |
| 9 | `prev_speed_nishida` | 76.33 |
| 10 | `avg_speed_3r` | 76.33 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.4446, bet_type=win, ev=0.38, slip=3.00%, roi=1.317, n_bets=125
- roi_focus: score=0.3766, bet_type=win, ev=0.38, slip=3.00%, roi=1.317, n_bets=125
- balanced: score=0.5642, bet_type=win, ev=0.38, slip=3.00%, roi=1.317, n_bets=125
- stability_focus: score=0.7423, bet_type=win, ev=0.38, slip=3.00%, roi=1.317, n_bets=125

## Regime Decision

- lookback_months: `3`
- regime_score: `25.0`
- suggested_mode: `offseason_lowrisk`
- window: `2026-02-18 ~ 2026-05-17`
- roi: `0.000`
- max_drawdown: `0.0%`
- hit_rate: `0.0%`
- avg_odds: `0.00`
- bet_density(件/日): `0.00`
- thresholds: `winter=70.0, neutral=45.0`
