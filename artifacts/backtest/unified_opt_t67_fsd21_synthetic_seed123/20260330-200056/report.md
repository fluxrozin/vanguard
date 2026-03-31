# Profitability Report: unified_opt_t67_fsd21_synthetic_seed123

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `125797`
- best_threshold: `0.38`
- best_slippage: `3.00%`
- best_roi: `1.797`
- best_n_bets: `2764`
- best_max_drawdown: `-0.2%`
- best_sharpe_ratio: `11.282`
- best_selection_score: `0.8367`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `1.797`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `PASS`

## Decision Reasons

- 採用基準を満たす

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 400.86 |
| 2 | `running_style_ord` | 398.79 |
| 3 | `implied_prob` | 381.79 |
| 4 | `te_trainer_cd` | 182.36 |
| 5 | `odds_deviation` | 153.14 |
| 6 | `front_inner_advantage` | 116.00 |
| 7 | `prev_speed_nishida` | 103.57 |
| 8 | `te_jockey_cd` | 101.71 |
| 9 | `market_consensus` | 100.00 |
| 10 | `extra_eval_vs_market` | 85.00 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.8367, bet_type=win, ev=0.38, slip=3.00%, roi=1.797, n_bets=2764
- roi_focus: score=0.8169, bet_type=win, ev=0.38, slip=3.00%, roi=1.797, n_bets=2764
- balanced: score=0.8767, bet_type=win, ev=0.38, slip=3.00%, roi=1.797, n_bets=2764
- stability_focus: score=0.9258, bet_type=win, ev=0.38, slip=3.00%, roi=1.797, n_bets=2764

## Regime Decision

- lookback_months: `3`
- regime_score: `93.2`
- suggested_mode: `winter_highev`
- window: `2025-12-16 ~ 2026-03-15`
- roi: `2.287`
- max_drawdown: `-0.1%`
- hit_rate: `25.4%`
- avg_odds: `9.24`
- bet_density(件/日): `7.61`
- thresholds: `winter=70.0, neutral=45.0`
