# Profitability Report: unified_opt_t67_fsd21_gate_a_rankblend_w15_gate_a_lane2_w15_20260425

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `129523`
- best_threshold: `0.34`
- best_slippage: `1.00%`
- best_roi: `1.052`
- best_n_bets: `307`
- best_max_drawdown: `-0.2%`
- best_sharpe_ratio: `0.625`
- best_selection_score: `0.2405`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.150`
- roi_slippage_3pct: `1.015`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.993`
- safety_margin_alpha: `+0.093`
- decision: `PASS`

## Decision Reasons

- 採用基準を満たす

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

- configured: score=0.2405, bet_type=win, ev=0.34, slip=1.00%, roi=1.052, n_bets=307
- roi_focus: score=0.1465, bet_type=win, ev=0.34, slip=1.00%, roi=1.052, n_bets=307
- balanced: score=0.4293, bet_type=win, ev=0.34, slip=1.00%, roi=1.052, n_bets=307
- stability_focus: score=0.6638, bet_type=win, ev=0.34, slip=1.00%, roi=1.052, n_bets=307

## Regime Decision

- lookback_months: `3`
- regime_score: `25.0`
- suggested_mode: `offseason_lowrisk`
- window: `2026-01-13 ~ 2026-04-12`
- roi: `0.000`
- max_drawdown: `0.0%`
- hit_rate: `0.0%`
- avg_odds: `0.00`
- bet_density(件/日): `0.00`
- thresholds: `winter=70.0, neutral=45.0`
