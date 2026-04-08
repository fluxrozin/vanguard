# Meta Model Report: meta_p45_unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off_prev_k_pilot

## Summary

- input_path: `artifacts/meta_dataset/p45_from_stage1/unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off_prev_k_pilot_meta_dataset.csv`
- rows(scoped): `60342`
- n_features: `58`
- objective: `huber`
- metric: `l1`
- mean_mae: `0.595266`
- mean_pr_auc: `0.287712`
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
- best_roi: `1.293`
- best_roi_proxy_corrected: `1.293`
- best_n_bets: `6`
- best_max_drawdown: `-0.2%`
- best_sharpe_ratio: `2.084`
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
