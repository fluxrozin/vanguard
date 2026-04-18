# Profitability Report: feature_c02_drop_equipment

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `129523`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `1.034`
- best_n_bets: `232`
- best_max_drawdown: `-0.2%`
- best_sharpe_ratio: `0.418`
- best_selection_score: `0.2267`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `1.034`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `PASS`

## Decision Reasons

- 採用基準を満たす

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 524.40 |
| 2 | `implied_prob` | 431.53 |
| 3 | `te_trainer_cd` | 231.93 |
| 4 | `te_jockey_cd` | 136.47 |
| 5 | `extra_eval_vs_market` | 125.27 |
| 6 | `extra_eval_x_odds_rank` | 98.67 |
| 7 | `ability_vs_market` | 93.40 |
| 8 | `popularity` | 82.33 |
| 9 | `bracket_position_ratio` | 77.40 |
| 10 | `odds_rank_ratio` | 74.80 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.2267, bet_type=win, ev=0.30, slip=3.00%, roi=1.034, n_bets=232
- roi_focus: score=0.1307, bet_type=win, ev=0.30, slip=3.00%, roi=1.034, n_bets=232
- balanced: score=0.4193, bet_type=win, ev=0.30, slip=3.00%, roi=1.034, n_bets=232
- stability_focus: score=0.6589, bet_type=win, ev=0.30, slip=3.00%, roi=1.034, n_bets=232

## Regime Decision

- lookback_months: `3`
- regime_score: `25.0`
- suggested_mode: `offseason_lowrisk`
- window: `2026-01-13 ~ 2026-04-12`
- roi: `0.000`
- max_drawdown: `0.0%`
- hit_rate: `0.0%`
- avg_odds: `0.00`
- bet_density(件/日): `0.00`
- thresholds: `winter=70.0, neutral=45.0`
