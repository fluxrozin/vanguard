# Doctrine Integration P17 Stage 4 — リリース証跡 — 2026-05-27

## 概要

P17 Stage 3b マージ（PR #5 @ `7b2a09c`）後の **Stage 4 ルート昇格リリース**を実施した。実装・レビューは **PR #6**（`feat/p17-stage4-route-promotion`）に集約する。

## PR・コミット

| コミット  | 内容                                                          |
| --------- | ------------------------------------------------------------- |
| `41a4191` | feat: ルート昇格・410・スナップショット・webui Stable         |
| `1664517` | fix: OpenAPI / `types.generated.ts` 同期、Docs Prettier（CI） |
| `1c2b721` | fix: レガシー内リンク `/legacy` 揃え、旧 URL 301              |

**PR**: [fluxrozin/vanguard#6](https://github.com/fluxrozin/vanguard/pull/6) — **マージ済** @ `9711d3f`（2026-05-27）

## 実施内容

| 項目                           | 結果                                                                                       |
| ------------------------------ | ------------------------------------------------------------------------------------------ |
| 新 UI URL                      | `/` → `/pro`、`/pro/*`、`/play/*`（`frontend/src/app/(operator)/`）                        |
| 旧 UI 隔離                     | `/legacy`、`/legacy/monitoring`、`/legacy/race/*`                                          |
| `/v2/*` 互換                   | `next.config.ts` で `/pro`・`/:path*` へ 301                                               |
| 旧ブックマーク                 | `/monitoring`・`/race/:raceId` → `/legacy/*` へ 301（`1c2b721`）                           |
| 旧 `single_race_opt` REST      | `GET/PUT /api/predictions/single-race-*` → **410 Gone**（`SINGLE_RACE_OPT_RETIRED`）       |
| 予測 POST 内 `single_race_opt` | **維持**（PLAY all_in・PRO 戦術の内部エンジン）                                            |
| 旧統計スナップショット         | `artifacts/legacy_single_race/20260527/`（`scripts/snapshot_legacy_single_race_stats.py`） |
| `webui-guide.md`               | **Stable (v3.0)** に格上げ                                                                 |

## 運用方針（2026-05-27 確定）

本番の日常運用は **`/pro`・`/play` のみ**とする。レガシー UI は参照用に **`/legacy` を残す**が、`single_race_opt` は廃止済みとみなす。レガシー **ソース削除は Stage 5 観察後**に別 PR で判断する。

詳細: [legacy UI 運用・削除方針](doctrine_integration_P17_legacy_ui_ops_policy_20260527.md)

## CI

| ジョブ                  | 結果（`1664517` 以降） |
| ----------------------- | ---------------------- |
| Backend Quality         | pass                   |
| Frontend Lint and Build | pass                   |
| API Schema Sync         | pass                   |
| Docs Format Check       | pass                   |

## 検証

```bash
uv run task quality:backend
uv run task quality:frontend
uv run pytest tests/unit/test_prediction_api.py -k "single_race_option_presets or single_race_ui_overrides"
```

手動確認: [運用方針証跡 §5](doctrine_integration_P17_legacy_ui_ops_policy_20260527.md#5-手動確認チェックリストpr-6-マージ本番デプロイ後)

## 次工程（Stage 5）

- [x] PR #6 を `main` にマージ — `9711d3f`（2026-05-27）
- [ ] 本番再デプロイ + 手動スモーク（運用方針 §5）
- [ ] 新 PRO mode 統計 1 週分蓄積
- [ ] PLAY 混入ゼロ確認
- [ ] 旧 `single_race_opt` API アクセスゼロ（ログ）
- [ ] レガシー UI 削除 GO 判定（§4 運用方針証跡）

**Stage 5 kickoff**: [doctrine_integration_P17_stage5_kickoff_20260527.md](doctrine_integration_P17_stage5_kickoff_20260527.md)
