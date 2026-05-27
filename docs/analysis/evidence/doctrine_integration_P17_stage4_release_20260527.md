# Doctrine Integration P17 Stage 4 — リリース証跡 — 2026-05-27

## 概要

P17 Stage 3b マージ後の **Stage 4 ルート昇格リリース**を実施した。

## 実施内容

| 項目                      | 結果                                                                                       |
| ------------------------- | ------------------------------------------------------------------------------------------ |
| 新 UI URL                 | `/` → `/pro`、`/pro/*`、`/play/*`（`(operator)` route group）                              |
| 旧 UI 隔離                | `/legacy`、`/legacy/monitoring`、`/legacy/race/*`                                          |
| `/v2/*` 互換              | `next.config.ts` で `/pro`・`/:path*` へ 301 リダイレクト                                  |
| 旧 `single_race_opt` REST | `GET/PUT /api/predictions/single-race-*` → **410 Gone** (`SINGLE_RACE_OPT_RETIRED`)        |
| 旧統計スナップショット    | `artifacts/legacy_single_race/20260527/`（`scripts/snapshot_legacy_single_race_stats.py`） |
| `webui-guide.md`          | **Stable (v3.0)** に格上げ                                                                 |

## 検証

```bash
uv run task quality:backend
uv run task quality:frontend
uv run pytest tests/unit/test_prediction_api.py -k "single_race_option_presets or single_race_ui_overrides"
```

## 次工程（Stage 5）

- 新 PRO mode 統計 1 週分蓄積
- PLAY 混入ゼロ確認
- 旧 `single_race_opt` API アクセスゼロ（ログ）
