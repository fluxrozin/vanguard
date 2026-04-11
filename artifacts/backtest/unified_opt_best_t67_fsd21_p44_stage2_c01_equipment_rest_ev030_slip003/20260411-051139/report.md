# Profitability Report: unified_opt_best_t67_fsd21_p44_stage2_c01_equipment_rest_ev030_slip003

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `128478`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `1.100`
- best_n_bets: `240`
- best_max_drawdown: `-0.2%`
- best_sharpe_ratio: `1.181`
- best_selection_score: `0.2790`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `1.100`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `PASS`

## Decision Reasons

- 採用基準を満たす

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 485.20 |
| 2 | `implied_prob` | 419.40 |
| 3 | `te_trainer_cd` | 230.20 |
| 4 | `extra_eval_vs_market` | 155.47 |
| 5 | `extra_eval_x_odds_rank` | 148.80 |
| 6 | `te_jockey_cd` | 141.53 |
| 7 | `popularity` | 122.53 |
| 8 | `ability_vs_market` | 84.33 |
| 9 | `avg_speed_3r` | 78.07 |
| 10 | `turn_vs_overall` | 75.00 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.2790, bet_type=win, ev=0.30, slip=3.00%, roi=1.100, n_bets=240
- roi_focus: score=0.1897, bet_type=win, ev=0.30, slip=3.00%, roi=1.100, n_bets=240
- balanced: score=0.4584, bet_type=win, ev=0.30, slip=3.00%, roi=1.100, n_bets=240
- stability_focus: score=0.6814, bet_type=win, ev=0.30, slip=3.00%, roi=1.100, n_bets=240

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
