# マルチユーザー化 + PRO 自動予測 — 実装計画書

Status: **Active**（Phase 0–5 **コード実装済** · Phase 5 **GO** — 2026-06-08）

## 未完了・本番未反映（2026-06-08）

| ID       | 項目                           | 状態              | ブロッカー   | 正本                                                                                                                                             |
| -------- | ------------------------------ | ----------------- | ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| MU-OPS-1 | 自動予測初回 `success`         | ✅ **2026-06-08** | —            | [aud5 closure](../../../analysis/evidence/multi_user_auto_predict_aud5_closure_20260608.md)                                                      |
| MU-OPS-2 | t6 オッズ未到達時の retry 実走 | ⏳ **任意**       | オッズ遅延日 | AUD-5 success 確認済 · retry ログ未観測（[aud5 closure](../../../analysis/evidence/multi_user_auto_predict_aud5_closure_20260608.md) follow-up） |

監査 cross-ref: [`plan_implementation_audit_20260603.md`](../../../review/plan_implementation_audit_20260603.md) AUD-5 · [`execution-backlog.md`](../../../guide/execution-backlog.md) §未完了キュー。

## 0. 文書の目的・位置づけ

本書は、Vanguard に **マルチユーザー利用（Google OAuth・ユーザー台帳・ per-user 予算）** と **PRO 自動予測（発走 30 分前・標準戦術固定）** を導入するための **実装計画書** である。

詳細設計（API・DB・認証フロー・スケジューラ・ストレージ）は [`multi-user-auto-predict-design.md`](../multi-user-auto-predict/multi-user-auto-predict-design.md) を正本とする。

### 0.1 本書が答える問い

1. **何を実装するか** — スコープ・非スコープ
2. **いつ・どの順序で実装するか** — Phase 分割と Gate
3. **いつ本番切替するか** — Cloudflare Access 削除タイミング
4. **完了の定義** — 受入基準

### 0.2 関連正本

| 文書                                                                                                | 関係                                                               |
| --------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------ |
| [`multi-user-auto-predict-design.md`](../multi-user-auto-predict/multi-user-auto-predict-design.md) | 詳細設計（本書の下位）                                             |
| [`docs/spec/webui-guide.md`](../../../spec/webui-guide.md)                                          | UI 仕様（§7.9 CF Access 廃止・OAuth 正本 — **改訂済 2026-05-29**） |
| [`docs/spec/api-and-data-contract.md`](../../../spec/api-and-data-contract.md)                      | API 契約（認証・user スコープ追補対象）                            |
| [`docs/spec/system-design.md`](../../../spec/system-design.md)                                      | システム境界                                                       |
| [`doctrine-integration-plan.md`](./doctrine-integration-plan.md)                                    | 思想・不変条件（Layer1 / EV ゲート等は変更しない）                 |

---

## 1. 背景と課題

### 1.1 実装前の課題（2026-05-28 起票時点）

| 領域            | 課題                                                       |
| --------------- | ---------------------------------------------------------- |
| 認証            | Cloudflare Access（Tunnel 前段）。アプリ内ユーザー概念なし |
| 予測トリガ      | 手動 `POST /api/races/{race_id}/predict` のみ              |
| PRO 予測履歴    | `var/predictions/{race_id}/` — グローバル共有              |
| PLAY セッション | `var/play_mode/{session_id}/` — 所有者なし                 |
| PRO 予算        | `budget_profile` + runtime override — **全員共通 1 本**    |
| ジョブ状態      | メモリ `_jobs`（再起動で消失）                             |

### 1.1.1 実装後の状態（2026-05-29 本番切替 · 2026-05-30 回帰確認）

| 領域            | 現行実装                                                                                   |
| --------------- | ------------------------------------------------------------------------------------------ |
| 認証            | **Google OAuth（Auth.js）** + HMAC `X-Vanguard-Auth`。CF Access **廃止済**（Tunnel 維持）  |
| ユーザー台帳    | `vanguard_app` DB（pending / active / disabled）· admin 承認 UI                            |
| 予測トリガ      | 手動 + **自動予測スケジューラ**（発走 30 分前〜5 分前・標準戦術固定）                      |
| PRO 予測履歴    | `var/predictions/{user_id}/{race_id}/` — per-user 分離                                     |
| PLAY セッション | `var/play_mode/{session_id}/` — **owner チェック**（API + パスサニタイズ）                 |
| PRO 予算        | per-user `budget_profile` + `user_daily_spend` + mutation preview/commit                   |
| 推論キャッシュ  | `race_inference_cache`（app-db）· キャッシュキーに `session_mode` / `play_session_id` 含む |
| ジョブ状態      | 非同期 predict job（メモリ）+ `auto_predict_runs`（app-db 監査）                           |

