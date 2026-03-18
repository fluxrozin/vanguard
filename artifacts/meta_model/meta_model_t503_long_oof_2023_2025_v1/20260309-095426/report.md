# Meta Model Report: meta_model_t503_long_oof_2023_2025_v1

## Summary

- input_path: `artifacts/meta_dataset/t503_enriched_long_oof_2023_2025.csv`
- rows(scoped): `7609`
- n_features: `23`
- objective: `huber`
- metric: `l1`
- mean_mae: `0.509206`
- mean_pr_auc: `0.331195`
- best_threshold: `-0.800`
- best_slippage: `0.00%`
- best_roi: `1.172`
- best_n_bets: `72`
- best_max_drawdown: `0.0%`
- best_sharpe_ratio: `0.000`

## Notes

- 学習は `target_return` 回帰、監査は `is_profitable_bet` への PR-AUC で実施した。
- 執行判定は `pred_return > θ` の単純閾値で評価した。
