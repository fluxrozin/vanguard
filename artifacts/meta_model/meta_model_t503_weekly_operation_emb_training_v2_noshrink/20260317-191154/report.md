# Meta Model Report: meta_model_t503_weekly_operation_emb_training_v2_noshrink

## Summary

- input_path: `artifacts/meta_dataset/t503_proxy_long_oof_2023_2026w11.csv`
- rows(scoped): `116162`
- n_features: `49`
- objective: `huber`
- metric: `l1`
- mean_mae: `0.559166`
- mean_pr_auc: `0.299393`
- best_threshold: `-0.856`
- best_slippage: `3.00%`
- bet_size_scale(base): `1.000`
- bet_size_scale(weekly_recommendation): `1.000`
- bet_size_scale(applied): `1.000`
- fixed_bet_amount(base): `100`
- fixed_bet_amount(applied): `100`
- weekly_recommendation_week: `None`
- weekly_recommendation_action: `continue`
- weekly_recommendation_reason: `auto_apply_disabled`
- best_roi: `0.945`
- best_roi_proxy_corrected: `1.066`
- best_n_bets: `306`
- best_max_drawdown: `-4.4%`
- best_sharpe_ratio: `-0.746`
- min_daily_loss_rate: `-100.00%`
- max_consecutive_losses: `23`
- daily_stop_triggered: `False`
- losing_streak_triggered: `True`
- guardrail_blocked_races: `296`
- guardrail_triggered: `True`
- guardrail_reasons: `daily_stop_consecutive_losses`
- phase2_unlock_ready: `True`

## Notes

- 学習は `target_return` 回帰、監査は `is_profitable_bet` への PR-AUC で実施した。
- 執行判定は `pred_return > θ` を基本とし、日次停止条件(損失率/連敗)を適用した。
