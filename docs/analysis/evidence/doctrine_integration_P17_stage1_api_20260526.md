# Doctrine Integration P17 — Stage 1 バックエンド配線 — 2026-05-26

## 概要

P17 Stage 1（runbook §17.3）のバックエンド配線を `feat/doctrine-P17-stage1-session-mode-api` ブランチで実装した。

## 実装範囲

| 項目                                   | 状態 | 備考                                                                                                        |
| -------------------------------------- | ---- | ----------------------------------------------------------------------------------------------------------- |
| `session_mode` (`pro` / `play`)        | ✅   | `PredictRaceRequest` / 予測レスポンス                                                                       |
| `pro_race_tactic`                      | ✅   | `single_race_preset` への写し + `single_race_opt` 内部マップ                                                |
| PLAY ストレージ                        | ✅   | `var/play_mode/{session_id}/`（`session.json` + `predictions/`。Docker `./var` bind mount）                 |
| PLAY 予測読取 API                      | ✅   | `GET .../play/sessions/{sid}/races/{race_id}/prediction/{snapshots,latest,version}`（2026-05-26 follow-up） |
| 本格集計フィルタ                       | ✅   | `pro_mode_stats_filter.py`                                                                                  |
| `POST /api/portfolio/mutation/preview` | ✅   | 必須 3 項目 + `preview_hash`                                                                                |
| `POST /api/portfolio/mutation/commit`  | ✅   | `preview_hash` 必須 (422)                                                                                   |
| `POST /api/play/sessions`              | ✅   | PLAY セッション開始                                                                                         |
| `single_race_opt` Deprecation ヘッダ   | ✅   | GET/PUT single-race-\* , predict(single_race_opt)                                                           |
| 単体テスト                             | ✅   | `test_play_session_isolation.py` / `test_portfolio_mutation_preview.py`                                     |

## 検証

```bash
uv run pytest tests/unit/services/test_play_session_isolation.py tests/unit/services/test_portfolio_mutation_preview.py -v
uv run task quality:backend
uv run task api:export-openapi
```

## 次手

- Stage 2: `frontend/app/v2/` 新 UI 実装
- OpenAPI → Frontend 型生成 (`npm --prefix frontend run types:generate:api`)
- follow-up: `scripts/mvp_weekly_summary.py` への `pro_mode_stats_filter` 配線
- 正本同期: `api-and-data-contract.md` §6.3 / checklist §5.16–§5.18 / runbook §17.4（2026-05-26）
