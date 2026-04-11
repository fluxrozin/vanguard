# Profitability Report: unified_opt_best_t67_fsd21_p44_drop_sc_gate_concern

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `128478`
- best_threshold: `0.40`
- best_slippage: `3.00%`
- best_roi: `1.450`
- best_n_bets: `128`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `4.350`
- best_selection_score: `0.5521`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `1.450`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.997`
- safety_margin_alpha: `+0.097`
- decision: `FAIL`

## Decision Reasons

- 件数不足: 128 < 150

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 487.80 |
| 2 | `implied_prob` | 475.53 |
| 3 | `te_trainer_cd` | 238.33 |
| 4 | `extra_eval_vs_market` | 144.33 |
| 5 | `te_jockey_cd` | 134.47 |
| 6 | `extra_eval_x_odds_rank` | 124.53 |
| 7 | `popularity` | 100.93 |
| 8 | `avg_speed_3r` | 78.87 |
| 9 | `trainer_career_starts` | 75.33 |
| 10 | `bracket_position_ratio` | 74.20 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.5521, bet_type=win, ev=0.40, slip=3.00%, roi=1.450, n_bets=128
- roi_focus: score=0.4975, bet_type=win, ev=0.40, slip=3.00%, roi=1.450, n_bets=128
- balanced: score=0.6471, bet_type=win, ev=0.40, slip=3.00%, roi=1.450, n_bets=128
- stability_focus: score=0.7908, bet_type=win, ev=0.40, slip=3.00%, roi=1.450, n_bets=128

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
