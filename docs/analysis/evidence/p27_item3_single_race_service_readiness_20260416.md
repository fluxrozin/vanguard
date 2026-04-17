# P2-7.1 項 3 補足 — single_race 系の再起動後整合（2026-04-16）

## 背景

チェックリスト項 3 は **API 実運用で `single_race_opt` を試す場合**の記録を求める。本記録は **ユーザー報告の API 再起動後**、開発用ホストから **HTTP (`127.0.0.1:8000`) が未接続**であったため、**FastAPI 層と同一のサービス関数**でプリセット・UI 上書きの読取り整合を確認した。

## HTTP 層

- `curl http://127.0.0.1:8000/api/health` は **接続拒否**（本リポジトリ作業環境に API プロセスなし）。
- 実 API 上での `POST /races/{race_id}/predict` による **`strategy_mode` / `single_race_overrides` の記録**は、**稼働中のホスト**で別途実施すること。

## サービス層（Python）

同一リポジトリ内で以下を実行し、JSON を `artifacts/p45_runs/` に保存した。

| 内容                                       | 出力ファイル                                                          |
| ------------------------------------------ | --------------------------------------------------------------------- |
| `get_single_race_option_presets()`         | `artifacts/p45_runs/p27_item3_single_race_presets_20260416.json`      |
| `read_single_race_ui_overrides_envelope()` | `artifacts/p45_runs/p27_item3_single_race_ui_overrides_20260416.json` |

起動時に `best_portfolio_config.toml` をロードするログが出ることを確認した（`prediction_service` の既存挙動）。

## 改訂履歴

| 日付       | 内容     |
| ---------- | -------- |
| 2026-04-16 | 初版作成 |
