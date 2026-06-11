# Phase T U4 — monitor_only 証拠品質パッチ v2

## 要点

- **目的**: 前回の空窓取得では検証できなかった A/B を、実データ窓で閉じる。
- **結論**: Evidence Quality Patch v2 は完了。C/D に加え A/B も非ゼロ実データ窓で閉じた。monitor_only は **operationally_accepted** に進めてよい。自動切替は **OFF** のまま。

## 1. v2 で修正した項目

| 項目                   | 内容                                                                            |
| ---------------------- | ------------------------------------------------------------------------------- |
| 受け入れセルフチェック | `standard.n_tickets > 0` を必須化。空窓は `acceptance_evidence_valid=false`     |
| ゲージ理由コード       | `insufficient_observation` と `missing_required_inputs` を分離                  |
| filter_pass_rate       | 分母 0 は `null`（`0.0` にしない）                                              |
| 空窓規約               | `profit_jpy=null`, `available=false`, `unavailable_reason=no_tickets_in_window` |
| snapshot 語彙          | `debug_snapshot` は `previous_state` を廃止し `last_emitted_state` を使用       |
| emitter reset          | `transition_from=null`, `transition_reason=emitter_state_reset_initial_state`   |

## 2. 非ゼロ窓受け入れ結果

| 指標                       | 値                                         |
| -------------------------- | ------------------------------------------ |
| standard.n_tickets         | 300                                        |
| standard.stake_jpy         | 210,000                                    |
| s2 before/after            | 300 / 300                                  |
| s2 excluded_by_ticket_type | 0                                          |
| s2 filter_applied          | true                                       |
| s2_continue_jpy            | -72,201                                    |
| standard_continue_jpy      | -72,201                                    |
| s2 一致理由                | 正当な全通過（ワイド低オッズ除外対象なし） |

ゲージサンプル（hit_z）:

- `current_observation_count=393`, `minimum=50`
- `reason_if_ineligible=missing_required_inputs`（`pred_proba` はあるが正規 `predicted_probability` 未マップ）
- `display_label=計測不可`

## 3. 空窓受け入れ結果

- `standard.profit_jpy=null`
- 全候補 `available=false`
- `filter_pass_rate=null`
- `debug_snapshot` に `previous_state` なし、`last_emitted_state` あり

## 4. 再実行コマンド

```bash
uv run task analysis:run-phase-t-u4-circuit-breaker-monitor-only-evidence-quality-patch-v2
uv run pytest tests/unit/test_circuit_breaker_runtime.py tests/unit/test_circuit_breaker_state_service.py -q
```

## 5. 成果物

| 種別         | パス                                                                                                     |
| ------------ | -------------------------------------------------------------------------------------------------------- |
| レポート     | 本ファイル                                                                                               |
| JSON 正本    | `artifacts/monitoring/phase_t_u4_circuit_breaker_monitor_only_evidence_quality_patch_v2_20260611.json`   |
| 非ゼロ JSONL | `artifacts/monitoring/circuit_breaker_audit_after_evidence_quality_patch_v2_non_empty_20260611.jsonl`    |
| 空窓 JSONL   | `artifacts/monitoring/circuit_breaker_audit_after_evidence_quality_patch_v2_empty_window_20260611.jsonl` |

## 6. 不変条件

- `auto_switch_enabled=false`
- `effective_preset` 自動変更なし
- 通常 GET で監査ログ追記なし
- 自動切替は実装しない

## 7. 残バックログ

- focus シャドウストリーム
- heartbeat 定期ジョブ
- emitter 共有化
- production ticket ledger での再集計（自動切替判定前）
