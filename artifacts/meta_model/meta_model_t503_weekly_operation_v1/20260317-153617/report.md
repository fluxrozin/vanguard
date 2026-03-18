# Meta Model Report: meta_model_t503_weekly_operation_v1

## Summary

- input_path: `artifacts/meta_dataset/t503_proxy_long_oof_2023_2026w10.csv`
- rows(scoped): `115124`
- n_features: `33`
- objective: `huber`
- metric: `l1`
- mean_mae: `0.556662`
- mean_pr_auc: `0.309358`
- best_threshold: `-0.789`
- best_slippage: `3.00%`
- bet_size_scale: `0.500`
- fixed_bet_amount(base): `100`
- fixed_bet_amount(applied): `50`
- best_roi: `0.779`
- best_roi_proxy_corrected: `0.879`
- best_n_bets: `428`
- best_max_drawdown: `-5.1%`
- best_sharpe_ratio: `-5.020`
- min_daily_loss_rate: `-100.00%`
- max_consecutive_losses: `21`
- daily_stop_triggered: `False`
- losing_streak_triggered: `True`
- guardrail_blocked_races: `940`
- guardrail_triggered: `True`
- guardrail_reasons: `daily_stop_consecutive_losses`
- phase2_unlock_ready: `False`

## Notes

- 学習は `target_return` 回帰、監査は `is_profitable_bet` への PR-AUC で実施した。
- 執行判定は `pred_return > θ` を基本とし、日次停止条件(損失率/連敗)を適用した。
