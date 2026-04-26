# Profitability Report: unified_opt_best_t67_fsd21_p44_stage2_c03_rankblend_w010_gate_a_lane6b_20260426_run_20260426

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `128478`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `1.174`
- best_n_bets: `257`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `2.092`
- best_selection_score: `0.3387`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.100`
- roi_slippage_3pct: `1.174`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `PASS`

## Decision Reasons

- 採用基準を満たす

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 502.53 |
| 2 | `implied_prob` | 443.33 |
| 3 | `te_trainer_cd` | 238.53 |
| 4 | `te_jockey_cd` | 135.73 |
| 5 | `extra_eval_vs_market` | 129.40 |
| 6 | `extra_eval_x_odds_rank` | 121.00 |
| 7 | `popularity` | 84.80 |
| 8 | `avg_speed_3r` | 84.27 |
| 9 | `ability_vs_market` | 82.27 |
| 10 | `bracket_position_ratio` | 81.33 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.3387, bet_type=win, ev=0.30, slip=3.00%, roi=1.174, n_bets=257
- roi_focus: score=0.2566, bet_type=win, ev=0.30, slip=3.00%, roi=1.174, n_bets=257
- balanced: score=0.5034, bet_type=win, ev=0.30, slip=3.00%, roi=1.174, n_bets=257
- stability_focus: score=0.7083, bet_type=win, ev=0.30, slip=3.00%, roi=1.174, n_bets=257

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
