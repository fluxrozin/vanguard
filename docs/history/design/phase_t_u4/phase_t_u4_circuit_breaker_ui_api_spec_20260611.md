# Phase T U4 — サーキットブレーカー UI/API 仕様

> **アーカイブ（2026-06-19）**: 契約正本は [`api-and-data-contract.md`](../../../spec/api-and-data-contract.md) §4.16 · UI 正本は [`performance-dashboard-design.md`](../../../spec/performance-dashboard-design.md) §15.3。本ファイルは設計史の参照用である。

## 要点

- breaker_state はダッシュボード最上部に**常時表示**する運用状態である（NORMAL でも非表示にしない）。
- 守る方向（NORMAL→WATCH→DEFENSIVE→DEEP）は自動。戻す方向は RECOVERY_PENDING + preview→commit のみ。
- auto_halt / manual kill switch は別系統（別ボタン・別監査ログ）。

## 1. API エンドポイント

- **GET** `/api/v2/dashboard/breaker-state`
- 認証: 既存ダッシュボード API と同一
- キャッシュ: 推奨なし（運用状態は常に最新）

## 2. レスポンス必須フィールド

| フィールド                        | 型                                 | 説明                                       |
| --------------------------------- | ---------------------------------- | ------------------------------------------ |
| `breaker_state`                   | `BreakerState`                     | —                                          |
| `state_label_ja`                  | `string`                           | —                                          |
| `severity`                        | `string`                           | info · watch · defensive · deep · recovery |
| `reason_summary`                  | `string`                           | —                                          |
| `trigger_distance_gauges`         | `TriggerDistanceGauge[]`           | —                                          |
| `original_requested_preset`       | `PresetKey` または null            | —                                          |
| `effective_preset`                | `PresetKey` · all_stop · null      | —                                          |
| `fallback_mode`                   | defensive · deep · stop · none     | —                                          |
| `recovery_checklist`              | `RecoveryChecklistItem[]`          | —                                          |
| `shadow_comparison_summary`       | `ShadowComparisonSummary`          | —                                          |
| `manual_override_status`          | `ManualOverrideStatus` または null | —                                          |
| `auto_switch_enabled`             | `boolean`                          | —                                          |
| `recommended_implementation_mode` | `'monitor_only'`                   | —                                          |
| `registered_threshold_version`    | `string`                           | —                                          |
| `post_recovery_cooldown`          | `PostRecoveryCooldownSpec`         | —                                          |

## 3. breaker_state JSON 正本フィールド

PRO コンフィグ・プリセット設定と同列の監査対象とする。

- `current_state` / `previous_state`
- `transition_reason` / `trigger_id` / `trigger_values`
- `thresholds` / `registered_threshold_version` / `config_hash`
- `cause_type` / `selected_fallback` / `fallback_candidates`
- `suppressed_presets` / `applied_caps`
- `recovery_conditions` / `recovery_condition_status`
- `manual_override` / `manual_override_reason`
- `shadow_results` / `audit_log_id`

## 4. 状態ラベル（日本語・淡々トーン）

| 状態               | state_label_ja | severity  |
| ------------------ | -------------- | --------- |
| `NORMAL`           | 通常運用       | info      |
| `WATCH`            | 警戒監視中     | watch     |
| `DEFENSIVE`        | 守備運転中     | defensive |
| `DEEP`             | 深退避中       | deep      |
| `RECOVERY_PENDING` | 復帰判定中     | recovery  |

## 5. WATCH — トリガー距離ゲージ

発火が突然に見えないよう、各トリガーの発火線までの距離を 0〜100% で表示する。

```text
ローリング50点 hit-z: -1.4 / 発火線 -2.0  70%
ROI低下: 82% / 発火線 75%  65%
DD: -6.5% / 発火線 -8.0%  81%
hit-z drift: 0.14 / 発火線 0.20  70%
```

`trigger_distance_gauges[]` 要素:

- `trigger_id` / `metric` / `value` / `fire_threshold`
- `distance_pct`（1=余裕、0=発火）

## 6. 発火画面（4問に答える）

1. 何が発火したか（trigger_id + 実測値）
2. なぜその原因種別か（cause_type 診断根拠）
3. いま何が変わるか（effective_preset / applied_caps / 推奨数の Before→After）
4. どう戻るか（recovery_checklist）

## 7. 復帰チェックリスト

発火条件と復帰条件は異なる（ヒステリシス）。自動復帰禁止。

| 指標                 | measured_on                |   発火 |               復帰 |
| -------------------- | -------------------------- | -----: | -----------------: |
| hit-z (50点)         | shadow_standard            | < -2.0 |             > -1.0 |
| ROI (50点)           | shadow_standard            | < 0.75 |             > 0.85 |
| DD (100点)           | shadow_standard_equity     |  < -8% |              > -4% |
| hit-z drift 代理     | shadow_standard            | > 0.20 |             < 0.10 |
| 退避観察             | actual_fallback_stream     | 即時可 |     30買い目経過後 |
| 全トリガー fire 未満 | registered_trigger_streams |      — | 必須（復帰承認時） |

