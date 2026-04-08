# Profitability Report: unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `128478`
- best_threshold: `0.36`
- best_slippage: `5.00%`
- best_roi: `0.735`
- best_n_bets: `592`
- best_max_drawdown: `-0.7%`
- best_sharpe_ratio: `-3.044`
- best_selection_score: `0.1963`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `0.801`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.735 < 1.030
- 3%劣化時ROI不足: 0.801 < 1.000

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `extra_eval_x_odds_rank` | 557.00 |
| 2 | `extra_eval_vs_market` | 518.20 |
| 3 | `horse_show_rate` | 300.27 |
| 4 | `ability_vs_market` | 294.27 |
| 5 | `starter_count` | 245.87 |
| 6 | `te_trainer_cd` | 224.73 |
| 7 | `te_jockey_cd` | 153.33 |
| 8 | `prev_position` | 144.53 |
| 9 | `bracket_position_ratio` | 119.67 |
| 10 | `avg_speed_3r` | 90.67 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1963, bet_type=win, ev=0.36, slip=5.00%, roi=0.735, n_bets=592
- roi_focus: score=0.0988, bet_type=win, ev=0.36, slip=5.00%, roi=0.735, n_bets=592
- balanced: score=0.3938, bet_type=win, ev=0.36, slip=5.00%, roi=0.735, n_bets=592
- stability_focus: score=0.6363, bet_type=win, ev=0.36, slip=5.00%, roi=0.735, n_bets=592

## Regime Decision

- lookback_months: `3`
- regime_score: `28.9`
- suggested_mode: `offseason_lowrisk`
- window: `2026-01-06 ~ 2026-04-05`
- roi: `0.396`
- max_drawdown: `-0.1%`
- hit_rate: `4.2%`
- avg_odds: `11.20`
- bet_density(件/日): `0.86`
- thresholds: `winter=70.0, neutral=45.0`
