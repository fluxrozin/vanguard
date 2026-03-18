# Meta Model Report: meta_model_t503_weekly_operation_emb_training_dm_tm_burden_v1_group_20260318-200039_001_odds_and_value

## Summary

- input_path: `artifacts/meta_dataset/t503_proxy_long_oof_2023_2026w11_dm_tm_burden_split_odds.csv`
- rows(scoped): `116162`
- n_features: `38`
- objective: `huber`
- metric: `l1`
- mean_mae: `0.558766`
- mean_pr_auc: `0.289601`
- best_threshold: `-0.754`
- best_slippage: `3.00%`
- bet_size_scale(base): `1.000`
- bet_size_scale(weekly_recommendation): `1.000`
- bet_size_scale(applied): `1.000`
- fixed_bet_amount(base): `100`
- fixed_bet_amount(applied): `100`
- weekly_recommendation_week: `2026w11`
- weekly_recommendation_action: `continue`
- weekly_recommendation_reason: `cf_drift_status_ok`
- best_roi: `0.980`
- best_roi_proxy_corrected: `0.980`
- best_n_bets: `315`
- best_max_drawdown: `-4.1%`
- best_sharpe_ratio: `-0.336`
- min_daily_loss_rate: `-100.00%`
- max_consecutive_losses: `17`
- daily_stop_triggered: `False`
- losing_streak_triggered: `True`
- guardrail_blocked_races: `91`
- guardrail_triggered: `True`
- guardrail_reasons: `daily_stop_consecutive_losses`
- phase2_unlock_ready: `False`

## Notes

- 学習は `target_return` 回帰、監査は `is_profitable_bet` への PR-AUC で実施した。
- 執行判定は `pred_return > θ` を基本とし、日次停止条件(損失率/連敗)を適用した。
