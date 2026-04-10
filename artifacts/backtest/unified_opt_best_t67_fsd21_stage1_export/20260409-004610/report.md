# Profitability Report: unified_opt_best_t67_fsd21_stage1_export

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `128478`
- best_threshold: `0.40`
- best_slippage: `5.00%`
- best_roi: `1.412`
- best_n_bets: `83`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `3.514`
- best_selection_score: `0.5066`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `none`
- ranking_aux_weight: `0.000`
- roi_slippage_3pct: `1.368`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.997`
- safety_margin_alpha: `+0.097`
- decision: `FAIL`

## Decision Reasons

- 件数不足: 83 < 150

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 545.00 |
| 2 | `implied_prob` | 429.67 |
| 3 | `te_trainer_cd` | 234.20 |
| 4 | `te_jockey_cd` | 131.87 |
| 5 | `extra_eval_vs_market` | 120.47 |
| 6 | `extra_eval_x_odds_rank` | 111.27 |
| 7 | `popularity` | 99.40 |
| 8 | `bracket_position_ratio` | 76.80 |
| 9 | `odds_rank_ratio` | 76.60 |
| 10 | `avg_speed_3r` | 76.40 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.5066, bet_type=win, ev=0.40, slip=5.00%, roi=1.412, n_bets=83
- roi_focus: score=0.4483, bet_type=win, ev=0.40, slip=5.00%, roi=1.412, n_bets=83
- balanced: score=0.6160, bet_type=win, ev=0.34, slip=3.00%, roi=1.368, n_bets=146
- stability_focus: score=0.7738, bet_type=win, ev=0.34, slip=3.00%, roi=1.368, n_bets=146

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
