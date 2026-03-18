# Meta Model Report: meta_model_emb_pca_sweep_kb_training_brief_kb_stable_comment_pca16_no_sc_20260317165006

## Summary

- input_path: `artifacts/meta_dataset/t503_proxy_long_oof_2023_2026w11.csv`
- rows(scoped): `116162`
- n_features: `46`
- objective: `huber`
- metric: `l1`
- mean_mae: `0.558068`
- mean_pr_auc: `0.307801`
- best_threshold: `-0.789`
- best_slippage: `3.00%`
- bet_size_scale: `0.500`
- fixed_bet_amount(base): `100`
- fixed_bet_amount(applied): `50`
- best_roi: `0.821`
- best_roi_proxy_corrected: `0.925`
- best_n_bets: `483`
- best_max_drawdown: `-5.1%`
- best_sharpe_ratio: `-4.223`
- min_daily_loss_rate: `-100.00%`
- max_consecutive_losses: `21`
- daily_stop_triggered: `False`
- losing_streak_triggered: `True`
- guardrail_blocked_races: `905`
- guardrail_triggered: `True`
- guardrail_reasons: `daily_stop_consecutive_losses`
- phase2_unlock_ready: `False`

## Notes

- 学習は `target_return` 回帰、監査は `is_profitable_bet` への PR-AUC で実施した。
- 執行判定は `pred_return > θ` を基本とし、日次停止条件(損失率/連敗)を適用した。