**残タスク**: ~~自動予測の初回 `success` / t6 retry~~ — **2026-06-08 クローズ**（[AUD-5 証跡](../../../analysis/evidence/multi_user_auto_predict_aud5_closure_20260608.md)）。**MU-OPS-2**（t6 retry 実走）は任意 follow-up。

### 1.2 解決したいこと

1. **10 人以下**の利用者を、**初回ログイン申請 + admin 承認**で安全に運用する
2. ユーザーごとに **総資金 / 1 レース上限 / 1 日上限** を持たせ、執行結果を分離する
3. **発走 30 分前**に PRO **標準戦術**で自動予測する（手動予測済みレースはスキップ）
4. **Cloudflare Access を廃止**し、**Google OAuth（Auth.js）** に認証を一本化する
5. Cloudflare **Tunnel は維持**（公開経路は `https://keiba-lab.com` のみ）

---

## 2. 確定方針（合意事項）

本計画の前提 Decision Log である。詳細は設計書を参照。

| ID  | 決定                 | 内容                                                                                                                                              |
| --- | -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| D1  | 認証                 | Google OAuth のみ（Auth.js / Next.js）。CF Access は段階的に廃止                                                                                  |
| D2  | プロビジョニング     | **初回 Google ログインで `users` を `pending` 自動作成**。`active` 化は **admin 承認のみ**（事前手動作成は不要）                                  |
| D3  | 規模                 | アクティブユーザー **10 人以下**                                                                                                                  |
| D4  | 予算                 | per-user: `kelly_bankroll`, `max_bet_per_race`, `max_bet_per_day` + 日次消費                                                                      |
| D5  | 自動予測対象         | **PRO のみ**。PLAY は対象外                                                                                                                       |
| D6  | 自動予測戦術         | **標準固定**（`pro_race_tactic=null`, `strategy_mode=long_horizon`）                                                                              |
| D7  | 推論共有             | レースあたり ML / EV 候補は **1 回**。執行層のみ **ユーザー数分**                                                                                 |
| D8  | 手動優先             | 当該レースに **手動 PRO 予測** があるユーザーは、自動予測 **スキップ**                                                                            |
| D9  | 公開                 | NAS + Tunnel。API/Frontend は **127.0.0.1 バインド維持**                                                                                          |
| D10 | admin と予算         | admin は **他人の予算を編集不可**。予算 mutation は **本人のみ**（`/pro/settings`）。admin は **承認時に初期予算 3 項目を設定**（以降は本人のみ） |
| D11 | Dev UI               | **`role=admin` のみ** `/dev/*` 到達可（`VANGUARD_DEV_UI_ENABLED=1` も必要）                                                                       |
| D15 | `/monitoring`        | **フロント（`/monitoring`・`/legacy/monitoring`）および `/api/monitoring/*` は admin のみ**（`active` 必須）                                      |
| D16 | bootstrap admin      | **`VANGUARD_BOOTSTRAP_ADMIN_EMAIL`** を migration seed（admin 0 名時のみ `active`）                                                               |
| D17 | 自動予測スケジューラ | **`asyncio` ポーリング**（`lifespan`）。APScheduler 不採用                                                                                        |
| D18 | dev DB ポート        | **`docker-compose.dev.yml`** — `127.0.0.1:15433:5432`（本番 ports なし）                                                                          |
| D12 | アプリ DB            | **`docker-compose` に `app-db` サービスを新設**。JVStable（競馬データ）とは **別コンテナ・別 DB**                                                 |
| D13 | ストレージ           | **ハイブリッド**（§design §6.4）: 予測 JSON は `var/{user_id}/`、台帳・状態は `app-db`                                                            |
| D14 | 分析・開発           | 本番 DB 非公開。**dev compose オーバーライド + export タスク**（§design §7）                                                                      |

