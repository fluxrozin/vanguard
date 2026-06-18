# Phase T U4 — monitor_only 証拠品質パッチ

## 要点

- **目的**: monitor_only 開始直後に残った表示バグと監査ログの不整合を直し、将来の自動切替判断に使える証拠の質を上げる。
- **結論**: 4 項目（ゲージ欠測・s2 診断・transition 整合・会計基盤明示）を修正した。運用判定は **accepted_with_backlog** のまま。自動切替は **OFF** のまま。

## 1. 修正内容

| 項目               | 問題                                      | 対応                                                      |
| ------------------ | ----------------------------------------- | --------------------------------------------------------- |
| A. ゲージ欠測      | hit-z 欠測が `0.0` / 余裕 100% 表示       | `optional_metric_float` で欠測を保持。`計測中` 表示       |
| B. s2 フィルタ診断 | 標準と s2 損益一致の正当性が不明          | `shadow_filter_diagnostics` を API/監査ログに追加         |
| C. transition ログ | 時系列逆転・フィールド不整合・reason 欠落 | transition を debug_snapshot より先に emit。reason 必須化 |
| D. 会計基盤        | 端数損益の根拠が不明                      | `shadow_accounting_basis` で scaled_fractional を明示     |

## 2. 受け入れ確認

- ゲージ: `hit_z_50=null` 時 `value=null`, `distance_pct=null`, `eligible=false`, `display_label=計測中`
- s2: `filter_applied=true`, before/after 件数・除外数をログから読める
- transition: イベント順序 `transition` → `debug_snapshot`。`transition_from == previous_state`。`transition_reason` 非 null
- 会計: `mode=scaled_fractional`, `is_production_stake_ledger_equivalent=false`
- 不変条件: 通常 GET でログ追記なし、`auto_switch_enabled=false`, `effective_preset` 自動変更なし

## 3. テスト

```bash
uv run pytest tests/unit/test_circuit_breaker_runtime.py tests/unit/test_circuit_breaker_state_service.py -q
```

U4 関連 16 件 PASS。

`uv run task quality:backend` 全体では U4 無関係の既知失敗 2 件あり（T5 ablation、layer1_pure walk-forward）。

## 4. 成果物

| 種別       | パス                                                                                                                                                                                   |
| ---------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 証拠 JSON  | `artifacts/monitoring/phase_t_u4_circuit_breaker_monitor_only_evidence_quality_patch_20260611.json`                                                                                    |
| 監査 JSONL | `artifacts/monitoring/circuit_breaker_audit_after_evidence_quality_patch_20260611.jsonl`                                                                                               |
| バックログ | [`history/design/phase_t_u4/phase_t_u4_circuit_breaker_monitor_only_backlog_20260611.md`](../../history/design/phase_t_u4/phase_t_u4_circuit_breaker_monitor_only_backlog_20260611.md) |

## 5. 残課題（バックログ維持）

- focus シャドウストリーム（高）
- heartbeat 定期ジョブ（中）
- emitter state 共有化（中）
- auto_halt_reference 超え判定は production ticket ledger で再集計（会計基盤 note 参照）
