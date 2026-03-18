# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_only_reopt_roi_proxy_sqrt_clip40_2024_2025_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `27846`
- best_threshold: `0.38`
- best_slippage: `3.00%`
- best_roi: `0.649`
- best_n_bets: `1260`
- best_max_drawdown: `-2.1%`
- best_sharpe_ratio: `-12.081`
- best_selection_score: `0.1840`
- roi_proxy_weight_mode: `sqrt`
- roi_proxy_max_odds_clip: `40.00`
- roi_proxy_normalize_weights: `True`
- roi_slippage_3pct: `0.649`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.649 < 1.030
- 3%劣化時ROI不足: 0.649 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 635.00 |
| 2 | `implied_prob` | 562.67 |
| 3 | `te_trainer_cd` | 537.33 |
| 4 | `te_jockey_cd` | 418.33 |
| 5 | `trainer_career_win_rate` | 357.33 |
| 6 | `trainer_career_starts` | 304.00 |
| 7 | `extra_eval_x_odds_rank` | 300.00 |
| 8 | `consistency_3r` | 274.00 |
| 9 | `relative_ability` | 268.67 |
| 10 | `jockey_year_starts` | 249.00 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1840, bet_type=win, ev=0.38, slip=3.00%, roi=0.649, n_bets=1260
- roi_focus: score=0.0947, bet_type=win, ev=0.38, slip=3.00%, roi=0.649, n_bets=1260
- balanced: score=0.3734, bet_type=win, ev=0.38, slip=3.00%, roi=0.649, n_bets=1260
- stability_focus: score=0.5915, bet_type=win, ev=0.38, slip=3.00%, roi=0.649, n_bets=1260

## Regime Decision

- lookback_months: `3`
- regime_score: `42.5`
- suggested_mode: `offseason_lowrisk`
- window: `2024-11-24 ~ 2025-02-23`
- roi: `0.495`
- max_drawdown: `-1.3%`
- hit_rate: `6.2%`
- avg_odds: `9.94`
- bet_density(件/日): `18.50`
- thresholds: `winter=70.0, neutral=45.0`
