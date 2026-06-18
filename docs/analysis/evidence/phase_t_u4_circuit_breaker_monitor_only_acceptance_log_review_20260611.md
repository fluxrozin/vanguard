# Phase T U4 — monitor_only 受け入れログ確認

## 判定

**ステータス:** `accepted_with_backlog`

**運用開始:** 条件付きで承認する。  
表示まわりのゲージだけ、追加修正を推奨する。  
自動プリセット切替は引き続き OFF とする。

---

## 確認したログ

| 項目               | 値                                                                                           |
| ------------------ | -------------------------------------------------------------------------------------------- |
| 正本ログ           | `var/monitoring/circuit_breaker_audit.jsonl`                                                 |
| 提出コピー         | `artifacts/monitoring/circuit_breaker_audit_after_runtime_patch_20260611.jsonl`              |
| パッチ前アーカイブ | `artifacts/monitoring/circuit_breaker_audit_pre_runtime_patch_20260611.jsonl`（9行・旧形式） |
| パッチ後エントリ数 | **2**                                                                                        |
| `event_type` あり  | はい                                                                                         |

パッチ前ログは `event_type` がなく、毎回 GET で重複追記されていた。  
パッチ後は新規生成ログのみを正本とした。

---

## 受け入れチェック結果

### 1. 状態が DEEP であること — **合格**

実 API 応答（層 C 実データ）:

- `current_state`: `DEEP`
- `state_label_ja`: 深退避中
- `reason_summary`: 復帰条件未充足
- 復帰チェックリスト充足: **1/6**（`defensive_observation` のみ）
- `all_triggers_below_fire_threshold`: `false`

監査ログに遷移イベントあり:

```json
{
  "event_type": "transition",
  "transition_from": "RECOVERY_PENDING",
  "transition_to": "DEEP",
  "current_state": "DEEP"
}
```

パッチ前の誤った `RECOVERY_PENDING` 固定は解消されている。

### 2. 通常 GET でログが増えないこと — **合格**

手順:

1. ログを空にし emitter state をリセット
2. `get_breaker_state_response(write_audit=True)` を **3回** 実行
3. 行数 **0 のまま**

その後 `debug_snapshot=true` で **1件** のみ `debug_snapshot` イベントが追記された。

### 3. 欠測が null のまま保持されること — **一部合格（ゲージのみ未完了）**

**合格（API 正本・復帰チェックリスト）**

- `trigger_values.hit_z_50`: `null`
- `trigger_values.hit_z_drift_proxy`: `null`
- `hit_z_drift_recovery`: `current=null`, `eligible=false`, `met=false`, `status=insufficient_observation`, `display_label=計測中`

**未完了（距離ゲージ）**

- `rolling_50_hit_z` / `hit_z_drift_proxy` ゲージが `value=0.0`, `distance_pct=1.0`, `eligible=true` と表示される
- 復帰チェックリストと `trigger_values` は null だが、ゲージ計算経路だけ 0.0 に化ける
- **バックログ:** `gauge_null_coercion_fix`（高）

### 4. シャドウ比較に s2 / c1 実数 — **合格**

エピソード窓（層 C 標準買い目）:

| 項目                    | 値（整数円） |
| ----------------------- | -----------: |
| `standard_continue_jpy` |      -72,201 |
| `s2_continue_jpy`       |      -72,201 |
| `c1_deep_jpy`           |      -59,813 |
| `focus_cap_jpy`         |       `null` |

候補:

- `def_s2_wide_exclude`: `available=true`, `profit_jpy=-72201`
- `def_c1_half_budget`: `available=true`, `profit_jpy=-59813`
- `focus_with_budget_cap`: `available=false`, `reason=focus shadow stream not available in layer C window`

金額は整数円。`daily_loss_jpy` は `trigger_values` 内で `-37705`（丸め済み・型は float フィールド）。

### 不変条件 — **合格**

- `auto_switch_enabled`: `false`
- `effective_preset`: `standard`（`original_requested_preset` と同一・自動変更なし）

---

## 残課題台帳（要約）

詳細は [`history/design/phase_t_u4/phase_t_u4_circuit_breaker_monitor_only_backlog_20260611.md`](../../history/design/phase_t_u4/phase_t_u4_circuit_breaker_monitor_only_backlog_20260611.md) を参照。

| 課題                                             | 優先度                 |
| ------------------------------------------------ | ---------------------- |
| ゲージ欠測の 0.0 化け修正                        | 高（受け入れフォロー） |
| focus シャドウストリーム実装                     | 高                     |
| heartbeat 仕様化（定期ジョブのみ）               | 中                     |
| emitter state 共有化（複数ワーカー前）           | 中                     |
| dd_recovery v3                                   | 中                     |
| daily_loss_jpy 本番校正                          | 中                     |
| auto_switch 採用基準（auto_halt_reference 超え） | 継続                   |

---

## 品質チェック

```text
uv run pytest tests/unit/test_circuit_breaker_runtime.py tests/unit/test_circuit_breaker_state_service.py -q
→ 12 passed

tests/api/test_dashboard_v2.py
→ リポジトリに未定義（スキップ）

uv run task quality:frontend
→ 前回 PASS（本タスクは文書・ログ確認のみ）
```

別件: 全件 `quality:backend` では T5 系テストが別途失敗しうる（U4 とは無関係）。

---

## 再現コマンド

```bash
# サービス層でログ再生成（API サーバ不要）
uv run python -c "from vanguard.services.circuit_breaker_state_service import get_breaker_state_response; get_breaker_state_response(write_audit=True)"

# 提出用コピー
cp var/monitoring/circuit_breaker_audit.jsonl artifacts/monitoring/circuit_breaker_audit_after_runtime_patch_20260611.jsonl
```
