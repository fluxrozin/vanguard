# Meta Model Report: meta_model_t67_layer1_pure_prev_off_partial_t6_v1w13_clone_20260423

## Summary

- input_path: `artifacts/meta_dataset/layer1_pure_prev_on/meta_dataset_layer1_pure_prev_off_r1_partial_t6_fb.csv`
- rows(scoped): `12381`
- n_features: `53`
- objective: `huber`
- metric: `l1`
- mean_mae: `0.621234`
- mean_pr_auc: `0.319090`
- best_threshold: `-0.691`
- best_slippage: `3.00%`
- bet_size_scale(base): `1.000`
- bet_size_scale(weekly_recommendation): `1.000`
- bet_size_scale(applied): `1.000`
- fixed_bet_amount(base): `100`
- fixed_bet_amount(applied): `100`
- weekly_recommendation_week: `None`
- weekly_recommendation_action: `continue`
- weekly_recommendation_reason: `auto_apply_disabled`
- best_roi: `0.000`
- best_roi_proxy_corrected: `0.000`
- best_n_bets: `1`
- best_max_drawdown: `0.0%`
- best_sharpe_ratio: `0.000`
- min_daily_loss_rate: `-100.00%`
- max_consecutive_losses: `1`
- daily_stop_triggered: `False`
- losing_streak_triggered: `False`
- guardrail_blocked_races: `0`
- guardrail_triggered: `False`
- guardrail_reasons: `none`
- phase2_unlock_ready: `False`

## Notes

- 学習は `target_return` 回帰、監査は `is_profitable_bet` への PR-AUC で実施した。
- 執行判定は `pred_return > θ` を基本とし、日次停止条件(損失率/連敗)を適用した。
