# Meta Model Report: meta_model_t503_proxy_long_best63_seed84_v1

## Summary

- input_path: `artifacts/meta_dataset/t503_proxy_long_oof_2023_2025.csv`
- rows(scoped): `66110`
- n_features: `23`
- objective: `huber`
- metric: `l1`
- mean_mae: `0.499043`
- mean_pr_auc: `0.326440`
- best_threshold: `-0.789`
- best_slippage: `3.00%`
- best_roi: `1.014`
- best_n_bets: `334`
- best_max_drawdown: `-2.0%`
- best_sharpe_ratio: `0.507`

## Notes

- 学習は `target_return` 回帰、監査は `is_profitable_bet` への PR-AUC で実施した。
- 執行判定は `pred_return > θ` の単純閾値で評価した。
