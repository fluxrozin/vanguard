# Phase T U4 — サーキットブレーカー UI/API 実装前仕様パッチ

> **アーカイブ**: 内容は spec §4.16 に統合済み。

正本（アーカイブ）: `phase_t_u4_circuit_breaker_ui_api_spec_20260611.md` · **契約正本**: [`api-and-data-contract.md`](../../../spec/api-and-data-contract.md) §4.16

## v2 化（旧名廃止）

| 旧                    | 新                  |
| --------------------- | ------------------- |
| psi_proxy_hit_z_drift | hit_z_drift_proxy   |
| psi_proxy             | hit_z_drift_proxy   |
| PSI 代理              | hit-z ドリフト代理  |
| u4_cb_thresholds_v1   | u4_cb_thresholds_v2 |

## 追加フィールド

- `measured_on`（RecoveryChecklistItem 必須）
- `all_triggers_below_fire_threshold`
- `post_recovery_cooldown`
- `auto_switch_enabled: false`
- `registered_threshold_version: u4_cb_thresholds_v2`

## active_preset 廃止

`original_requested_preset` / `effective_preset` の2軸のみ。

エンドポイント: `/api/v2/dashboard/breaker-state`

## サンプル JSON（抜粋）

```json
{
  "status": "design_adopted_monitor_only_auto_switch_deferred",
  "auto_switch_enabled": false,
  "registered_threshold_version": "u4_cb_thresholds_v2",
  "post_recovery_cooldown": {
    "enabled": true,
    "unit": "tickets",
    "duration": 10,
    "blocks_same_ticket_refire": true,
    "blocks_same_race_refire": true,
    "counts_as_flapping_if_refire_attempted": true
  }
}
```
