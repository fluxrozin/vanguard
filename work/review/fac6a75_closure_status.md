# レビュー fac6a75 — クローズ状況 (2026-06-04)

**基準 ref**: `fac6a75`  
**対応コミット**: `ff438d7` 以降の追補を含む

## 凡例

| 記号 | 意味 |
|------|------|
| ✅ | コード・文書で対応済み |
| 📋 | 運用・別リポジトリ（チェックリストのみ） |
| ➖ | 不採用（Doctrine 上の設計決定） |

## Blocker / Major / Minor（Vanguard リポジトリ内）

| ID | 状態 | 備考 |
|----|------|------|
| B-A1 | ✅ | internal バイパスコメント |
| M-A1〜A3, A5, A7, A8 | ✅ | 本番 bypass・認証・CORS・例外・UUID・CI 分離 |
| M-C1〜C8 | ✅ | dd_headroom・ログ・認証・TOML・評価 API 等 |
| M-D1, M-D2 | ✅ | T-30 proxy 除外・meta odds 除外 |
| M-P1, M-P2 | ✅ | walk-forward inner OOF・stack_meta |
| M-S1, M-S3, M-S4 | ✅ | EV 整合・MILP cap・破産確率**監視** |
| m-D1〜m-D3 (コード) | ✅ | 定数 doc・`is_t30_proxy`・layer1_pure 検証・§11.5 |
| m-P1〜m-P3 | ✅ | ブレンド検証・joblib・Kelly 週次 + mutation + UI |
| m-S1〜m-S6 | ✅ | 券種 cap・equity・max_rounds・設計 evidence |
| m-A4 | ✅ | jti + **ファイルストア** (`VANGUARD_AUTH_JTI_STORE_PATH`) |
| m-A6 | ✅ | `Depends(require_dev_ui)` |
| m-C5 | ✅ | `tomli_w` |
| m-S3 (解除フロー) | ✅ | `POST /portfolio/auto-halt/release` + JSONL |
| Nit | ✅ / 📋 | `.env.production.example` 追加。auth_bypass ラッパーは現状維持 |

## 意図的に不採用（完了扱い）

| 項目 | 理由 |
|------|------|
| auto-halt / 破産確率による**自動停止** | I3・2026-06-02 設計。監視 JSON のみ。`operations-guide` §4.2.2 |
| MILP 目的 = Kelly 最大化 | m-S6。二段階（MILP + Kelly）を維持 |
| Full Kelly | m-S6 |

## 運用・外部（📋）

| 項目 | 正本 |
|------|------|
| 週次 Kelly 反映（手動） | `uv run task ops:apply-weekly-kelly` または PRO UI「週次推奨でプレビュー」 |
| proxy 除外後の学習データ再生成 | 運用判断（`exclude_t30_proxy_rows` 既定 True） |
| jvstable ETL 監査 | `docs/analysis/evidence/jvstable_race_entry_stats_audit_checklist_20260604.md` |
| `ensemble_oof_stacking=True` 本番化 | 有効化前 E2E 検証（コード対応済み） |

## 参照

- 設計メモ: `docs/analysis/evidence/review_fac6a75_residual_design_notes_20260604.md`
- レビュー正本: `work/review/vanguard_review_fac6a75.md`
