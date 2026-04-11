# Profitability Report: unified_opt_best_t67_fsd21_p44_stage2_c03_equipment_rest_gate_sel_bets020

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `128478`
- best_threshold: `0.40`
- best_slippage: `5.00%`
- best_roi: `1.509`
- best_n_bets: `101`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `4.451`
- best_selection_score: `0.6393`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `1.407`
- estimated_live_alpha: `0.900`
- break_even_alpha: `0.996`
- safety_margin_alpha: `+0.096`
- decision: `FAIL`

## Decision Reasons

- 件数不足: 101 < 150

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 522.27 |
| 2 | `implied_prob` | 432.00 |
| 3 | `te_trainer_cd` | 232.33 |
| 4 | `te_jockey_cd` | 136.00 |
| 5 | `extra_eval_vs_market` | 124.80 |
| 6 | `extra_eval_x_odds_rank` | 97.80 |
| 7 | `ability_vs_market` | 92.87 |
| 8 | `popularity` | 82.67 |
| 9 | `bracket_position_ratio` | 77.60 |
| 10 | `trainer_career_starts` | 75.20 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.6393, bet_type=win, ev=0.40, slip=5.00%, roi=1.509, n_bets=101
- roi_focus: score=0.5415, bet_type=win, ev=0.40, slip=5.00%, roi=1.509, n_bets=101
- balanced: score=0.6555, bet_type=win, ev=0.40, slip=5.00%, roi=1.509, n_bets=101
- stability_focus: score=0.7935, bet_type=win, ev=0.40, slip=5.00%, roi=1.509, n_bets=101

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
