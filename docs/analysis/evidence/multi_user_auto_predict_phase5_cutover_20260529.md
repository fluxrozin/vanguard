# マルチユーザー + 自動予測 Phase 5 — 本番切替証跡 — 2026-05-29

## 概要

Phase 5（CF Access 廃止・Google OAuth 一本化）の切替記録である。実装・手順正本は [`operations-guide.md`](../../guide/operations-guide.md) §5.9 / [`webui-guide.md`](../../spec/webui-guide.md) §7.9。

## 実装完了（リポジトリ内）

| 項目                                                     | 状態            |
| -------------------------------------------------------- | --------------- |
| Auth.js + Google OAuth                                   | Phase 1 完了    |
| per-user 予測・自動予測                                  | Phase 3–4 完了  |
| 切替 runbook §5.9                                        | 完了            |
| スモーク `uv run task app:smoke-multi-user-cutover`      | 完了（5 項目）  |
| `webui-guide.md` §7.9 改訂                               | 完了            |
| middleware 未認証 API → **401**（307 リダイレクト修正）  | 2026-05-29      |
| Dockerfile.api に smoke / export / verify スクリプト同梱 | 2026-05-29      |
| `app:verify-app-db`（Phase 0 Gate 0）                    | 2026-05-29 PASS |

## Gate 5 チェックリスト（本番 — 手動）

切替実施者が PASS 時に `[x]` とする。

### 認証

- [x] 全 active user が `https://keiba-lab.com` で Google ログイン → `/pro` 到達 — **2026-05-29 本番ブラウザ確認**
- [x] CF Access ログイン画面が表示されない — **2026-05-29 外部確認**: `/login` に Google OAuth ボタンのみ（`cloudflareaccess.com` リダイレクトなし）
- [x] 未認証 `curl https://keiba-lab.com/api/races/dates` → **401**（302 ではない）— **2026-05-29 NAS 再デプロイ後** `401` 確認
- [x] 未認証ブラウザ `/pro` → `/login` リダイレクト — **2026-05-29 外部確認**: HTTP 307 → `/login?callbackUrl=%2Fpro`
- [x] `pending` user は `/pending` のみ（`/pro` 不可）— **2026-05-29 本番ブラウザ確認**
- [x] `disabled` user は 403 — **2026-05-29 本番ブラウザ確認**

### 管理・予算

- [x] admin が `/pro/admin` で user CRUD 可能 — **2026-05-29 本番ブラウザ確認**
- [x] `/pro/settings` が per-user 予算を反映 — **2026-05-29 本番ブラウザ確認**

### 自動予測

- [x] api ログ: `自動予測スケジューラを開始` — **2026-05-29 ローカル compose** `enabled=True poll_seconds=300`
- [x] 稼働日: `auto_predict_runs` に success ≥ 1、または t6 retry ログ — **2026-06-08 運用者確認** — [aud5 closure](./multi_user_auto_predict_aud5_closure_20260608.md)
- [x] `export_app_data.py --target auto-predict-runs` が CSV を出力 — **2026-05-29 コンテナ内** `count=0`（空 CSV 正常）

### インフラ

- [x] Cloudflare One → Access Application 削除済 — **2026-05-29 外部確認**: OAuth のみ（Access 画面なし）
- [x] Tunnel（`cloudflared`）稼働継続 — **2026-05-29** `https://keiba-lab.com` 応答あり
- [x] NAS ローカル: `docker compose exec api uv run python scripts/smoke_multi_user_cutover.py --api-base http://127.0.0.1:8000 --api-only` PASS — **2026-05-29 NAS**

## Gate 5 判定

| 項目             | 状態                                                                                                   |
| ---------------- | ------------------------------------------------------------------------------------------------------ |
| 認証・管理・予算 | **PASS**（2026-05-29 本番ブラウザ手動 1–5 完了）                                                       |
| 自動予測実走     | **PASS**（2026-06-08 運用者確認 — [aud5 closure](./multi_user_auto_predict_aud5_closure_20260608.md)） |
| 総合             | **GO** — OAuth 一本化・per-user 運用・自動予測実走を本番確認済                                         |

## ローカル smoke 記録

| 日付       | 環境                       | 結果 | 備考                                                                |
| ---------- | -------------------------- | ---- | ------------------------------------------------------------------- |
| 2026-05-29 | `127.0.0.1:8000` / `:3000` | PASS | 5 項目（api health / api 401 / internal 401 / pro→login / api 401） |
| 2026-05-29 | api コンテナ `--api-only`  | PASS | 3 項目                                                              |

## 本番 smoke 記録

| 日付       | 実施者 | Gate 5 | 備考                                                                                     |
| ---------- | ------ | ------ | ---------------------------------------------------------------------------------------- |
| 2026-05-29 | agent  | 部分   | CF Access 廃止・OAuth UI・API 401（curl）                                                |
| 2026-05-29 | 運用者 | PASS   | 本番ブラウザ手動 1–5（active / pending / disabled / admin CRUD / per-user settings）完了 |

## 参照

- [実装計画 Phase 5](../../history/plans/multi-user-auto-predict/multi-user-auto-predict-plan.md)
- [詳細設計 §10.4](../../history/plans/multi-user-auto-predict/multi-user-auto-predict-design.md)
- [Phase 0 app-db Gate 0 証跡](./multi_user_auto_predict_app_db_gate0_20260529.md)
- [P17 Stage 5 smoke（legacy）](./doctrine_integration_P17_stage5_smoke_20260527.md)

## 更新履歴

| 日付       | 内容                                                                                                                    |
| ---------- | ----------------------------------------------------------------------------------------------------------------------- |
| 2026-05-29 | 初版（コード修正・ローカル smoke・部分本番確認）                                                                        |
| 2026-05-29 | NAS 再デプロイ後 API 401 確認、本番ブラウザ手動 1–5 PASS 追記                                                           |
| 2026-05-29 | 正本 doc 同期（plan / design / webui / operations / backlog）                                                           |
| 2026-06-08 | AUD-5 クローズ — 自動予測実走 PASS（[aud5 closure](./multi_user_auto_predict_aud5_closure_20260608.md)）· Gate 5 **GO** |
