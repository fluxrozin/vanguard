# Meta Model Report: meta_model_t503_2023_2024_v1

## Summary

- input_path: `artifacts/meta_dataset/recheck_t6_with_fallback.csv`
- rows(scoped): `29340`
- n_features: `10`
- objective: `huber`
- metric: `l1`
- mean_mae: `0.569589`
- mean_pr_auc: `0.386987`
- best_threshold: `-0.200`
- best_slippage: `0.00%`
- best_roi: `0.900`
- best_n_bets: `5`
- best_max_drawdown: `0.0%`
- best_sharpe_ratio: `0.000`

## Notes

- 学習は `target_return` 回帰、監査は `is_profitable_bet` への PR-AUC で実施した。
- 執行判定は `pred_return > θ` の単純閾値で評価した。
