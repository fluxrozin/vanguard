# Profitability Report: diverse_b1_ridge_et_mlp_ft

## Summary

- mode: `odds_time_series_dependent`
- staking_mode: `fixed`
- best_bet_type: `win`
- rows(predictions): `129523`
- best_threshold: `0.30`
- best_slippage: `3.00%`
- best_roi: `0.637`
- best_n_bets: `71`
- best_max_drawdown: `-0.2%`
- best_sharpe_ratio: `-5.311`
- best_selection_score: `0.1729`
- roi_proxy_weight_mode: `none`
- roi_proxy_max_odds_clip: `30.00`
- roi_proxy_normalize_weights: `True`
- ranking_aux_mode: `blend`
- ranking_aux_weight: `0.065`
- roi_slippage_3pct: `0.637`
- estimated_live_alpha: `0.900`
- break_even_alpha: `N/A`
- safety_margin_alpha: `N/A`
- decision: `FAIL`

## Decision Reasons

- ROI不足: 0.637 < 1.030
- 3%劣化時ROI不足: 0.637 < 1.000
- 件数不足: 71 < 150

## Diverse stack: per-leg logloss (test fold)

各脚の周辺勝率に対する当該テスト折の logloss (メタ合成・校正前)。`predictions.csv` の `pred_leg_*` と対応。

| leg | mean logloss_raw |
| ---: | ---: |
| `extra_trees` | 0.2145 |
| `ft_transformer` | 0.2073 |
| `lgbm` | 0.2056 |
| `mlp` | 0.2194 |
| `ridge` | 0.2061 |

- 詳細: `diverse_leg_logloss_by_fold.csv` / `diverse_leg_logloss_mean.json`

## Diverse stack: leg ROI (best scenario fixed)

シナリオ格子で選ばれた **最良の** `bet_type` / `ev_threshold` / `slippage_rate` を固定し、各脚の周辺確率 (`pred_leg_*`) を `pred_proba` に差し替えて再評価した ROI。`__stacked_final__` は差し替えなしの最終予測列 (整合確認用)。脚はメタ前の周辺確率・最終列は校正後などでスケールが異なる場合がある。

| leg | roi | n_bets | hit_rate | max_dd | sharpe | sel_score |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `__stacked_final__` | 0.637 | 71 | 14.1% | -0.2% | -5.311 | 0.1729 |
| `extra_trees` | 0.731 | 3243 | 7.7% | -4.5% | -6.523 | 0.1775 |
| `ft_transformer` | 0.693 | 486 | 10.1% | -0.8% | -4.829 | 0.1961 |
| `lgbm` | 1.049 | 197 | 9.6% | -0.2% | 0.617 | 0.2382 |
| `mlp` | 0.793 | 5610 | 9.7% | -5.8% | -6.216 | 0.1710 |
| `ridge` | 0.744 | 574 | 11.3% | -0.7% | -4.554 | 0.1965 |

- 詳細: `diverse_leg_roi_at_best_scenario.csv`

## Diverse meta (LogisticRegression)

- mean `meta_intercept`: `-3.635894`

| layer | mean coef |
| ---: | ---: |
| `extra_trees` | 2.380629 |
| `ft_transformer` | 1.764999 |
| `lgbm` | 2.208561 |
| `mlp` | 1.694138 |
| `ridge` | 0.823040 |

- 詳細: `diverse_meta_by_fold.csv` / `diverse_meta_coef_mean.json`

## Diverse inner OOF (stack features for meta)

学習窓 `fit_df` 各行の、inner CV による OOF 周辺確率。`wf_fold_id` は Walk-Forward の外側折。

- `diverse_inner_oof_predictions.csv`
- `diverse_inner_oof_leg_correlation_pearson.csv` / `diverse_inner_oof_leg_correlation_spearman.csv`

## Feature Importance (Top 10)

| rank | feature | importance |
| ---: | ------- | ---------: |
| 1 | `log_odds` | 545.00 |
| 2 | `implied_prob` | 429.67 |
| 3 | `te_trainer_cd` | 234.20 |
| 4 | `te_jockey_cd` | 131.87 |
| 5 | `extra_eval_vs_market` | 120.47 |
| 6 | `extra_eval_x_odds_rank` | 111.27 |
| 7 | `popularity` | 99.40 |
| 8 | `bracket_position_ratio` | 76.80 |
| 9 | `odds_rank_ratio` | 76.60 |
| 10 | `avg_speed_3r` | 76.40 |

- 詳細CSV: `feature_importance.csv` / `feature_importance_by_fold.csv`

## Weight Sensitivity (Top by Profile)

- configured: score=0.1729, bet_type=win, ev=0.30, slip=3.00%, roi=0.637, n_bets=71
- roi_focus: score=0.0734, bet_type=win, ev=0.30, slip=3.00%, roi=0.637, n_bets=71
- balanced: score=0.3197, bet_type=win, ev=0.30, slip=3.00%, roi=0.637, n_bets=71
- stability_focus: score=0.5945, bet_type=win, ev=0.30, slip=3.00%, roi=0.637, n_bets=71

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