---

## 3. スコープ

### 3.1 In Scope

- Auth.js + Google Provider、ログイン / ログアウト UI
- Next.js middleware（未認証 → `/login`）
- API プロキシでの identity 伝播 + FastAPI auth middleware
- **`app-db` サービス**（Docker Compose 新設）+ マイグレーション
- アプリ DB（`vanguard_app`）: users, user_daily_spend, auto_predict_runs, race_inference_cache
- 管理者 API / UI（**pending 一覧・承認 / 拒否（disabled）**、承認時初期予算設定）
- **`/pending` 承認待ち画面**（`status=pending` ユーザー向け）
- Dev UI: **admin role ゲート**（middleware + API）
- **`/monitoring`・`/api/monitoring/*` admin 専用**（member / pending は 403）
- 一般 API: `GET /api/me`、予測・設定・PLAY の user スコープ
- 予測パイプライン分割: 推論キャッシュ + per-user 執行
- PRO 予測スナップショットの user スコープ化
- PLAY セッション `owner_user_id` + 認可
- lifespan 内自動予測スケジューラ（5 分ポーリング）
- CF Access 削除手順・`webui-guide.md` §7.9 改訂
- 単体・結合テスト、smoke 手順更新

### 3.2 Out of Scope（本期）

- パスワード認証・メール OTP・GitHub OAuth 等（Google 以外）
- **即時 active のセルフサインアップ**（許可リストなしの自動 active 化）
- Celery / Redis / 独立 scheduler コンテナ
- 自動予測の戦術選択（保守 / 分散 / 積極）
- per-user 券種戦略 TOML（`best_portfolio_config.toml` は引き続き共有）
- プッシュ通知 / メール通知
- 監査ログの SIEM 連携

### 3.3 将来拡張（記録のみ）

- per-user ポートフォリオ override（券種重み・EV 閾値）
- 自動予測 ON/OFF のユーザー単位設定
- FastAPI 直公開時の Google ID Token 直接検証

---

## 4. Phase 計画

```text
Phase 0 ──→ Phase 1 ──→ Phase 2 ──→ Phase 3 ──→ Phase 4 ──→ Phase 5
  基盤       認証        ユーザー      予測分割      自動予測      CF Access 廃止
```

### Phase 0: 基盤準備（1 週）

**目的**: DB・設定・ディレクトリ骨格を整える。

| タスク                                                 | 成果物                           |
| ------------------------------------------------------ | -------------------------------- |
| `docker-compose.yml` に **`app-db`** 追加              | `docker/app-db/init.sql`, volume |
| **`docker-compose.dev.yml`**（`127.0.0.1:15433` のみ） | dev 用オーバーライド             |
| `VANGUARD_APP_DATABASE_URL`（`BaseSettings`）          | `config.py`, `.env.example`      |
| Alembic または初期 SQL マイグレーション                | `scripts/migrations/`            |
| Google Cloud OAuth クライアント（dev 用）              | Console 設定メモ                 |
| 設計書レビュー・Phase Gate 0                           | 本書 + design.md 合意            |

**Gate 0**: `docker compose up app-db api` でマイグレーション適用可能。**競馬 DB（`DB_*` / JVStable リモート）と `app-db` が接続設定上完全分離**されている。検証: `uv run task app:verify-app-db` — [Gate 0 証跡](../../../analysis/evidence/multi_user_auto_predict_app_db_gate0_20260529.md)（**2026-05-29 PASS**）。

---

### Phase 1: 認証（1〜1.5 週）

**目的**: Google OAuth でログインできる。**CF Access はまだ残す**（併用期間）。

