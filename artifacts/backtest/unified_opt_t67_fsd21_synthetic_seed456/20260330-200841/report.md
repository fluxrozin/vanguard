# Profitability Report: unified_opt_t67_fsd21_synthetic_seed456

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `125797`
- best_threshold: `0.40`
- best_slippage: `3.00%`
- best_roi: `1.798`
- best_n_bets: `2570`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `10.547`
- best_selection_score: `0.8378`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `1.798`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `PASS`

## Decision Reasons

- 採用基準を満たす

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 395.79 |
| 2 | `running_style_ord` | 384.21 |
| 3 | `implied_prob` | 365.86 |
| 4 | `te_trainer_cd` | 185.86 |
| 5 | `odds_deviation` | 156.50 |
| 6 | `front_inner_advantage` | 118.36 |
| 7 | `te_jockey_cd` | 110.50 |
| 8 | `market_consensus` | 108.64 |
| 9 | `prev_speed_nishida` | 101.29 |
| 10 | `extra_eval_vs_market` | 96.00 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.8378, bet_type=win, ev=0.40, slip=3.00%, roi=1.798, n_bets=2570
- roi_focus: score=0.8181, bet_type=win, ev=0.40, slip=3.00%, roi=1.798, n_bets=2570
- balanced: score=0.8777, bet_type=win, ev=0.40, slip=3.00%, roi=1.798, n_bets=2570
- stability_focus: score=0.9268, bet_type=win, ev=0.40, slip=3.00%, roi=1.798, n_bets=2570

## Regime Decision

- lookback_months: `3`
- regime_score: `92.8`
- suggested_mode: `winter_highev`
- window: `2025-12-16 ~ 2026-03-15`
- roi: `2.314`
- max_drawdown: `-0.1%`
- hit_rate: `25.6%`
- avg_odds: `9.25`
- bet_density(件/日): `7.25`
- thresholds: `winter=70.0, neutral=45.0`
