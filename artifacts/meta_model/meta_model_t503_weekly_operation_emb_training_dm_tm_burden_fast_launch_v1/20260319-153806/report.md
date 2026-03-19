# Meta Model Report: meta_model_t503_weekly_operation_emb_training_dm_tm_burden_fast_launch_v1

## Summary

- input_path: `artifacts/meta_dataset/t503_proxy_long_oof_2023_2026w11_dm_tm_burden_split_odds.csv`
- rows(scoped): `116162`
- n_features: `57`
- objective: `huber`
- metric: `l1`
- mean_mae: `0.560140`
- mean_pr_auc: `0.298901`
- best_threshold: `-0.780`
- best_slippage: `3.00%`
- bet_size_scale(base): `0.500`
- bet_size_scale(weekly_recommendation): `1.000`
- bet_size_scale(applied): `0.500`
- fixed_bet_amount(base): `100`
- fixed_bet_amount(applied): `50`
- weekly_recommendation_week: `None`
- weekly_recommendation_action: `continue`
- weekly_recommendation_reason: `auto_apply_disabled`
- best_roi: `1.114`
- best_roi_proxy_corrected: `1.114`
- best_n_bets: `183`
- best_max_drawdown: `-0.5%`
- best_sharpe_ratio: `1.988`
- min_daily_loss_rate: `-100.00%`
- max_consecutive_losses: `8`
- daily_stop_triggered: `True`
- losing_streak_triggered: `True`
- guardrail_blocked_races: `224`
- guardrail_triggered: `True`
- guardrail_reasons: `daily_stop_consecutive_losses|daily_stop_loss_rate`
- phase2_unlock_ready: `True`

## Notes

- 学習は `target_return` 回帰、監査は `is_profitable_bet` への PR-AUC で実施した。
- 執行判定は `pred_return > θ` を基本とし、日次停止条件(損失率/連敗)を適用した。