| タスク                                          | 成果物                                                                                     |
| ----------------------------------------------- | ------------------------------------------------------------------------------------------ |
| Auth.js 導入（Google Provider）                 | `frontend/src/auth.ts`, `/login`                                                           |
| **`POST /api/internal/auth/upsert-on-login`**   | 初回 `pending` 作成 / 既存更新                                                             |
| middleware 拡張（`/pro`, `/play`, `/api` 保護） | `frontend/src/middleware.ts`                                                               |
| **`/pending` 承認待ち画面**                     | pending ユーザー専用                                                                       |
| プロキシ identity ヘッダ付与                    | `frontend/src/app/api/[[...path]]/route.ts`                                                |
| FastAPI `AuthMiddleware`（内部ヘッダ検証）      | `src/vanguard/middleware/auth.py`                                                          |
| `disabled` → 403 ページ                         | `frontend` 403 UI                                                                          |
| 環境変数                                        | `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `AUTH_SECRET`, `VANGUARD_INTERNAL_AUTH_SECRET` |

**Gate 1**:

- dev: 初回 Google ログイン → `pending` 作成 → `/pending` 表示
- `active` user は `/pro` 到達
- `disabled` user は 403
- CF Access 有効でも OAuth 動作（二重ログインは Phase 5 まで許容）

---

### Phase 2: ユーザー台帳・管理者（1 週）

**目的**: admin が **pending ユーザーを承認**し、初期予算を設定できる。

| タスク                                               | 成果物                                                      |
| ---------------------------------------------------- | ----------------------------------------------------------- |
| `GET /api/admin/users?status=pending`                | pending 一覧                                                |
| **`POST /api/admin/users/{id}/approve`**             | 承認 + 初期予算 3 項目 + role                               |
| **`POST /api/admin/users/{id}/reject`**              | `disabled` 化（任意）                                       |
| `GET /api/me`（pending / active 両対応）             | 一般ユーザー向け                                            |
| 管理者 UI                                            | `/pro/admin/users`（pending キュー + active 一覧）          |
| 初回 **bootstrap admin** seed                        | migration + `VANGUARD_BOOTSTRAP_ADMIN_EMAIL`（§design D16） |
| PLAY `owner_user_id` + 認可                          | `play_session_service.py`                                   |
| 既存 `/pro/settings` を **自分の予算のみ** に変更    | `v2-portfolio-settings.tsx` 改修                            |
| admin PATCH user から **予算フィールド除外**         | admin API バリデーション                                    |
| Dev UI **admin のみ** middleware ゲート              | `middleware.ts`, `dev-ui-config`                            |
| **`/monitoring` + `/api/monitoring/*` admin ゲート** | middleware + FastAPI auth                                   |

**Gate 2**:

- 初回ログイン → `pending` → admin 承認 → `active` → `/api/me` 200・`/pro` 利用可
- 承認前の pending user が `POST /predict` すると 403
- admin が他人の `mutation/preview` を叩くと 403（予算は self のみ）
- member が admin API を叩くと 403
- member が `/dev/*` にアクセスすると 403（`DEV_UI_ENABLED=1` でも）
- admin のみ `/dev/*` 到達可
- **member / pending が `/monitoring` または `/api/monitoring/*` → 403**
- admin のみ monitoring 到達可
- PLAY セッションは他 user から 404/403

---

### Phase 3: 予測パイプライン分割・ストレージ（2 週）

**目的**: 推論 1 回 + 執行 per-user。スナップショット user スコープ化。

| タスク                                      | 成果物                                   |
| ------------------------------------------- | ---------------------------------------- |
| `_build_inference_cache()` 抽出             | `prediction_service.py` リファクタ       |
| `apply_execution_for_user()`                | per-user 執行層                          |
| `race_inference_cache` 永続化               | DB or `var/inference_cache/`             |
| スナップショットパス `{user_id}/{race_id}/` | `prediction_snapshot_store.py`           |
| predict API: 認証 user の予算で執行         | `predictions.py`                         |
| 手動予測メタ `source=manual` 記録           | スナップショット metadata                |
| **`scripts/export_app_data.py` + taskipy**  | Phase 3 分析 export 正本（§design §7.4） |
| 既存グローバルスナップショット移行方針      | design.md §11.1 実行                     |
| 回帰テスト                                  | `tests/unit/test_prediction_*` 更新      |

**Gate 3**:

- 同一レースを 2 user で predict → 賭け金が予算に応じて異なる
- ML 推論は 1 回（ログ / キャッシュ hit で確認）
- 手動 predict 後、当 user の自動予測スキップフラグが立つ

---

### Phase 4: PRO 自動予測（1 週）

**目的**: 発走 30 分前・標準固定・active users 全員分の執行。

| タスク                                      | 成果物                                   |
| ------------------------------------------- | ---------------------------------------- |
| lifespan **`asyncio`** スケジューラ         | `src/vanguard/scheduler/auto_predict.py` |
| `auto_predict_runs` 冪等管理                | DB テーブル                              |
| t6 オッズ未到着リトライ                     | 25〜5 分前                               |
| `VANGUARD_AUTO_PREDICT_*` 設定              | `config.py`, `.env.example`              |
| 監視: 失敗ログ + `/monitoring` 追補（任意） | structlog / monitoring API               |
| 単体テスト                                  | scheduler, idempotency                   |

**Gate 4**:

- ステージングで当日レースが T-30 付近で自動実行される
- レースあたり推論 1 回、user 数分のスナップショット
- 手動済み user はスキップ、未手動 user のみ自動

---

### Phase 5: CF Access 廃止・本番切替（0.5 週）

**目的**: 認証一本化、ドキュメント・smoke 更新。

| タスク                         | 成果物                    |
| ------------------------------ | ------------------------- |
| 本番 Google OAuth クライアント | redirect URI 本番登録     |
| 全利用者ログイン確認           | smoke 記録                |
| CF Access Application 削除     | Cloudflare One 操作       |
| `webui-guide.md` §7.9 改訂     | CF Access → OAuth         |
| smoke / evidence 更新          | `docs/analysis/evidence/` |
| ロールバック手順               | runbook 節                |

**Gate 5（本番 GO）**:

- `https://keiba-lab.com` — Google ログインのみ（CF Access 画面なし）
- 未認証 API → 401
- 自動予測が稼働日に 1 レース以上成功（または t6 未到着で retry ログ確認）

---

## 5. スケジュール目安

| Phase | 期間      | 累計        |
| ----- | --------- | ----------- |
| 0     | 1 週      | 1 週        |
| 1     | 1〜1.5 週 | 2.5 週      |
| 2     | 1 週      | 3.5 週      |
| 3     | 2 週      | 5.5 週      |
| 4     | 1 週      | 6.5 週      |
| 5     | 0.5 週    | **約 7 週** |

バッファ込みで **8〜9 週** を見込む。

---

## 6. リスクと緩和

| リスク                   | 影響                   | 緩和                                      |
| ------------------------ | ---------------------- | ----------------------------------------- |
| OAuth 設定ミス           | 全員ログイン不可       | Phase 5 まで CF Access 併用               |
| 推論分割リファクタ       | 予測結果リグレッション | Phase 3 で既存単一 user テスト固定        |
| t6 オッズ遅延            | 自動予測失敗           | リトライ + structlog アラート             |
| 既存スナップショット移行 | 履歴消失               | 読取専用アーカイブ + 新パスのみ書込       |
| 二重ログイン UX          | Phase 1〜4             | Phase 5 で CF 削除（**2026-05-29 完了**） |

**2026-05-30 進捗サマリー**: [Gate 0 証跡](../../../analysis/evidence/multi_user_auto_predict_app_db_gate0_20260529.md) PASS · [Phase 5 証跡](../../../analysis/evidence/multi_user_auto_predict_phase5_cutover_20260529.md) **GO**（2026-06-08 AUD-5 クローズ）· [PLAY owner 回帰](../../../analysis/evidence/data_wait_batch_1_to_6_20260530.md) §2 PASS。

---

## 7. 受入基準（全体）

1. 管理者が UI でユーザーを追加し、Google アカウントでログインできる — **2026-05-29 本番確認済**
2. 未登録 Google アカウントは 403 である — **pending は `/pending`・disabled は 403（2026-05-29 確認済）**
3. ユーザーごとに予算 3 項目が独立し、同一レースの推奨賭け金が異なりうる — **実装済（per-user 執行）**
4. 発走 30 分前後に PRO 標準の自動予測が走り、user 別スナップショットが保存される — **2026-06-08 本番確認済**（[aud5 closure](../../../analysis/evidence/multi_user_auto_predict_aud5_closure_20260608.md)）
5. 手動 PRO 予測済み user には自動予測が走らない — **実装済（manual lock）**
6. CF Access なしで Tunnel 経由 HTTPS のみで運用できる — **2026-05-29 条件付き GO**
7. `uv run task quality` が通る — **継続確認**

---

## 8. 変更管理

| 変更種別          | 更新先                                                 |
| ----------------- | ------------------------------------------------------ |
| API 追加・認証    | `api-and-data-contract.md`, OpenAPI export             |
| UI 認証・管理画面 | `webui-guide.md`                                       |
| 環境変数          | `.env.example`                                         |
| 運用              | `docs/guide/operations-guide.md`（自動予測・OAuth 節） |
| 完了証跡          | `docs/analysis/evidence/multi_user_auto_predict_*`     |

---

## 9. Phase チェックリスト（要約）

### Phase 0

- [x] `vanguard_app` DB 接続が `.env` で設定可能 — [Gate 0 証跡](../../../analysis/evidence/multi_user_auto_predict_app_db_gate0_20260529.md)
- [x] 初期マイグレーション適用済み — `uv run task app:verify-app-db` PASS（2026-05-29）
- [x] Gate 0 受入 — JVStable 分離・export 含む 8 項目 PASS（2026-05-29）

### Phase 1

- [x] Google OAuth ログイン成功（dev）— 本番 `/login` に Google ボタン確認（2026-05-29）
- [x] 未認証 user 403 — smoke `api_unauthenticated_401` PASS
- [x] FastAPI が identity を解決 — smoke `internal_auth_rejects_unsigned` PASS

### Phase 2

- [x] admin CRUD UI 動作 — 2026-05-29 本番ブラウザ確認
- [x] `/pro/settings` が per-user 予算 — 2026-05-29 本番ブラウザ確認
- [x] PLAY owner チェック — 2026-05-30 自動回帰 PASS（`test_play_session_owner` + `test_play_sessions_api` + isolation）— [batch §2](../../../analysis/evidence/data_wait_batch_1_to_6_20260530.md)

### Phase 3

- [x] 推論キャッシュ hit（`race_inference_cache` DB + `ensure_race_inference_cache`）
- [x] per-user スナップショット（`var/predictions/{user_id}/` — Phase 2 から継続）
- [x] 手動 `source=manual` 記録（`prediction_source` フィールド + manual lock upsert）
- [x] `scripts/export_app_data.py` + `uv run task app:export-*`
- [x] 執行層 per-user 予算（`apply_execution_for_user` + `user_daily_spend`）

### Phase 4

- [x] スケジューラ稼働
- [x] auto_predict_runs 冪等
- [x] 標準戦術固定

### Phase 5

- [x] CF Access 削除（Cloudflare One 手動）— 2026-05-29 外部確認: OAuth のみ
- [x] 本番 smoke PASS（[証跡](../../../analysis/evidence/multi_user_auto_predict_phase5_cutover_20260529.md)）— 2026-05-29 ブラウザ手動 1–5 完了（自動予測実走は開催日保留）
- [x] 正本 doc 更新（`webui-guide.md` §7.9、`operations-guide.md` §5.9、smoke スクリプト）

---

## 10. 改訂履歴

| 日付       | 版           | 内容                                                                                             |
| ---------- | ------------ | ------------------------------------------------------------------------------------------------ |
| 2026-05-28 | Draft        | 初版起票（会話合意を反映）                                                                       |
| 2026-05-28 | Draft rev.1  | D10–D12 確定（admin 予算・Dev admin 限定・compose app-db）                                       |
| 2026-05-28 | Draft rev.2  | D13–D14・design §6.4 / §7 追記参照                                                               |
| 2026-05-28 | Draft rev.3  | D2 を **pending 自動作成 + admin 承認**（パターン B）に変更                                      |
| 2026-05-28 | Draft rev.4  | **D15** — `/monitoring` は admin 専用                                                            |
| 2026-05-28 | Draft rev.5  | **D16–D18** — 未決事項（O5–O7）を推奨どおり確定                                                  |
| 2026-05-29 | Active rev.1 | Phase 0 Gate 0 PASS · Phase 5 条件付き GO · 証跡 2 件・`app:verify-app-db`                       |
| 2026-05-30 | Active rev.2 | PLAY owner 回帰 PASS · [batch §2](../../../analysis/evidence/data_wait_batch_1_to_6_20260530.md) |
