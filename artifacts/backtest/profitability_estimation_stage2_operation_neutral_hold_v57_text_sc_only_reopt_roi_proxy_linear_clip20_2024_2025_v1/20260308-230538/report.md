# Profitability Report: profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_only_reopt_roi_proxy_linear_clip20_2024_2025_v1

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `27846`
- best_threshold: `0.36`
- best_slippage: `3.00%`
- best_roi: `0.583`
- best_n_bets: `1554`
- best_max_drawdown: `-3.2%`
- best_sharpe_ratio: `-12.689`
- best_selection_score: `0.1757`
- roi_proxy_weight_mode: `linear`
- roi_proxy_max_odds_clip: `20.00`
- roi_proxy_normalize_weights: `True`
- roi_slippage_3pct: `0.583`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.583 < 1.030
- 3%劣化時ROI不足: 0.583 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 647.67 |
| 2 | `implied_prob` | 559.33 |
| 3 | `te_trainer_cd` | 510.33 |
| 4 | `te_jockey_cd` | 415.33 |
| 5 | `trainer_career_win_rate` | 349.00 |
| 6 | `trainer_career_starts` | 332.67 |
| 7 | `extra_eval_x_odds_rank` | 283.00 |
| 8 | `jockey_year_starts` | 261.00 |
| 9 | `body_weight` | 249.33 |
| 10 | `consistency_3r` | 249.33 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1757, bet_type=win, ev=0.36, slip=3.00%, roi=0.583, n_bets=1554
- roi_focus: score=0.0919, bet_type=win, ev=0.36, slip=3.00%, roi=0.583, n_bets=1554
- balanced: score=0.3594, bet_type=win, ev=0.36, slip=3.00%, roi=0.583, n_bets=1554
- stability_focus: score=0.5608, bet_type=win, ev=0.36, slip=3.00%, roi=0.583, n_bets=1554

## Regime Decision

- lookback_months: `3`
- regime_score: `39.8`
- suggested_mode: `offseason_lowrisk`
- window: `2024-11-24 ~ 2025-02-23`
- roi: `0.423`
- max_drawdown: `-1.8%`
- hit_rate: `3.1%`
- avg_odds: `11.80`
- bet_density(件/日): `23.25`
- thresholds: `winter=70.0, neutral=45.0`