復帰承認（RECOVERY_PENDING → NORMAL）では、上記チェックリストに加え
`all_triggers_below_fire_threshold` が必須である。
承認直後は `post_recovery_cooldown`（10買い目）で同一 ticket/race の再発火を抑制する。

## 7.1 daily_loss_jpy のスケール注意

本番想定日次露出 100,000円規模を前提に fire=-50,000円とする。ホールドアウト実額では発火しにくいため、monitor_only 期間で再校正する。

## 8. シャドウ比較

退避中も未採用候補の仮想損益を記録し、淡々と表示する（大勝ち強調禁止）。

```text
シャドウ比較
実運用: -3,200円
標準継続: -18,400円
差分: +15,200円
```

## 9. 手動解除

- 条件未充足でも許可（理由入力必須・監査ログ必須）
- 解除範囲: 今日のみ / この開催のみ / 次回判定まで
- 解除中は「手動解除中」バッジを常時表示

## 10. プリセットボタン制御

| 状態             | 標準     | 集中         | 守備   | 深退避 |
| ---------------- | -------- | ------------ | ------ | ------ |
| NORMAL           | 選択可   | 選択可       | 選択可 | 詳細   |
| WATCH            | 警告付き | 警告付き     | 推奨   | 詳細   |
| DEFENSIVE        | 制限中   | 制限中       | 自動   | 選択可 |
| DEEP             | 無効     | cap付き/無効 | 制限中 | 自動   |
| RECOVERY_PENDING | 承認後   | 承認後       | 継続   | 継続   |

## 11. breaker_state サンプル（DEFENSIVE）

