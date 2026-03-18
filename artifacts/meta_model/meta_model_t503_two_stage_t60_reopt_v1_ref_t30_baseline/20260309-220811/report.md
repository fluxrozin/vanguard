# Meta Model Report: meta_model_t503_two_stage_t60_reopt_v1_ref_t30_baseline

## Summary

- input_path: `artifacts/meta_dataset/t503_2024_2025_t5_enriched_v2.csv`
- rows(scoped): `7609`
- n_features: `33`
- objective: `huber`
- metric: `l1`
- mean_mae: `0.513942`
- mean_pr_auc: `0.338952`
- best_threshold: `-0.843`
- best_slippage: `3.00%`
- best_roi: `1.565`
- best_roi_proxy_corrected: `1.565`
- best_n_bets: `31`
- best_max_drawdown: `0.0%`
- best_sharpe_ratio: `0.000`
- min_daily_loss_rate: `56.45%`
- max_consecutive_losses: `5`
- daily_stop_triggered: `False`
- losing_streak_triggered: `False`
- guardrail_blocked_races: `0`
- guardrail_triggered: `False`
- guardrail_reasons: `none`
- phase2_unlock_ready: `False`

## Notes

- 学習は `target_return` 回帰、監査は `is_profitable_bet` への PR-AUC で実施した。
- 執行判定は `pred_return > θ` を基本とし、日次停止条件(損失率/連敗)を適用した。
