# Meta Model Report: meta_p44_unified_opt_best_t67_fsd21_p44_drop_sc_prev_excuse_type_ord_fair

## Summary

- input_path: `artifacts/meta_dataset/p44_ablation_from_stage1/unified_opt_best_t67_fsd21_p44_drop_sc_prev_excuse_type_ord_meta_dataset.csv`
- rows(scoped): `60342`
- n_features: `60`
- objective: `huber`
- metric: `l1`
- mean_mae: `0.562265`
- mean_pr_auc: `0.294874`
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
- best_roi: `0.400`
- best_roi_proxy_corrected: `0.400`
- best_n_bets: `17`
- best_max_drawdown: `-1.3%`
- best_sharpe_ratio: `-13.955`
- min_daily_loss_rate: `-100.00%`
- max_consecutive_losses: `10`
- daily_stop_triggered: `False`
- losing_streak_triggered: `False`
- guardrail_blocked_races: `0`
- guardrail_triggered: `False`
- guardrail_reasons: `none`
- phase2_unlock_ready: `False`

## Notes

- **fair_compare**: 週次推奨オフ・`bet_size_scale=1.0`・日次停止を評価に適用しない (横比較用)。
- 学習は `target_return` 回帰、監査は `is_profitable_bet` への PR-AUC で実施した。
- 執行判定は `pred_return > θ` を基本とし、日次停止条件(損失率/連敗)を適用した。
