# Meta Model Report: meta_model_t503_mvp_e2e_20260309_guardrail_relaxed_two_stage_t30_reopt_v3_prune_best

## Summary

- input_path: `artifacts/meta_dataset/t503_proxy_long_oof_2023_2025.csv`
- rows(scoped): `66110`
- n_features: `23`
- objective: `huber`
- metric: `l1`
- mean_mae: `0.499635`
- mean_pr_auc: `0.327844`
- best_threshold: `-0.797`
- best_slippage: `3.00%`
- best_roi: `0.937`
- best_roi_proxy_corrected: `1.057`
- best_n_bets: `363`
- best_max_drawdown: `-2.9%`
- best_sharpe_ratio: `-2.478`
- min_daily_loss_rate: `-100.00%`
- max_consecutive_losses: `15`
- daily_stop_triggered: `False`
- losing_streak_triggered: `False`
- guardrail_blocked_races: `0`
- guardrail_triggered: `False`
- guardrail_reasons: `none`
- phase2_unlock_ready: `True`

## Notes

- 学習は `target_return` 回帰、監査は `is_profitable_bet` への PR-AUC で実施した。
- 執行判定は `pred_return > θ` を基本とし、日次停止条件(損失率/連敗)を適用した。
