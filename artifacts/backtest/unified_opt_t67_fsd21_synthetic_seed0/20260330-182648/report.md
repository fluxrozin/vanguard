# Profitability Report: unified_opt_t67_fsd21_synthetic_seed0

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `125797`
- best_threshold: `0.40`
- best_slippage: `5.00%`
- best_roi: `1.768`
- best_n_bets: `2355`
- best_max_drawdown: `-0.2%`
- best_sharpe_ratio: `10.053`
- best_selection_score: `0.8132`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `1.755`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `PASS`

## Decision Reasons

- 採用基準を満たす

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `implied_prob` | 407.07 |
| 2 | `running_style_ord` | 389.50 |
| 3 | `log_odds` | 350.14 |
| 4 | `te_trainer_cd` | 196.43 |
| 5 | `odds_deviation` | 172.57 |
| 6 | `market_consensus` | 115.36 |
| 7 | `front_inner_advantage` | 107.57 |
| 8 | `te_jockey_cd` | 106.14 |
| 9 | `prev_speed_nishida` | 99.00 |
| 10 | `extra_eval_vs_market` | 87.29 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.8132, bet_type=win, ev=0.40, slip=5.00%, roi=1.768, n_bets=2355
- roi_focus: score=0.7906, bet_type=win, ev=0.40, slip=5.00%, roi=1.768, n_bets=2355
- balanced: score=0.8591, bet_type=win, ev=0.40, slip=5.00%, roi=1.768, n_bets=2355
- stability_focus: score=0.9155, bet_type=win, ev=0.40, slip=5.00%, roi=1.768, n_bets=2355

## Regime Decision

- lookback_months: `3`
- regime_score: `91.3`
- suggested_mode: `winter_highev`
- window: `2025-12-16 ~ 2026-03-15`
- roi: `2.202`
- max_drawdown: `-0.1%`
- hit_rate: `25.4%`
- avg_odds: `9.08`
- bet_density(件/日): `6.32`
- thresholds: `winter=70.0, neutral=45.0`
