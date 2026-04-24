# Meta Model Report: meta_model_layer1_pure_prev_off_longwf_partial_t6_20260423

## Summary

- input_path: `artifacts/meta_dataset/layer1_pure_prev_on/meta_dataset_layer1_pure_prev_off_r1_partial_t6_fb.csv`
- rows(scoped): `80517`
- n_features: `37`
- objective: `huber`
- metric: `l1`
- mean_mae: `0.549050`
- mean_pr_auc: `0.306144`
- best_threshold: `-0.500`
- best_slippage: `3.00%`
- bet_size_scale(base): `1.000`
- bet_size_scale(weekly_recommendation): `1.000`
- bet_size_scale(applied): `1.000`
- fixed_bet_amount(base): `100`
- fixed_bet_amount(applied): `100`
- weekly_recommendation_week: `None`
- weekly_recommendation_action: `continue`
- weekly_recommendation_reason: `auto_apply_disabled`
- best_roi: `0.683`
- best_roi_proxy_corrected: `0.683`
- best_n_bets: `193`
- best_max_drawdown: `-6.3%`
- best_sharpe_ratio: `-9.661`
- min_daily_loss_rate: `-100.00%`
- max_consecutive_losses: `11`
- daily_stop_triggered: `False`
- losing_streak_triggered: `True`
- guardrail_blocked_races: `57`
- guardrail_triggered: `True`
- guardrail_reasons: `daily_stop_consecutive_losses`
- phase2_unlock_ready: `False`

## Notes

- 学習は `target_return` 回帰、監査は `is_profitable_bet` への PR-AUC で実施した。
- 執行判定は `pred_return > θ` を基本とし、日次停止条件(損失率/連敗)を適用した。
