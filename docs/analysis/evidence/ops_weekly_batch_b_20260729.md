# 運用継続バッチ B — 2026-07-29 完走

## 要点

- **目的**: 毎週の運用 4 項目（AUD-26 · Release B · CAL-LIVE · 停止判定）を w29/w30 完走後に一括更新する。
- **結果**: 4 項目すべて記録完了。本番 TOML **変更なし**。正式 GO / eval_lomo 採用は **保留継続**。
- **次**: **2026w31** DB 待ち · 次開催での手動購入ログ追記 · CAL-LIVE round 5（または採用再合議）

## 実行サマリ

| ID  | タスク                           | 結果     | 証跡                                                                                                                     |
| --- | -------------------------------- | -------- | ------------------------------------------------------------------------------------------------------------------------ |
| B1  | AUD-26 戦術 v3 週次観察          | ✅ 継続  | [`tactic_preset_v3_operator_observation_20260729_weekly.md`](./tactic_preset_v3_operator_observation_20260729_weekly.md) |
| B2  | Release B 手動購入・dry-run 監査 | ✅ PASS  | [`phase_t_release_b_weekly_ops_20260729.md`](./phase_t_release_b_weekly_ops_20260729.md)                                 |
| B3  | CAL-LIVE-1 shadow 観測           | ✅ r3/r4 | [`stage1_live_calibration_shadow_round3_20260729.md`](./stage1_live_calibration_shadow_round3_20260729.md)               |
| B4  | 停止判定（週次ヘルス）           | ✅ 確認  | w29/w30 とも `stop` · `rollback_guardrail_streak`（スナップショット下記）                                                |

## 停止判定スナップショット

| 週      | action | rollback_reason           | n_bets | roi_proxy_corrected | healthcheck JSON                                                                                           |
| ------- | ------ | ------------------------- | ------ | ------------------- | ---------------------------------------------------------------------------------------------------------- |
| 2026w29 | stop   | rollback_guardrail_streak | 2      | 1.35                | `artifacts/monitoring/mvp_weekly/status_snapshots/20260729_p0b_2026w29_check_weekly_operation_status.json` |
| 2026w30 | stop   | rollback_guardrail_streak | 5      | 0.70                | `artifacts/monitoring/mvp_weekly/status_snapshots/20260729_p0b_2026w30_check_weekly_operation_status.json` |

`check-weekly-operation-status` は `overall_ok=False` で RuntimeError 終了（**期待どおり** · 慎重モード継続）。

## 更新履歴

| 日付       | 内容        |
| ---------- | ----------- |
| 2026-07-29 | 初版 — 完走 |
