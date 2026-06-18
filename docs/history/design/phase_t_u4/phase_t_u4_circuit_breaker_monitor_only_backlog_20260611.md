# Phase T U4 — monitor_only 運用期間バックログ

> **アーカイブ**: monitor_only は **2026-06-11 クローズ**。未完了宿題の正本参照は spec §4.16.6 · [`execution-backlog.md`](../../../guide/execution-backlog.md)。

monitor_only 受け入れログ確認（2026-06-11）、証拠品質パッチ v1/v2（2026-06-11）、センサー・シャドウ行動検証（2026-06-11）で台帳化した宿題である。  
自動プリセット切替は対象外であり、引き続き OFF とする。

**運用判定**: `operationally_accepted`  
**クローズ**: monitor_only として **完了**（2026-06-11）— [`monitor_only_close`](../analysis/evidence/phase_t_u4_circuit_breaker_monitor_only_close_20260611.md)

> 本書は **運用期間バックログ** である。完了ブロッカーではない項目を管理する。自動プリセット切替は対象外（OFF 維持）。

---

## 完了（monitor_only クローズ 2026-06-11）

サーキットブレーカー monitor_only 実装・検証はクローズ済み。以下は証拠チェーンの記録である。

| 段階                         | 状態                   |
| ---------------------------- | ---------------------- |
| 設計〜センサー・シャドウ検証 | 完了                   |
| 運用判定                     | operationally_accepted |
| 自動切替                     | 未採用・OFF            |

---

## 完了（センサー・シャドウ行動検証 2026-06-11）

| 項目                  | 内容                                                    |
| --------------------- | ------------------------------------------------------- |
| hit-z 計算式突合      | 固定基準率 7.9%、`uses_predicted_probability=false`     |
| hit-z required fields | `actual_hit` のみ。`predicted_probability` は不要       |
| s2 券種構成診断       | `n_by_ticket_type`, `missing/unknown_ticket_type_count` |
| s2 合成テスト         | wide 除外・低 EV 除外を固定                             |
| c1 合成テスト         | budget cap・stake 削減を固定                            |
| 非ゼロ窓再取得        | `acceptance_evidence_valid=true`                        |

---

## 完了（証拠品質パッチ v2 2026-06-11）

| 項目                       | 内容                                                      |
| -------------------------- | --------------------------------------------------------- |
| ゲージ理由コード分離       | `insufficient_observation` / `missing_required_inputs` 等 |
| 非ゼロ窓 s2 診断           | filter_applied=true・券種/EV 診断で説明可能               |
| 空窓 null 規約             | profit_jpy=null, filter_pass_rate=null                    |
| 受け入れセルフチェック     | standard.n_tickets > 0 必須                               |
| transition / snapshot 語彙 | transition 正本、snapshot は last_emitted_state           |
| shadow_accounting_basis    | scaled_fractional 明示（v1 完了）                         |

---

## A. focus シャドウストリーム（優先度: 高）

`calibration_drift` の primary fallback は `focus_with_budget_cap` である。  
現状、層 C 窓に focus 買い目が無い場合は `available=false` と理由を返すが、較正劣化分岐の証拠は蓄積されない。

```json
{
  "backlog_item": "focus_shadow_stream",
  "priority": "high",
  "reason": "calibration_drift の primary fallback が focus_with_budget_cap であり、較正劣化分岐の証拠蓄積に必要"
}
```

---

## B. heartbeat 仕様（優先度: 中）

```json
{
  "heartbeat_policy": {
    "enabled": true,
    "frequency": "daily_or_race_day",
    "writes_when": "scheduled_job_only",
    "fields": [
      "current_state",
      "auto_switch_enabled",
      "config_hash",
      "registered_threshold_version",
      "shadow_availability",
      "last_transition_at"
    ],
    "reason": "ログの空白が健全な無変化なのか監視停止なのか区別するため"
  }
}
```

**注意:** 通常 GET では heartbeat を書かない。

---

## C. emitter state のマルチプロセス耐性（優先度: 中）

```text
現行 monitor_only 実装の監査ログ emitter state は単一ワーカー前提である。
複数ワーカー運用時は emitter state を SQLite / Postgres / Redis 等の共有ストアへ移すこと。
```

```json
{
  "backlog_item": "shared_audit_emitter_state",
  "priority": "medium",
  "trigger": "before_multi_worker_deployment",
  "candidate_backends": ["SQLite", "Postgres", "Redis"]
}
```

正本パス: `var/monitoring/circuit_breaker_audit_emitter_state.json`

---

## D. シャドウ会計の本番再評価（優先度: 中〜高）

`shadow_accounting_basis.mode=scaled_fractional` を明示済み。  
`auto_halt_reference` 超えを自動切替判定の根拠にする場合は、**production_pipeline の 100 円単位チケット会計で再集計**する。

---

## E. predicted_probability マッピング（優先度: 中）

hit-z は固定基準率ベースであり、**predicted_probability マッピングは hit-z の必須前提ではない**。  
ただし、将来の calibration 系・EV 診断・focus 比較で必要になり得るため、中優先バックログとして残す。

```json
{
  "backlog_item": "predicted_probability_column_mapping",
  "priority": "medium",
  "scope": "calibration_drift, ev_diagnostics, focus_comparison",
  "not_required_for": ["rolling_50_hit_z", "hit_z_drift_proxy"]
}
```

---

## F. その他（中〜継続）

| 課題                    | 内容                                                     |
| ----------------------- | -------------------------------------------------------- |
| dd_recovery v3          | post-fire segment equity DD を復帰判定候補に             |
| daily_loss_jpy 本番校正 | 本番日次露出に応じて fire 閾値を再校正                   |
| auto_switch 採用基準    | `no_breaker` 超えに加え `auto_halt_reference` 超えが必要 |
