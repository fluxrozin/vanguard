# Meta Model Report: meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13

## Summary

- input_path: `artifacts/meta_dataset/p44_c02_adoption/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003_meta_dataset.csv`
- rows(scoped): `61387`
- n_features: `60`
- objective: `huber`
- metric: `l1`
- mean_mae: `0.567023`
- mean_pr_auc: `0.289507`
- best_threshold: `-0.691`
- best_slippage: `3.00%`
- bet_size_scale(base): `1.000`
- bet_size_scale(weekly_recommendation): `0.500`
- bet_size_scale(applied): `0.500`
- fixed_bet_amount(base): `100`
- fixed_bet_amount(applied): `50`
- weekly_recommendation_week: `2026w14`
- weekly_recommendation_action: `shrink`
- weekly_recommendation_reason: `cf_drift_status_ok|no_bet_status_ok|rollback_roi_streak_warn`
- best_roi: `0.733`
- best_roi_proxy_corrected: `0.733`
- best_n_bets: `12`
- best_max_drawdown: `-0.2%`
- best_sharpe_ratio: `-5.501`
- min_daily_loss_rate: `-100.00%`
- max_consecutive_losses: `4`
- daily_stop_triggered: `False`
- losing_streak_triggered: `False`
- guardrail_blocked_races: `0`
- guardrail_triggered: `False`
- guardrail_reasons: `none`
- phase2_unlock_ready: `False`

## Notes

- 学習は `target_return` 回帰、監査は `is_profitable_bet` への PR-AUC で実施した。
- 執行判定は `pred_return > θ` を基本とし、日次停止条件(損失率/連敗)を適用した。
