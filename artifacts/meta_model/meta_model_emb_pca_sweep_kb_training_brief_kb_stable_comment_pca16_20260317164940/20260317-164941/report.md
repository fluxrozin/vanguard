# Meta Model Report: meta_model_emb_pca_sweep_kb_training_brief_kb_stable_comment_pca16_20260317164940

## Summary

- input_path: `artifacts/meta_dataset/t503_proxy_long_oof_2023_2026w11.csv`
- rows(scoped): `116162`
- n_features: `49`
- objective: `huber`
- metric: `l1`
- mean_mae: `0.558178`
- mean_pr_auc: `0.306394`
- best_threshold: `-0.789`
- best_slippage: `3.00%`
- bet_size_scale: `0.500`
- fixed_bet_amount(base): `100`
- fixed_bet_amount(applied): `50`
- best_roi: `0.788`
- best_roi_proxy_corrected: `0.889`
- best_n_bets: `442`
- best_max_drawdown: `-5.2%`
- best_sharpe_ratio: `-4.884`
- min_daily_loss_rate: `-100.00%`
- max_consecutive_losses: `21`
- daily_stop_triggered: `False`
- losing_streak_triggered: `True`
- guardrail_blocked_races: `938`
- guardrail_triggered: `True`
- guardrail_reasons: `daily_stop_consecutive_losses`
- phase2_unlock_ready: `False`

## Notes

- 学習は `target_return` 回帰、監査は `is_profitable_bet` への PR-AUC で実施した。
- 執行判定は `pred_return > θ` を基本とし、日次停止条件(損失率/連敗)を適用した。
