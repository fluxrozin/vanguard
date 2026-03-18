# Meta Model Report: meta_model_t503_2024_2025_t5_v3_absolute

## Summary

- input_path: `artifacts/meta_dataset/t503_2024_2025_t5_minimal.csv`
- rows(scoped): `7609`
- n_features: `16`
- objective: `huber`
- metric: `l1`
- mean_mae: `0.514060`
- mean_pr_auc: `0.326395`
- best_threshold: `-1.200`
- best_slippage: `3.00%`
- best_roi: `0.873`
- best_roi_proxy_corrected: `0.873`
- best_n_bets: `10`
- best_max_drawdown: `0.0%`
- best_sharpe_ratio: `0.000`
- min_daily_loss_rate: `-12.70%`
- max_consecutive_losses: `5`
- daily_stop_triggered: `True`
- losing_streak_triggered: `False`
- guardrail_blocked_races: `34`
- guardrail_triggered: `True`
- guardrail_reasons: `daily_stop_loss_rate`
- phase2_unlock_ready: `False`

## Notes

- 学習は `target_return` 回帰、監査は `is_profitable_bet` への PR-AUC で実施した。
- 執行判定は `pred_return > θ` を基本とし、日次停止条件(損失率/連敗)を適用した。
