# Meta Model Report: meta_model_t503_proxy_long_2023_2025_t5_v1

## Summary

- input_path: `artifacts/meta_dataset/t503_proxy_long_oof_2023_2025_t5.csv`
- rows(scoped): `7609`
- n_features: `16`
- objective: `huber`
- metric: `l1`
- mean_mae: `0.512011`
- mean_pr_auc: `0.354815`
- best_threshold: `-0.768`
- best_slippage: `3.00%`
- best_roi: `1.413`
- best_roi_proxy_corrected: `1.594`
- best_n_bets: `21`
- best_max_drawdown: `0.0%`
- best_sharpe_ratio: `0.000`
- min_daily_loss_rate: `41.34%`
- max_consecutive_losses: `6`
- daily_stop_triggered: `False`
- losing_streak_triggered: `True`
- guardrail_blocked_races: `11`
- guardrail_triggered: `True`
- guardrail_reasons: `daily_stop_consecutive_losses`
- phase2_unlock_ready: `False`

## Notes

- 学習は `target_return` 回帰、監査は `is_profitable_bet` への PR-AUC で実施した。
- 執行判定は `pred_return > θ` を基本とし、日次停止条件(損失率/連敗)を適用した。
