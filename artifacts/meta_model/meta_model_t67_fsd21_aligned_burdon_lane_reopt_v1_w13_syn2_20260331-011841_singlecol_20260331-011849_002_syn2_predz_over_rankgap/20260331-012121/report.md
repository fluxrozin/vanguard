# Meta Model Report: meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13_syn2_20260331-011841_singlecol_20260331-011849_002_syn2_predz_over_rankgap

## Summary

- input_path: `artifacts/feature_exploration/synthetic_ab_t67_w13_round2/20260331-011841/meta_dataset_with_syn2.csv`
- rows(scoped): `118161`
- n_features: `60`
- objective: `huber`
- metric: `l1`
- mean_mae: `0.563608`
- mean_pr_auc: `0.294091`
- best_threshold: `-0.691`
- best_slippage: `3.00%`
- bet_size_scale(base): `1.000`
- bet_size_scale(weekly_recommendation): `0.000`
- bet_size_scale(applied): `0.000`
- fixed_bet_amount(base): `100`
- fixed_bet_amount(applied): `1`
- weekly_recommendation_week: `2026w13`
- weekly_recommendation_action: `stop`
- weekly_recommendation_reason: `cf_drift_status_ok|rollback_roi_streak`
- best_roi: `1.028`
- best_roi_proxy_corrected: `1.028`
- best_n_bets: `106`
- best_max_drawdown: `-0.0%`
- best_sharpe_ratio: `0.431`
- min_daily_loss_rate: `-100.00%`
- max_consecutive_losses: `9`
- daily_stop_triggered: `False`
- losing_streak_triggered: `True`
- guardrail_blocked_races: `12`
- guardrail_triggered: `True`
- guardrail_reasons: `daily_stop_consecutive_losses`
- phase2_unlock_ready: `False`

## Notes

- 学習は `target_return` 回帰、監査は `is_profitable_bet` への PR-AUC で実施した。
- 執行判定は `pred_return > θ` を基本とし、日次停止条件(損失率/連敗)を適用した。