```json
{
  "status": "design_adopted_monitor_only_auto_switch_deferred",
  "recommended_implementation_mode": "monitor_only",
  "auto_switch_enabled": false,
  "current_state": "DEFENSIVE",
  "previous_state": "WATCH",
  "transition_reason": "rolling_50_hit_z fire",
  "trigger_id": "rolling_50_hit_z",
  "trigger_values": {
    "hit_z_50": -2.1,
    "rolling_roi_50": 0.72,
    "rolling_dd_100": -0.065,
    "hit_z_drift_proxy": 0.14
  },
  "thresholds": {
    "rolling_50_hit_z": {
      "trigger_id": "rolling_50_hit_z",
      "metric": "hit_z",
      "window": 50,
      "watch_threshold": -1.5,
      "fire_threshold": -2.0,
      "recovery_threshold": -1.0,
      "minimum_observation_count": 50,
      "cooldown": 10,
      "cooldown_unit": "tickets",
      "rationale": "実績的中率ベースの較正 z。予測確率ではなく買い目実績から算出する。",
      "registered_before_evaluation": true
    },
    "rolling_50_roi": {
      "trigger_id": "rolling_50_roi",
      "metric": "rolling_roi",
      "window": 50,
      "watch_threshold": 0.9,
      "fire_threshold": 0.75,
      "recovery_threshold": 0.85,
      "minimum_observation_count": 50,
      "cooldown": 10,
      "cooldown_unit": "tickets",
      "rationale": "直近50買い目の ROI 平均。単独ではなく DD と併用する。",
      "registered_before_evaluation": true
    },
    "rolling_100_dd": {
      "trigger_id": "rolling_100_dd",
      "metric": "rolling_dd",
      "window": 100,
      "watch_threshold": -0.06,
      "fire_threshold": -0.08,
      "recovery_threshold": -0.04,
      "minimum_observation_count": 100,
      "cooldown": 20,
      "cooldown_unit": "tickets",
      "rationale": "直近100買い目窓のトレーリング DD（負値）。",
      "registered_before_evaluation": true
    },
    "daily_loss_jpy": {
      "trigger_id": "daily_loss_jpy",
      "metric": "daily_loss_jpy",
      "window": null,
      "watch_threshold": -30000.0,
      "fire_threshold": -50000.0,
      "recovery_threshold": -20000.0,
      "minimum_observation_count": 1,
      "cooldown": 0,
      "cooldown_unit": "tickets",
      "rationale": "当日累積損失。本番想定日次露出100,000円規模を前提に -50,000円を fire とする。ホールドアウト上の実投下額では発火頻度が低いため、monitor_only で実測校正する。",
      "registered_before_evaluation": true
    },
    "consecutive_losses": {
      "trigger_id": "consecutive_losses",
      "metric": "consecutive_losses",
      "window": null,
      "watch_threshold": 12.0,
      "fire_threshold": 18.0,
      "recovery_threshold": 6.0,
      "minimum_observation_count": 18,
      "cooldown": 5,
      "cooldown_unit": "races",
      "rationale": "レース単位連敗（買い目単位ではない）。深DD型の補助。",
      "registered_before_evaluation": true
    },
    "hit_z_drift_proxy": {
      "trigger_id": "hit_z_drift_proxy",
      "metric": "hit_z_drift_proxy",
      "window": 50,
      "watch_threshold": 0.14,
      "fire_threshold": 0.2,
      "recovery_threshold": 0.1,
      "minimum_observation_count": 50,
      "cooldown": 15,
      "cooldown_unit": "tickets",
      "rationale": "hit-z の短期変化に基づく独自ドリフト代理指標。特徴量分布 PSI ではない。v1 閾値は monitor_only 蓄積後に再校正する。",
      "registered_before_evaluation": true
    }
  },
  "cause_type": "selection_degradation",
  "selected_fallback": "def_s2_wide_exclude",
  "fallback_candidates": [
    "def_s2_wide_exclude",
    "def_c1_half_budget",
    "focus_cap"
  ],
  "original_requested_preset": "standard",
  "effective_preset": "def_s2_wide_exclude",
  "suppressed_presets": ["standard", "focus"],
  "applied_caps": {
    "per_race_max_jpy": 1500,
    "wide_excluded": true
  },
  "post_recovery_cooldown": {
    "enabled": true,
    "unit": "tickets",
    "duration": 10,
    "blocks_same_ticket_refire": true,
    "blocks_same_race_refire": true,
    "counts_as_flapping_if_refire_attempted": true
  },
  "recovery_conditions": [
    {
      "id": "hit_z_recovery",
      "label": "シャドウ標準のローリング50点 hit-z > -1.0",
      "measured_on": "shadow_standard",
      "threshold": -1.0
    },
    {
      "id": "roi_recovery",
      "label": "シャドウ標準のローリング50点 ROI > 0.85",
      "measured_on": "shadow_standard",
      "threshold": 0.85
    },
    {
      "id": "dd_recovery",
      "label": "シャドウ標準エクイティの DD > -4%",
      "measured_on": "shadow_standard_equity",
      "threshold": -0.04
    },
    {
      "id": "hit_z_drift_recovery",
      "label": "hit-z ドリフト代理 < 0.10",
      "measured_on": "shadow_standard",
      "threshold": 0.1
    },
    {
      "id": "defensive_observation",
      "label": "退避運用で30買い目経過",
      "measured_on": "actual_fallback_stream",
      "threshold": 30
    },
    {
      "id": "all_triggers_below_fire_threshold",
      "label": "すべての発火トリガーが fire_threshold を再超過していない",
      "measured_on": "registered_trigger_streams",
      "required": true
    }
  ],
  "recovery_condition_status": [
    {
      "id": "hit_z_recovery",
      "measured_on": "shadow_standard",
      "met": true,
      "current": -0.6
    },
    {
      "id": "roi_recovery",
      "measured_on": "shadow_standard",
      "met": false,
      "current": 0.82
    },
    {
      "id": "defensive_observation",
      "measured_on": "actual_fallback_stream",
      "met": false,
      "current": 18,
      "required": 30
    },
    {
      "id": "hit_z_drift_recovery",
      "measured_on": "shadow_standard",
      "met": false,
      "current": 0.14
    },
    {
      "id": "dd_recovery",
      "measured_on": "shadow_standard_equity",
      "met": false,
      "current": -0.052
    },
    {
      "id": "all_triggers_below_fire_threshold",
      "measured_on": "registered_trigger_streams",
      "met": false,
      "current": null
    }
  ],
  "manual_override": null,
  "manual_override_reason": null,
  "shadow_results": {
    "actual_jpy": -3200,
    "standard_continue_jpy": -18400,
    "delta_vs_standard_jpy": 15200,
    "s2_continue_jpy": -3200,
    "c1_deep_jpy": -1100,
    "focus_cap_jpy": -8900
  },
  "audit_log_id": "cb-audit-20260611-001",
  "registered_threshold_version": "u4_cb_thresholds_v2",
  "daily_loss_jpy_scale_note": {
    "fire_threshold_jpy": -50000,
    "assumed_daily_exposure_jpy": 100000,
    "holdout_note": "daily_loss_jpy はホールドアウト実額に対しては発火しにくい。本番想定資金スケールに依存するため、monitor_only 期間で再校正する。",
    "production_rationale": "本番想定日次露出100,000円規模を前提に -50,000円を fire とする。"
  },
  "config_hash": "sha256:pending"
}
```

## 12. 再実行

```bash
uv run task analysis:run-phase-t-u4-circuit-breaker-design
```
