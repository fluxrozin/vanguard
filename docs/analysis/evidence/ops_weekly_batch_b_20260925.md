# 運用継続バッチ B — 2026-09-25（w34〜w38 埋め戻し後）

## 要点

- **目的**: 毎週の運用 4 項目を、P0-A **2026w34〜w38** 埋め戻し後に一括更新する。
- **結果**: 4 項目すべて記録完了。本番 TOML **変更なし**。
- **次**: **2026w39** 週末データ待ち · Gate 1 は連続 2 週 PASS 待ち

---

## 実行サマリ

| ID  | タスク                           | 結果            | 証跡                                                                                                                                      |
| --- | -------------------------------- | --------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| B1  | AUD-26 戦術 v3 週次観察          | ✅ 継続         | [`tactic_preset_v3_operator_observation_20260925_weekly.md`](./tactic_preset_v3_operator_observation_20260925_weekly.md)                  |
| B2  | Release B 手動購入・dry-run 監査 | ✅ PASS         | [`phase_t_release_b_weekly_ops_20260925.md`](./phase_t_release_b_weekly_ops_20260925.md)                                                  |
| B3  | CAL-LIVE / eval_lomo             | ✅ 1 開催観察済 | [activation](./stage1_live_calibration_eval_lomo_prod_activation_20260730.md) · [観察](./eval_lomo_prod_one_meet_observation_20260816.md) |
| B4  | 停止判定（週次ヘルス）           | ✅ 確認         | w34〜w38 すべて `stop` · streak 12→16（スナップショット下記）                                                                             |

---

## 停止判定スナップショット

| 週      | action | reason                                        | n_bets | roi_proxy_corrected | healthcheck JSON                                                                                           |
| ------- | ------ | --------------------------------------------- | -----: | ------------------: | ---------------------------------------------------------------------------------------------------------- |
| 2026w34 | stop   | `cf_drift_status_ok\|no_bet_rate_stop_streak` |      2 |                 0.0 | `artifacts/monitoring/mvp_weekly/status_snapshots/20260924_p0b_2026w34_check_weekly_operation_status.json` |
| 2026w35 | stop   | `cf_drift_status_ok\|no_bet_rate_stop_streak` |      3 |                 0.0 | `artifacts/monitoring/mvp_weekly/status_snapshots/20260924_p0b_2026w35_check_weekly_operation_status.json` |
| 2026w36 | stop   | `cf_drift_status_ok\|no_bet_rate_stop_streak` |      4 |               2.375 | `artifacts/monitoring/mvp_weekly/status_snapshots/20260925_p0b_2026w36_check_weekly_operation_status.json` |
| 2026w37 | stop   | `cf_drift_status_ok\|no_bet_rate_stop_streak` |      2 |                 1.4 | `artifacts/monitoring/mvp_weekly/status_snapshots/20260925_p0b_2026w37_check_weekly_operation_status.json` |
| 2026w38 | stop   | `cf_drift_status_ok\|no_bet_rate_stop_streak` |      0 |                 0.0 | `artifacts/monitoring/mvp_weekly/status_snapshots/20260925_p0b_2026w38_check_weekly_operation_status.json` |

`check-weekly-operation-status` は各週 `overall_ok=False`（**期待どおり** · 慎重モード継続）。見送り率 stop streak は **16 週**（w38）。

---

## AUD-26 影合算（w34–w38 · 正式 GO には使わない）

| 戦術     | n_bets |   ROI |
| -------- | -----: | ----: |
| 標準     |    184 | 0.599 |
| 利益最大 |    129 | 0.932 |
| 別券種   |    168 | 0.877 |

機械 smoke: `app:smoke-tactic-preset-v3-staging` **PASS**。本番 TOML 自動反映禁止。

読み: 前回窓（w31–w33）とは異なり、この窓では **利益最大の合算回収が標準を上回る**。標準は合算で元本割れ。単週の振れが大きい（w36 利益最大 ROI 2.47 · 他週は 0 近い）。

---

## eval_lomo（B3）

開催 2026-08-16 · 36 レース · ロールバックなし · BET 1/36。追加開催の観察はなし。見送り主因は予測差ゲート。閾値は緩和しない。

---

## 更新履歴

| 日付       | 内容                                |
| ---------- | ----------------------------------- |
| 2026-09-25 | w34〜w38 埋め戻し後に B1〜B4 を記録 |
