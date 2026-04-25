# Profitability Report: unified_opt_best_t67_fsd21_p44_stage2_c03_roi_proxy_linear_gate_a_lane4_20260425_run_20260425

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `128478`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.740`
- best_n_bets: `9399`
- best_max_drawdown: `-12.3%`
- best_sharpe_ratio: `-7.643`
- best_selection_score: `0.1387`
- roi_proxy_weight_mode: `linear`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `0.740`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.740 < 1.030
- 3%劣化時ROI不足: 0.740 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 310.07 |
| 2 | `implied_prob` | 248.67 |
| 3 | `te_trainer_cd` | 235.27 |
| 4 | `te_jockey_cd` | 161.33 |
| 5 | `extra_eval_x_odds_rank` | 135.33 |
| 6 | `trainer_career_win_rate` | 117.00 |
| 7 | `prev_position` | 107.07 |
| 8 | `bracket_position_ratio` | 104.47 |
| 9 | `jockey_year_win_rate` | 100.13 |
| 10 | `trainer_career_starts` | 94.80 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1387, bet_type=win, ev=0.30, slip=3.00%, roi=0.740, n_bets=9399
- roi_focus: score=0.0796, bet_type=win, ev=0.30, slip=3.00%, roi=0.740, n_bets=9399
- balanced: score=0.2978, bet_type=win, ev=0.30, slip=3.00%, roi=0.740, n_bets=9399
- stability_focus: score=0.4251, bet_type=win, ev=0.30, slip=3.00%, roi=0.740, n_bets=9399

## Regime Decision

- lookback_months: `3`
- regime_score: `41.9`
- suggested_mode: `offseason_lowrisk`
- window: `2026-01-06 ~ 2026-04-05`
- roi: `0.861`
- max_drawdown: `-0.9%`
- hit_rate: `4.5%`
- avg_odds: `12.90`
- bet_density(件/日): `30.64`
- thresholds: `winter=70.0, neutral=45.0`
