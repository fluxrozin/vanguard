# Profitability Report: unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `132527`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `1.050`
- best_n_bets: `250`
- best_max_drawdown: `-0.2%`
- best_sharpe_ratio: `0.669`
- best_selection_score: `0.2394`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `1.050`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `PASS`

## Decision Reasons

- 採用基準を満たす

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `implied_prob` | 505.87 |
| 2 | `log_odds` | 473.67 |
| 3 | `te_trainer_cd` | 234.53 |
| 4 | `te_jockey_cd` | 148.93 |
| 5 | `extra_eval_vs_market` | 129.87 |
| 6 | `extra_eval_x_odds_rank` | 104.07 |
| 7 | `popularity` | 99.87 |
| 8 | `avg_speed_3r` | 81.33 |
| 9 | `ability_vs_market` | 76.20 |
| 10 | `bracket_position_ratio` | 72.07 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.2394, bet_type=win, ev=0.30, slip=3.00%, roi=1.050, n_bets=250
- roi_focus: score=0.1450, bet_type=win, ev=0.30, slip=3.00%, roi=1.050, n_bets=250
- balanced: score=0.4287, bet_type=win, ev=0.30, slip=3.00%, roi=1.050, n_bets=250
- stability_focus: score=0.6642, bet_type=win, ev=0.30, slip=3.00%, roi=1.050, n_bets=250

## Regime Decision

- lookback_months: `3`
- regime_score: `25.0`
- suggested_mode: `offseason_lowrisk`
- window: `2026-02-04 ~ 2026-05-03`
- roi: `0.000`
- max_drawdown: `0.0%`
- hit_rate: `0.0%`
- avg_odds: `0.00`
- bet_density(件/日): `0.00`
- thresholds: `winter=70.0, neutral=45.0`
