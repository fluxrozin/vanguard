# Profitability Report: unified_opt_t67_fsd21_synthetic_seed7

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `125797`
- best_threshold: `0.38`
- best_slippage: `5.00%`
- best_roi: `1.779`
- best_n_bets: `2508`
- best_max_drawdown: `-0.1%`
- best_sharpe_ratio: `10.477`
- best_selection_score: `0.8228`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `1.765`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `PASS`

## Decision Reasons

- 採用基準を満たす

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `running_style_ord` | 368.71 |
| 2 | `implied_prob` | 362.29 |
| 3 | `log_odds` | 358.50 |
| 4 | `odds_deviation` | 187.79 |
| 5 | `te_trainer_cd` | 177.71 |
| 6 | `front_inner_advantage` | 121.14 |
| 7 | `market_consensus` | 115.57 |
| 8 | `extra_eval_vs_market` | 99.07 |
| 9 | `te_jockey_cd` | 98.07 |
| 10 | `prev_speed_nishida` | 94.57 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.8228, bet_type=win, ev=0.38, slip=5.00%, roi=1.779, n_bets=2508
- roi_focus: score=0.8012, bet_type=win, ev=0.38, slip=5.00%, roi=1.779, n_bets=2508
- balanced: score=0.8664, bet_type=win, ev=0.38, slip=5.00%, roi=1.779, n_bets=2508
- stability_focus: score=0.9201, bet_type=win, ev=0.38, slip=5.00%, roi=1.779, n_bets=2508

## Regime Decision

- lookback_months: `3`
- regime_score: `91.4`
- suggested_mode: `winter_highev`
- window: `2025-12-16 ~ 2026-03-15`
- roi: `2.272`
- max_drawdown: `-0.1%`
- hit_rate: `24.4%`
- avg_odds: `9.11`
- bet_density(件/日): `6.89`
- thresholds: `winter=70.0, neutral=45.0`
