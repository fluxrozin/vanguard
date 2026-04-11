# Profitability Report: unified_opt_best_t67_fsd21_p44_drop_sc_body_mention_ord

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `128478`
- best_threshold: `0.38`
- best_slippage: `3.00%`
- best_roi: `1.231`
- best_n_bets: `144`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `2.581`
- best_selection_score: `0.3818`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `1.231`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.994`
- safety_margin_alpha: `+0.094`
- decision: `FAIL`

## Decision Reasons

- 件数不足: 144 < 150

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 488.53 |
| 2 | `implied_prob` | 475.13 |
| 3 | `te_trainer_cd` | 237.33 |
| 4 | `extra_eval_vs_market` | 144.67 |
| 5 | `te_jockey_cd` | 131.67 |
| 6 | `extra_eval_x_odds_rank` | 125.00 |
| 7 | `popularity` | 100.93 |
| 8 | `avg_speed_3r` | 79.53 |
| 9 | `trainer_career_starts` | 75.73 |
| 10 | `bracket_position_ratio` | 74.07 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.3818, bet_type=win, ev=0.38, slip=3.00%, roi=1.231, n_bets=144
- roi_focus: score=0.3053, bet_type=win, ev=0.38, slip=3.00%, roi=1.231, n_bets=144
- balanced: score=0.5313, bet_type=win, ev=0.38, slip=3.00%, roi=1.231, n_bets=144
- stability_focus: score=0.7243, bet_type=win, ev=0.38, slip=3.00%, roi=1.231, n_bets=144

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
