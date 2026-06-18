# Phase T U4 — monitor_only センサー・シャドウ行動検証

## 要点

- **目的**: hit-z の計算式を登録仕様と突合し、s2/c1 の「呼ばれた」だけでなく「実際に除外・削減する」ことを固定する。
- **結論**: Sensor & Shadow Verification は完了。monitor_only は **operationally_accepted** を維持する。自動切替は **OFF** のまま。

## 1. hit-z 計算式監査

| 項目                              | 結果                                       |
| --------------------------------- | ------------------------------------------ |
| 登録 rationale                    | 実績的中率ベースの z（予測確率は使わない） |
| 実装基盤                          | `fixed_baseline_hit_rate` = 7.9%           |
| `uses_predicted_probability`      | false                                      |
| `formula_matches_registered_spec` | true                                       |
| 必須入力                          | `actual_hit` のみ                          |

式:

```text
observed_hit_rate = sum(actual_hit) / n
hit_z = (observed_hit_rate - 0.079) / sqrt(0.079 * 0.921 / n)
```

v2 では `missing_required_inputs=["predicted_probability"]` だったが、本パッチで固定基準率化により解消した。

## 2. 非ゼロ窓 hit-z ランタイム

| 項目                       | 値    |
| -------------------------- | ----- |
| current_observation_count  | 393   |
| valid_input_count          | 50    |
| eligible                   | true  |
| value                      | +1.07 |
| distance_pct               | 1.0   |
| uses_predicted_probability | false |

## 3. s2 シャドウフィルタ

### 実データ窓（エピソード 344 件）

| 項目                                     | 値                                              |
| ---------------------------------------- | ----------------------------------------------- |
| n_by_ticket_type                         | wide=58, exacta=70, trio=69, show=59, win=37, … |
| missing_ticket_type_count                | 0                                               |
| unknown_ticket_type_count                | 0                                               |
| before / after                           | 344 / 138                                       |
| excluded_by_ticket_type                  | 0                                               |
| excluded_by_ev_threshold                 | 206                                             |
| filter_action_verified_by_synthetic_test | true                                            |

実窓ではワイド低オッズ（odds&lt;4）対象が 0 件のため、主な除外は EV 閾値（1.06 未満）による。合成テストで wide 除外・低 EV 除外を別途固定済み。

### 合成テスト期待

- wide（odds 3.5）→ 券種除外
- umaren（ev 1.05）→ EV 除外
- umaren（ev 1.40）→ 通過
- before/after = 3 / 1

## 4. c1 シャドウフィルタ

### 実データ窓

| 項目                                     | 値                |
| ---------------------------------------- | ----------------- |
| stake_before / after                     | 237,800 / 225,400 |
| budget_cap_applied                       | true              |
| n_races_before / after                   | 80 / 80           |
| stake_ratio_after_filter                 | 0.948             |
| filter_action_verified_by_synthetic_test | true              |

標準 stake と異なり、コピー疑いは閉じた。

## 5. 受け入れセルフチェック

```json
{
  "standard_n_tickets_gt_zero": true,
  "standard_stake_jpy_gt_zero": true,
  "shadow_filter_diagnostics_non_empty": true,
  "ticket_type_diagnostics_present": true,
  "hit_z_runtime_eligible_or_valid_reason": true,
  "acceptance_evidence_valid": true
}
```

## 6. 不変条件

- `auto_switch_enabled=false`
- `effective_preset` 自動変更なし
- 通常 GET で監査ログ追記なし
- `shadow_accounting_basis.mode=scaled_fractional`

## 7. 再実行コマンド

```bash
uv run task analysis:run-phase-t-u4-circuit-breaker-sensor-shadow-verification
uv run pytest tests/unit/test_circuit_breaker_runtime.py tests/unit/test_circuit_breaker_state_service.py -q
```

## 8. 成果物

| 種別       | パス                                                                                                                                                                                   |
| ---------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| JSON 正本  | `artifacts/monitoring/phase_t_u4_circuit_breaker_sensor_shadow_verification_20260611.json`                                                                                             |
| JSONL      | `artifacts/monitoring/circuit_breaker_audit_after_sensor_shadow_verification_20260611.jsonl`                                                                                           |
| バックログ | [`history/design/phase_t_u4/phase_t_u4_circuit_breaker_monitor_only_backlog_20260611.md`](../../history/design/phase_t_u4/phase_t_u4_circuit_breaker_monitor_only_backlog_20260611.md) |

## 9. 最終判定

Sensor & Shadow Verification は完了。hit-z は登録仕様どおり固定基準率ベースであり、predicted_probability は不要。s2/c1 は合成テストで除外・削減行動が固定され、実データ窓でも診断可能。monitor_only は operationally_accepted を維持。自動切替は引き続き OFF。

## 10. monitor_only クローズ

本検証をもってサーキットブレーカー monitor_only は **完了クローズ** した。  
正本: [`phase_t_u4_circuit_breaker_monitor_only_close_20260611.md`](phase_t_u4_circuit_breaker_monitor_only_close_20260611.md)
