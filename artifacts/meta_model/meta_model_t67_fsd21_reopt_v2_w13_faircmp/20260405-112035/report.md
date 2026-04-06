# Meta Model Report: meta_model_t67_fsd21_reopt_v2_w13_faircmp

## Summary

- input_path: `artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds.csv`
- rows(scoped): `59660`
- n_features: `58`
- objective: `huber`
- metric: `l1`
- mean_mae: `0.560532`
- mean_pr_auc: `0.296764`
- best_threshold: `-0.785`
- best_slippage: `3.00%`
- bet_size_scale(base): `1.000`
- bet_size_scale(weekly_recommendation): `1.000`
- bet_size_scale(applied): `1.000`
- fixed_bet_amount(base): `100`
- fixed_bet_amount(applied): `100`
- weekly_recommendation_week: `None`
- weekly_recommendation_action: `continue`
- weekly_recommendation_reason: `auto_apply_disabled`
- best_roi: `0.754`
- best_roi_proxy_corrected: `0.754`
- best_n_bets: `48`
- best_max_drawdown: `-1.0%`
- best_sharpe_ratio: `-7.942`
- min_daily_loss_rate: `-100.00%`
- max_consecutive_losses: `9`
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
