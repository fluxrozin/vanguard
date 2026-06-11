# Phase T U4 — サーキットブレーカー monitor_only ランタイム監査パッチ

## 要点

monitor_only API/UI 実装後の監査ログレビューで見つかったランタイム不具合を修正した。  
自動プリセット切替は引き続き OFF である。

## 修正内容

### A. 欠測復帰条件

- `current: null` の項目は `met: false` / `eligible: false` とする
- `status: insufficient_observation` / `display_label: 計測中` を付与

### B. RECOVERY_PENDING 遷移

- 復帰チェックリスト **全項目** が `eligible` かつ `met` のときのみ `RECOVERY_PENDING` へ遷移
- `defensive_observation` のみ充足では遷移しない
- `all_triggers_below_fire_threshold=false` では遷移しない

### C. null → 0.0 廃止

- `optional_metric_float` で欠測を保持
- ゲージ `distance_pct` は欠測時 `null`

### D. シャドウ比較

- エピソード窓で `standard_continue_jpy` / `s2` / `c1` を計算
- `focus_with_budget_cap` は layer C focus ストリームが無い場合 `available=false` と理由を返す

### E. 監査ログ

- 通常 GET ではスナップショット追記しない
- `event_type`: `transition` / `flapping` / `debug_snapshot` 等
- 状態変化・フラッピング増加時のみ追記
- `debug_snapshot=true` クエリ時のみ明示スナップショット

### F. 金額整数円化

- `round_jpy`（ROUND_HALF_UP）で `*_jpy` を整数化

## 不変条件（維持）

- `auto_switch_enabled: false`
- `effective_preset` 自動変更なし
- 将来の auto_switch 変更は I5 preview→commit のみ

## 再確認

```bash
uv run pytest tests/unit/test_circuit_breaker_runtime.py tests/unit/test_circuit_breaker_state_service.py -q
uv run task quality:backend
uv run task quality:frontend
```
