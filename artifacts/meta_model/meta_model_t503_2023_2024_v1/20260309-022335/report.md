# Meta Model Report: meta_model_t503_2023_2024_v1

## Summary

- input_path: `artifacts/meta_dataset/t503_enriched_2023_2024.csv`
- rows(scoped): `29340`
- n_features: `19`
- objective: `huber`
- metric: `l1`
- mean_mae: `0.569726`
- mean_pr_auc: `0.411278`
- best_threshold: `-0.050`
- best_slippage: `0.00%`
- best_roi: `1.600`
- best_n_bets: `1`
- best_max_drawdown: `0.0%`
- best_sharpe_ratio: `0.000`

## Notes

- 学習は `target_return` 回帰、監査は `is_profitable_bet` への PR-AUC で実施した。
- 執行判定は `pred_return > θ` の単純閾値で評価した。
