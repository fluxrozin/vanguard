# Meta Model Report: meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13

## Summary

- input_path: `artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds_stepe_w098_w13.csv`
- rows(scoped): `66363`
- n_features: `58`
- objective: `huber`
- metric: `l1`
- mean_mae: `0.556311`
- mean_pr_auc: `0.327215`
- best_threshold: `-0.691`
- best_slippage: `3.00%`
- bet_size_scale(base): `1.000`
- bet_size_scale(weekly_recommendation): `1.000`
- bet_size_scale(applied): `1.000`
- fixed_bet_amount(base): `100`
- fixed_bet_amount(applied): `100`
- weekly_recommendation_week: `2026w20`
- weekly_recommendation_action: `continue`
- weekly_recommendation_reason: `cf_drift_status_ok`
- best_roi: `0.892`
- best_roi_proxy_corrected: `0.892`
- best_n_bets: `26`
- best_max_drawdown: `-1.2%`
- best_sharpe_ratio: `-1.585`
- min_daily_loss_rate: `-100.00%`
- max_consecutive_losses: `12`
- daily_stop_triggered: `False`
- losing_streak_triggered: `True`
- guardrail_blocked_races: `5`
- guardrail_triggered: `True`
- guardrail_reasons: `daily_stop_consecutive_losses`
- phase2_unlock_ready: `False`

## Notes

- 学習は `target_return` 回帰、監査は `is_profitable_bet` への PR-AUC で実施した。
- 執行判定は `pred_return > θ` を基本とし、日次停止条件(損失率/連敗)を適用した。
