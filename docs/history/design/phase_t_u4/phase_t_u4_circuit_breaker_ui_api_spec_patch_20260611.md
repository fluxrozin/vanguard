# Phase T U4 — サーキットブレーカー UI/API 仕様パッチ

> **アーカイブ**: 内容は spec §4.16 に統合済み。

正本（アーカイブ）: `phase_t_u4_circuit_breaker_ui_api_spec_20260611.md` · **契約正本**: [`api-and-data-contract.md`](../../../spec/api-and-data-contract.md) §4.16

## 型修正（プレースホルダ廃止）

| フィールド                  | 型                                                         |
| --------------------------- | ---------------------------------------------------------- |
| `breaker_state`             | `BreakerState`                                             |
| `state_label_ja`            | `string`                                                   |
| `severity`                  | `'info' \| 'watch' \| 'defensive' \| 'deep' \| 'recovery'` |
| `reason_summary`            | `string`                                                   |
| `trigger_distance_gauges`   | `TriggerDistanceGauge[]`                                   |
| `original_requested_preset` | `PresetKey \| null`                                        |
| `effective_preset`          | `PresetKey \| 'all_stop' \| null`                          |
| `fallback_mode`             | `'defensive' \| 'deep' \| 'stop' \| 'none'`                |
| `recovery_checklist`        | `RecoveryChecklistItem[]`（`measured_on` 必須）            |
| `shadow_comparison_summary` | `ShadowComparisonSummary`                                  |
| `manual_override_status`    | `ManualOverrideStatus \| null`                             |

## `active_preset` 廃止

- `active_preset` は廃止する。
- UI ハイライトは `effective_preset` を用いる。
- ユーザー選択の保持は `original_requested_preset` のみ。

## `RecoveryChecklistItem`

```typescript
type RecoveryChecklistItem = {
  id: string;
  label: string;
  measured_on:
    | "shadow_standard"
    | "shadow_standard_equity"
    | "actual_fallback_stream"
    | "model_input_stream";
  threshold: number;
  current?: number;
  met: boolean;
};
```

エンドポイント: `/api/v2/dashboard/breaker-state`
