# Profitability Report: unified_opt_t67_fsd21_synthetic_seed42

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `125797`
- best_threshold: `0.40`
- best_slippage: `3.00%`
- best_roi: `1.815`
- best_n_bets: `2573`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `10.950`
- best_selection_score: `0.8516`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `1.815`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `PASS`

## Decision Reasons

- 採用基準を満たす

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 396.00 |
| 2 | `running_style_ord` | 379.07 |
| 3 | `implied_prob` | 316.50 |
| 4 | `te_trainer_cd` | 206.14 |
| 5 | `odds_deviation` | 154.64 |
| 6 | `market_consensus` | 125.21 |
| 7 | `front_inner_advantage` | 111.07 |
| 8 | `prev_speed_nishida` | 107.79 |
| 9 | `te_jockey_cd` | 101.64 |
| 10 | `extra_eval_vs_market` | 98.86 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.8516, bet_type=win, ev=0.40, slip=3.00%, roi=1.815, n_bets=2573
- roi_focus: score=0.8336, bet_type=win, ev=0.40, slip=3.00%, roi=1.815, n_bets=2573
- balanced: score=0.8881, bet_type=win, ev=0.40, slip=3.00%, roi=1.815, n_bets=2573
- stability_focus: score=0.9329, bet_type=win, ev=0.40, slip=3.00%, roi=1.815, n_bets=2573

## Regime Decision

- lookback_months: `3`
- regime_score: `91.9`
- suggested_mode: `winter_highev`
- window: `2025-12-16 ~ 2026-03-15`
- roi: `2.165`
- max_drawdown: `-0.1%`
- hit_rate: `24.6%`
- avg_odds: `9.26`
- bet_density(件/日): `7.11`
- thresholds: `winter=70.0, neutral=45.0`
