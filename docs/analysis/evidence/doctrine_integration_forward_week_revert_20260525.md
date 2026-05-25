# Doctrine Integration — 層 A forward 週マップ Plan 正本へ復帰 — 2026-05-25

## 決定

運用方針 **選択肢 1** を採用する。

| 項目             | 内容                                                                                                   |
| ---------------- | ------------------------------------------------------------------------------------------------------ |
| 正式 forward 週  | **W1=2026w23, W2=2026w24**（Plan / [week map](./doctrine_integration_W1_week_map_20260525.md) どおり） |
| 前倒し (w19/w20) | **観測・パイプライン検証のみ**。Gate 1 正式判定には使わない                                            |
| トリガ           | 前倒し 2 週は `n_bets=5` で採用ゲート未達。数値緩和はしない                                            |
| 次アクション     | **予測 CSV 到達後**に `run_doctrine_layer_a_weekly.sh 2026w23` → `2026w24`                             |

## コード正本

`src/vanguard/analysis/doctrine_layer_a_config.py` の `DOCTRINE_FORWARD_WEEKS` を w23/w24 に復帰済み。

## w19/w20 の扱い

- 生成物は `artifacts/monitoring/mvp_weekly/2026w19*.json` 等に残す（削除しない）
- `gate1_forward_status.json` は w23/w24 を未完了として集計する
- P13 / zone_share の観測参考として参照可

## 関連 evidence

- 前倒し試行: [forward_week_amendment](./doctrine_integration_forward_week_amendment_20260525.md)
- Gate 1 進捗: [gate1_forward](./doctrine_integration_gate1_forward_20260525.md)（再エクスポートで w23 基準に更新）
