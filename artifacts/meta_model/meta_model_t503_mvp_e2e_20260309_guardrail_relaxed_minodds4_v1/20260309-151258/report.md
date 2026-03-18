# Meta Model Report: meta_model_t503_mvp_e2e_20260309_guardrail_relaxed_minodds4_v1

## Summary

- input_path: `artifacts/meta_dataset/t503_proxy_long_oof_2023_2025.csv`
- rows(scoped): `66110`
- n_features: `23`
- objective: `huber`
- metric: `l1`
- mean_mae: `0.498963`
- mean_pr_auc: `0.326219`
- best_threshold: `-0.789`
- best_slippage: `3.00%`
- best_roi: `1.219`
- best_roi_proxy_corrected: `1.374`
- best_n_bets: `87`
- best_max_drawdown: `-1.0%`
- best_sharpe_ratio: `3.543`
- min_daily_loss_rate: `-100.00%`
- max_consecutive_losses: `8`
- daily_stop_triggered: `False`
- losing_streak_triggered: `True`
- guardrail_blocked_races: `14`
- guardrail_triggered: `True`
- guardrail_reasons: `daily_stop_consecutive_losses`
- phase2_unlock_ready: `False`

## Notes

- 学習は `target_return` 回帰、監査は `is_profitable_bet` への PR-AUC で実施した。
- 執行判定は `pred_return > θ` を基本とし、日次停止条件(損失率/連敗)を適用した。
