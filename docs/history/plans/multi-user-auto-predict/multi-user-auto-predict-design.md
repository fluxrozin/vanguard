# マルチユーザー化 + PRO 自動予測 — 詳細設計書

Status: **Draft**（2026-05-28 起票）

実装計画: [`multi-user-auto-predict-plan.md`](../multi-user-auto-predict/multi-user-auto-predict-plan.md)

---

## 1. システムコンテキスト

### 1.1 構成図

```mermaid
flowchart TB
  subgraph internet [Internet]
    User[ユーザー ≤10人]
  end

  subgraph cf [Cloudflare]
    Tunnel[Tunnel のみ<br/>Access 廃止]
  end

  subgraph nas [NAS Docker]
    Next[Next.js :3000<br/>Auth.js + プロキシ]
    API[FastAPI :8000<br/>Auth middleware]
    Sched[AutoPredict Scheduler]
    AppDB[(app-db PG<br/>vanguard_app)]
    Var[var/]
    JV[(JVStable PG<br/>競馬データ LAN)]
  end

  User -->|https://keiba-lab.com| Tunnel
  Tunnel --> Next
  Next -->|/api + internal identity| API
  API --> Sched
  API --> AppDB
  API --> Var
  API --> JV
```

### 1.2 設計原則

1. **認証は Next.js（Google OAuth）、プロビジョニングは Vanguard DB（pending → admin 承認）**
2. **FastAPI は 127.0.0.1 のみ** — identity は Next プロキシが付与する内部ヘッダで受け取る
3. **推論共有・執行分離** — レース単位 ML 1 回、ユーザー数分の執行
4. **自動予測は PRO 標準固定** — 手動予測済み user はスキップ
5. **Doctrine 不変条件は変更しない** — Layer1 純粋・EV ゲート・Kelly 分数等

---

## 2. 認証・認可

### 2.1 方式

| 項目         | 選定                          |
| ------------ | ----------------------------- |
| IdP          | Google OAuth 2.0              |
| フロント実装 | Auth.js（Next.js App Router） |
| セッション   | JWT 戦略（`AUTH_SECRET`）     |
| バックエンド | 内部署名付きヘッダ（後述）    |

Cloudflare Access は **Phase 5 で削除済**（2026-05-29 — [切替証跡](../../../analysis/evidence/multi_user_auto_predict_phase5_cutover_20260529.md)）。Tunnel は維持。

### 2.2 ログインフロー（パターン B: pending 自動作成 + admin 承認）

```mermaid
sequenceDiagram
  actor U as ユーザー
  participant N as Next.js
  participant G as Google
  participant A as FastAPI
  participant D as vanguard_app DB

  U->>N: Google でログイン
  N->>G: OAuth
  G->>N: profile (email, name)
  N->>A: POST /internal/auth/upsert-on-login
  alt email 未登録
    A->>D: INSERT users status=pending
  else 既存
    A->>D: UPDATE last_login_at
  end
  alt status=active
    N->>U: Session → /pro
  else status=pending
    N->>U: Session → /pending（承認待ち）
  else status=disabled
    N->>U: 403
  end
```

**bootstrap（D16）**: 初回 deploy 時、`role=admin` が 0 名なら **`VANGUARD_BOOTSTRAP_ADMIN_EMAIL`** を migration seed で `active` + `admin` 投入する（§10.1）。

### 2.3 初回ログイン upsert（Auth.js + internal API）

Google OAuth 成功後、**signIn は `disabled` 以外を許可**する（`pending` もセッション可）。

```typescript
// 概念
callbacks: {
  async signIn({ user, account }) {
    if (!user.email) return false;
    const res = await fetch(`${INTERNAL}/api/internal/auth/upsert-on-login`, {
      method: "POST",
      headers: { /* internal secret */ },
      body: JSON.stringify({
        email: user.email,
        display_name: user.name ?? "",
      }),
    });
    if (!res.ok) return false;
    const body = await res.json(); // { status: "pending" | "active" | "disabled" }
    return body.status !== "disabled";
  },
}
```

**`upsert-on-login` の振る舞い**:

| 既存 `status` | 動作                                                             |
| ------------- | ---------------------------------------------------------------- |
| なし（初回）  | `INSERT` — `status=pending`, 予算は **テンプレ既定値**（§2.3.1） |
| `pending`     | `last_login_at` 更新のみ                                         |
| `active`      | `last_login_at` 更新、`display_name` 同期（任意）                |
| `disabled`    | 403 — レコード変更なし                                           |

**事前に admin が user 行を作る必要はない**。admin の作業は **承認キュー処理のみ**。

#### 2.3.1 承認前の予算テンプレ（pending 作成時）

`config` または `budget_profile` 由来の既定値を pending 行に入れる（承認前は執行に使わない）。

```text
VANGUARD_USER_BUDGET_DEFAULT_KELLY_BANKROLL_JPY=857000
VANGUARD_USER_BUDGET_DEFAULT_MAX_BET_PER_RACE_JPY=5000
VANGUARD_USER_BUDGET_DEFAULT_MAX_BET_PER_DAY_JPY=180000
```

admin **承認時**に上書き可能（§8.1 `approve`）。承認後の変更は **本人** の `/pro/settings` のみ。

### 2.4 Next → FastAPI identity 伝播

プロキシ (`frontend/src/app/api/[[...path]]/route.ts`) がセッションから payload を組み立て、HMAC 署名付きヘッダを付与する。

**ヘッダ**:

| ヘッダ            | 内容                                                                     |
| ----------------- | ------------------------------------------------------------------------ |
| `X-Vanguard-Auth` | Base64(JSON `{ user_id, email, role, status, exp }`) + `.` + HMAC-SHA256 |

**検証**（FastAPI middleware）:

1. ヘッダ存在チェック → 無ければ `401`
2. HMAC 検証（`VANGUARD_INTERNAL_AUTH_SECRET`）→ 失敗 `401`
3. `exp` 検証（±60 秒 skew）
4. `users` テーブル再読込。`disabled` → `403`（`USER_DISABLED`）
5. `request.state.user` に `UserContext` を設定
6. **mutating / 業務 API** は `status=active` のみ（`pending` → `403` `USER_PENDING`）。**例外**: `GET /api/me`、internal 系

**pending ユーザーのフロント制限**（middleware）:

- 到達可: `/pending`, `/login`, `/auth/*`, `/api/me`, ログアウト
- それ以外（`/pro`, `/play`, `/api/races/*` 等）→ `/pending` へリダイレクト

**開発環境**: `VANGUARD_AUTH_BYPASS=1` + 固定 dev user（テスト専用。本番禁止）。

### 2.5 ロール

| role     | 権限                                                                                         |
| -------- | -------------------------------------------------------------------------------------------- |
| `admin`  | pending **承認 / 拒否**、active 一覧・`disabled` 化、**`/monitoring`**、Dev UI、自動予測設定 |
| `member` | 自分の予算編集（`/pro/settings`）、自分の予測・PLAY（**active のみ**）                       |

**予算編集の境界（D10・確定）**:

- **admin も member も** `/pro/settings` で編集できるのは **自分の予算のみ**
- admin は **`POST /api/admin/users/{id}/approve`** で **承認時にのみ** 予算 3 項目を設定（初期値）
- 承認後 admin が他人の予算を変更する API **は存在しない**
- `POST /api/portfolio/mutation/*` は **常に auth user 自身** の予算にのみ適用

### 2.6 Dev UI アクセス（D11・確定）

現行の二重ゲート（`VANGUARD_DEV_UI_ENABLED=1` + `/dev` middleware）に **role ゲート** を追加する。

| 条件                        | `/dev/*`          |
| --------------------------- | ----------------- |
| `VANGUARD_DEV_UI_ENABLED≠1` | 404（現行どおり） |
| enabled かつ `role=member`  | **403**           |
| enabled かつ `role=admin`   | 到達可            |

実装:

1. Auth.js セッションに `role` を載せる（ログイン時に `/api/me` または DB lookup）
2. `frontend/src/middleware.ts` の matcher に `/dev/:path*` を追加し、`role !== admin` なら 403
3. API の `dev_debug` 付与も **`role=admin`** かつ Dev ヘッダー時のみ（三重ゲート）

`VANGUARD_DEV_UI_ENABLED=1` は本番 NAS でも admin デバッグ用に **on のまま** にできるが、member には見えない。

### 2.7 週次監視 `/monitoring`（D15・確定）

週次運用状況・性能ダッシュボード用の **監視 UI / API は admin 専用** とする（一般 member・pending ユーザーは不可）。

| 対象     | パス例                                                                     | 条件                              |
| -------- | -------------------------------------------------------------------------- | --------------------------------- |
| フロント | `/monitoring`（→ `/legacy/monitoring` リダイレクト）、`/legacy/monitoring` | `status=active` かつ `role=admin` |
| API      | `/api/monitoring/*`                                                        | 同上                              |

| 条件                | 結果                                    |
| ------------------- | --------------------------------------- |
| 未認証              | 401 / `/login` へ                       |
| `pending`           | 403（`/pending` と同様、業務 API 不可） |
| `active` + `member` | **403**                                 |
| `active` + `admin`  | 到達可                                  |
| `disabled`          | 403                                     |

**実装**:

1. Next.js middleware: matcher に `/monitoring`, `/legacy/monitoring` を追加。`role !== admin` なら 403
2. FastAPI: `monitoring` router に **admin 必須** dependency（auth middleware 後段）
3. PRO ナビ・フッターから monitoring へのリンクは **出さない**（admin も URL 直アクセス or 将来 admin メニューのみ）
4. Dev UI 内の performance タブは §2.6 どおり admin + Dev 有効時のみ（`/api/monitoring/performance` も admin ゲート）

**根拠**: 週次 ROI・DD・内部 metrics は Operator 向け。member の PRO 画面（§9.3 非表示原則）と整合する。

### 2.8 環境変数

| 変数                            | 所在           | 説明                         |
| ------------------------------- | -------------- | ---------------------------- |
| `GOOGLE_CLIENT_ID`              | frontend       | OAuth クライアント           |
| `GOOGLE_CLIENT_SECRET`          | frontend       | OAuth シークレット           |
| `AUTH_SECRET`                   | frontend       | Auth.js JWT 署名             |
| `AUTH_URL`                      | frontend       | 本番 `https://keiba-lab.com` |
| `VANGUARD_INTERNAL_AUTH_SECRET` | frontend + api | プロキシ↔API HMAC 共有鍵     |
| `VANGUARD_APP_DATABASE_URL`     | api            | アプリ DB 接続               |
| `VANGUARD_AUTH_BYPASS`          | api            | dev のみ `0/1`               |

---

## 3. データモデル（vanguard_app）

競馬データ DB（JVStable・リモート LAN）とは **別ホスト・別コンテナ・別 DB 名** とする（D12・確定）。

### 3.0 Docker Compose: `app-db` サービス

**方針**: Vanguard リポジトリの `docker-compose.yml` に **アプリ専用 PostgreSQL** を追加する。JVStable の DB コンテナやリモート PG には **テーブルを作らない**。

**理由**:

| 観点             | 別 compose DB                             | JVStable 同一 PG         |
| ---------------- | ----------------------------------------- | ------------------------ |
| 責務分離         | ◎ 競馬データとアプリ状態が混ざらない      | △ スキーマ混在           |
| マイグレーション | ◎ Vanguard リポジトリ完結                 | △ 別システム依存         |
| バックアップ     | ◎ アプリ DB 単体で snapshot 可            | △ 競馬 DB と寿命が異なる |
| 運用             | NAS 上コンテナ 1 個増（10 人規模は数 MB） | 接続先が増えるだけ       |

**compose 追記案**:

```yaml
  app-db:
    image: postgres:18-alpine
    restart: unless-stopped
    environment:
      POSTGRES_DB: vanguard_app
      POSTGRES_USER: ${VANGUARD_APP_DB_USER:-vanguard_app}
      POSTGRES_PASSWORD: ${VANGUARD_APP_DB_PASSWORD:?set in .env}
      TZ: Asia/Tokyo
    volumes:
      - vanguard_app_pgdata:/var/lib/postgresql/data
      - ./docker/app-db/init.sql:/docker-entrypoint-initdb.d/01-init.sql:ro
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${VANGUARD_APP_DB_USER:-vanguard_app} -d vanguard_app"]
      interval: 5s
      timeout: 5s
      retries: 5
    # ホスト公開ポートなし（Docker 内部ネットワークのみ）

  api:
    depends_on:
      app-db:
        condition: service_healthy
    environment:
      - VANGUARD_APP_DATABASE_URL=postgresql://${VANGUARD_APP_DB_USER:-vanguard_app}:${VANGUARD_APP_DB_PASSWORD}@app-db:5432/vanguard_app

volumes:
  vanguard_app_pgdata:
```

**接続の整理**:

| 用途               | 設定                        | 接続先                        |
| ------------------ | --------------------------- | ----------------------------- |
| 競馬データ（既存） | `DB_*` / `DATABASE_URL`     | JVStable（LAN リモート）      |
| アプリ状態（新規） | `VANGUARD_APP_DATABASE_URL` | `app-db:5432`（compose 内部） |

WSL 開発で compose 外から `api` を叩く場合のみ、必要なら `127.0.0.1:15xxx:5432` を **dev 用** にオプション公開する（本番 NAS compose では公開しない）。

### 3.1 ER 概略

```text
users ─┬─< user_daily_spend
       ├─< prediction_snapshots (論理: var/ パスに user_id)
       └─< play_sessions (論理: var/play_mode に owner)

race_inference_cache (race_id + race_date UNIQUE)
auto_predict_runs (race_id + race_date + user_id UNIQUE)
```

### 3.2 テーブル定義

#### `users`

```sql
CREATE TABLE users (
  user_id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  email           TEXT NOT NULL UNIQUE,
  display_name    TEXT NOT NULL DEFAULT '',
  role            TEXT NOT NULL DEFAULT 'member'
                  CHECK (role IN ('admin', 'member')),
  status          TEXT NOT NULL DEFAULT 'pending'
                  CHECK (status IN ('pending', 'active', 'disabled')),
  kelly_bankroll_jpy      INTEGER NOT NULL DEFAULT 100000 CHECK (kelly_bankroll_jpy >= 1),
  max_bet_per_race_jpy    INTEGER NOT NULL DEFAULT 5000 CHECK (max_bet_per_race_jpy >= 100),
  max_bet_per_day_jpy     INTEGER NOT NULL DEFAULT 180000 CHECK (max_bet_per_day_jpy >= 100),
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  last_login_at   TIMESTAMPTZ
);

CREATE INDEX users_status_idx ON users (status) WHERE status = 'active';
CREATE INDEX users_pending_idx ON users (status, created_at) WHERE status = 'pending';
```

- **pending**: **初回 Google ログインで自動作成**。アプリ利用不可（`/pending` のみ）。admin 承認待ち
- **active**: 承認済み。全 PRO / PLAY 機能利用可
- **disabled**: 拒否・停止。ログイン不可。データは残置

#### `user_daily_spend`

```sql
CREATE TABLE user_daily_spend (
  user_id     UUID NOT NULL REFERENCES users(user_id),
  race_date   DATE NOT NULL,
  spent_jpy   INTEGER NOT NULL DEFAULT 0 CHECK (spent_jpy >= 0),
  PRIMARY KEY (user_id, race_date)
);
```

1 日上限チェック用。執行層で BET 確定時に加算（自動予測・手動予測共通）。

#### `race_inference_cache`

```sql
CREATE TABLE race_inference_cache (
  race_id           TEXT NOT NULL,
  race_date         DATE NOT NULL,
  data_version      TEXT NOT NULL,
  inference_json    JSONB NOT NULL,
  created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (race_id, race_date)
);
```

`inference_json` に含めるもの（設計）:

- `runners`: 勝率・オッズ・人気
- `candidate_tickets`: EV 計算済み候補（**recommended_bet_unit は含めない** — 執行時に Kelly で再計算）
- `entry_marks`, `mark_basis`
- `applied_minutes_before`, `computed_minutes_before`
- `realtime_ml_diagnostics` 等の監査

#### `auto_predict_runs`

```sql
CREATE TABLE auto_predict_runs (
  race_id       TEXT NOT NULL,
  race_date     DATE NOT NULL,
  user_id       UUID NOT NULL REFERENCES users(user_id),
  status        TEXT NOT NULL CHECK (status IN ('pending','running','success','skipped','failed')),
  skip_reason   TEXT,
  job_id        TEXT,
  triggered_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  finished_at   TIMESTAMPTZ,
  error_message TEXT,
  PRIMARY KEY (race_id, race_date, user_id)
);
```

#### `user_race_manual_lock`（手動優先）

```sql
CREATE TABLE user_race_manual_lock (
  user_id     UUID NOT NULL REFERENCES users(user_id),
  race_id     TEXT NOT NULL,
  race_date   DATE NOT NULL,
  locked_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (user_id, race_id, race_date)
);
```

手動 `POST /predict` 成功時に upsert。自動予測は存在すれば `skipped` + `skip_reason=manual_prediction_exists`。

---

## 4. 予測パイプライン

### 4.1 現状と分割点

現行 `_build_prediction_payload` は推論〜執行が一体。以下に分割する。

```text
build_race_inference_cache(detail, ...) -> RaceInferenceCache
apply_execution_for_user(cache, user_budget, daily_spent, params) -> PredictionResultPayload
```

### 4.2 執行層への予算注入

ユーザー予算は `PortfolioParams` の以下を **runtime overlay** 相当で上書きする。

| PortfolioParams フィールド | ソース                       |
| -------------------------- | ---------------------------- |
| `kelly_bankroll`           | `users.kelly_bankroll_jpy`   |
| `max_bet_per_race`         | `users.max_bet_per_race_jpy` |
| `max_bet_per_day`          | `users.max_bet_per_day_jpy`  |

券種戦略（`best_portfolio_config.toml`）は **全員共有**。per-user 化しない（本期）。

### 4.3 手動 predict API

```python
# POST /api/races/{race_id}/predict
# body: 既存 PredictRaceRequest（session_mode=pro 既定）
# pro_race_tactic: UI から指定可（自動以外）
```

処理:

1. auth → `user_id`
2. inference cache get or build
3. `apply_execution_for_user`
4. snapshot 保存 `var/predictions/{user_id}/{race_id}/{version}.json`
5. `user_race_manual_lock` upsert
6. `source=manual` を snapshot metadata に記録

### 4.4 自動 predict

固定パラメータ:

```python
AutoPredictParams(
    session_mode="pro",
    strategy_mode="long_horizon",
    pro_race_tactic=None,
    allow_fallback=True,  # 本番 VANGUARD_UI_PREDICTION_MODE 整合
)
```

処理（レース R、ユーザー U）:

1. `user_race_manual_lock` 存在 → skip
2. `auto_predict_runs` 成功済み → skip
3. inference cache get or build（レース内 1 回）
4. `apply_execution_for_user`
5. snapshot 保存、`source=auto`, `trigger=standard`
6. `auto_predict_runs` update success

---

## 5. 自動予測スケジューラ

### 5.1 起動（D17・確定）

FastAPI `lifespan` で **`asyncio.create_task` によるポーリングループ**を起動する。APScheduler 等の追加依存は **導入しない**。

```python
# config
auto_predict_enabled: bool = True
auto_predict_poll_seconds: int = 300  # 5分
auto_predict_minutes_before: int = 30
auto_predict_minutes_retry_until: int = 5  # 発走5分前までリトライ
```

**実装要点**:

- 起動時に 1 タスク、キャンセルは lifespan shutdown
- 例外はループ内で log して継続（プロセス落とさない）
- 単体テストは scheduler 関数を直接呼び、sleep は inject / mock

### 5.2 ポーリングアルゴリズム

```text
every poll:
  if not auto_predict_enabled: return
  today_races = list_races(date=today_jst)
  for race in today_races:
    minutes = compute_minutes_before_start(race)
    if not (retry_until < minutes <= minutes_before): continue
    if not odds_t6_ready(race): log + continue  # 次 poll でリトライ
    cache = ensure_inference_cache(race)
    for user in list_active_users():
      run_auto_predict_for_user(race, user, cache)
```

### 5.3 t6 就绪判定

`race_entries.odds_anomaly.snapshots.t6` のカバレッジが閾値以上（例: 出走頭数の 80%）で「就绪」とする。詳細閾値は実装時に定数化し `config` 化。

### 5.4 障害時

- 推論失敗: レース単位 `auto_predict_runs` を user 横断 `failed`、structlog error
- 執行失敗: user 単位 `failed`、他 user は継続
- API 再起動: `auto_predict_runs` + cache により冪等

---

## 6. ストレージレイアウト

### 6.1 PRO 予測スナップショット

```text
var/predictions/
  {user_id}/
    {race_id}/
      {prediction_version}.json
      adopted.json          # 任意: per-user 採用
```

- `user_id`: UUID 文字列
- 既存 `var/predictions/{race_id}/` は **移行しない**（読取専用アーカイブとして残置可）

### 6.2 PLAY セッション

```text
var/play_mode/
  {session_id}/
    session.json            # owner_user_id 追加
    predictions/...
```

`session.json` に `owner_user_id` を追加。API は auth user と一致を要求。

### 6.3 推論キャッシュ（ファイル fallback）

DB 障害時の fallback として optional:

```text
var/inference_cache/{race_date}/{race_id}.json
```

正本は DB テーブル `race_inference_cache`。

### 6.4 データ正本の設計原則（ベストプラクティス）

本プロジェクト（10 人以下・NAS Docker・自前分析あり）では **ハイブリッド配置** を正とする。

| データ種別               | 正本                               | user スコープ          | 理由                          |
| ------------------------ | ---------------------------------- | ---------------------- | ----------------------------- |
| ユーザー・予算・日次消費 | `app-db`                           | あり                   | 整合性・同時更新・認可        |
| 自動予測状態・手動 lock  | `app-db`                           | あり                   | 冪等・監査                    |
| 推論キャッシュ           | `app-db`                           | **なし**（レース共有） | ML 1 回の設計                 |
| 予測 JSON 本文           | `var/predictions/{user_id}/`       | あり                   | 大容量・手元確認・diff が容易 |
| PLAY 状態・予測          | `var/play_mode/` + `owner_user_id` | あり                   | 現行資産の延長                |

**原則**:

1. **正本は 1 か所** — アプリが書く場所を固定し、分析用コピーを別途「正本」としない
2. **構造化は DB、大きなドメイン JSON はファイル** — 全部 `app-db` 化は本期スコープ外（将来 §7.5 参照）
3. **分離は API 層で強制** — パス `{user_id}/` と auth middleware の両方

---

## 7. 分析・開発アクセス方針

### 7.1 課題

`app-db` を Docker 内部のみ公開すると、ホスト（WSL 開発機・分析スクリプト）から **psql / DBeaver で直接参照できない**。予測 JSON を全部 DB に載せた場合も同様である。

本節は **本番セキュリティを維持しつつ**、開発・分析を困らせないための方針を定める。

### 7.2 環境別アクセス

| 環境           | `app-db`                                       | 予測 JSON（`var/`） | 推奨手段                                      |
| -------------- | ---------------------------------------------- | ------------------- | --------------------------------------------- |
| **本番 NAS**   | ポート **非公開**（compose 内部のみ）          | `./var` bind mount  | API、`docker compose exec`、**export タスク** |
| **WSL 開発**   | `127.0.0.1:15433→5432`（**dev profile のみ**） | リポジトリ `./var`  | ファイル直接、psql、export                    |
| **競馬データ** | 既存 `DB_*`（JVStable・LAN）                   | —                   | 既存分析パイプライン                          |

本番で `app-db` を LAN 公開 **しない**。開発時の不便は **dev profile + export** で解消する。

### 7.3 Docker Compose: 本番と dev のポート差

`app-db` は **本番・開発とも常時起動** する。ポート公開だけを dev 用 compose オーバーライドで足す。

**`docker-compose.yml`（本番・共通）** — `app-db` に **ports なし**:

```yaml
app-db:
  image: postgres:18-alpine
  # ... volumes, healthcheck ...
  # ホスト ports 公開なし
```

**`docker-compose.dev.yml`（D18・確定・リポジトリに commit）**:

```yaml
services:
  app-db:
    ports:
      - "127.0.0.1:15433:5432"
```

**開発（WSL）**:

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d
psql "postgresql://vanguard_app:${VANGUARD_APP_DB_PASSWORD}@127.0.0.1:15433/vanguard_app"
```

**本番 NAS**:

```bash
docker compose up -d
docker compose exec app-db psql -U vanguard_app -d vanguard_app
```

### 7.4 分析の正規経路: export タスク

ホストから本番 DB に常時接続する運用は **推奨しない**。分析・レポートの正規経路は **読み取り専用 export** とする。

| タスク（案）                               | Phase | 出力                                                        |
| ------------------------------------------ | ----- | ----------------------------------------------------------- |
| `uv run task app:export-users`             | 2     | `work/exports/users_*.json`                                 |
| `uv run task app:export-auto-predict-runs` | 4     | `work/exports/auto_predict_*.csv`                           |
| `uv run task app:export-predictions`       | 3     | `work/exports/predictions_{user_id}_*.jsonl`（`var/` 走査） |

実装: `scripts/export_app_data.py` — `VANGUARD_APP_DATABASE_URL` または `var/` を読み、**書込は export 先のみ**。本番実行は NAS 上 `docker compose exec api uv run ...` でも可。

**ベストプラクティス**: 分析 notebook / SQL は **export 済みファイル** または **dev 環境の DB** を入力とし、本番 `app-db` への ad hoc 書込みを禁止する。

### 7.5 将来: 予測 JSON の DB 化（本期外）

次の条件が揃った場合のみ、§6.4 のハイブリッドから移行を検討する。

- ユーザー数・レース数がファイル運用の限界に近づいた
- NAS レプリケーション / 単一 dump バックアップが必須になった
- ファイルと DB の不整合が実害化した

移行手順（参考）:

1. `prediction_snapshots` メタテーブル（`user_id`, `race_id`, `version`, `source`, `created_at`）を `app-db` に追加
2. export タスクを **先に** 実装し、分析経路を export 正本に固定
3. JSON 本文を JSONB へ段階移行、または path カラムで `var/` 併存
4. dev profile（§7.3）は維持

### 7.6 バックアップ（2 系統）

| 対象                               | 方法                                                             | 頻度目安                      |
| ---------------------------------- | ---------------------------------------------------------------- | ----------------------------- |
| `app-db`                           | `pg_dump`（NAS cron / `docker compose exec app-db pg_dump ...`） | 日次                          |
| `var/predictions`, `var/play_mode` | `./var` ディレクトリの snapshot / rsync                          | 日次（DB と同タイミング推奨） |
| JVStable                           | 既存 JVStable 運用（Vanguard 管外）                              | —                             |

リストア検証は **dev profile 上の app-db** で四半期 1 回を推奨する。

---

## 8. API 変更

### 8.1 新規エンドポイント

| メソッド | パス                                 | role     | 説明                                               |
| -------- | ------------------------------------ | -------- | -------------------------------------------------- |
| `GET`    | `/api/me`                            | pending+ | 自分の profile + status + 予算（pending も可）     |
| `GET`    | `/api/admin/users`                   | admin    | 一覧（`?status=pending` フィルタ）                 |
| `POST`   | `/api/admin/users/{user_id}/approve` | admin    | **承認** — body: 初期予算 3 項目, `role`（任意）   |
| `POST`   | `/api/admin/users/{user_id}/reject`  | admin    | **拒否** — `status=disabled`                       |
| `PATCH`  | `/api/admin/users/{user_id}`         | admin    | `display_name` 修正、`disabled` 化（**予算不可**） |
| `POST`   | `/api/internal/auth/upsert-on-login` | internal | 初回 pending 作成 / ログイン更新（Next のみ）      |

### 8.2 既存エンドポイント変更

| パス                                    | 変更                                                       |
| --------------------------------------- | ---------------------------------------------------------- |
| `GET/POST /api/races/{id}/prediction/*` | user スコープ。path 変更なし、auth でフィルタ              |
| `POST /api/races/{id}/predict`          | auth 必須、manual lock                                     |
| `GET/POST /api/portfolio/*`             | **auth user 自身** の予算のみ（admin も他人分は不可・D10） |
| `POST /api/play/sessions`               | `owner_user_id` = auth user                                |
| `GET /api/play/sessions/{id}/*`         | owner チェック                                             |

### 8.3 認証・認可（エンドポイント別）

| パス                | 条件                                    |
| ------------------- | --------------------------------------- |
| `/api/monitoring/*` | **`active` + `role=admin` のみ**（D15） |
| `/health`           | 内部ヘルス（認証なし）                  |

### 8.4 エラーコード追加

| code                   | HTTP | 意味                                |
| ---------------------- | ---- | ----------------------------------- |
| `AUTH_REQUIRED`        | 401  | 未認証                              |
| `AUTH_INVALID`         | 401  | 署名不正                            |
| `USER_NOT_PROVISIONED` | 403  | 未使用（初回は pending 作成のため） |
| `USER_PENDING`         | 403  | 承認待ち（業務 API）                |
| `USER_DISABLED`        | 403  | 無効化                              |
| `ADMIN_REQUIRED`       | 403  | admin 専用リソース（monitoring 等） |
| `FORBIDDEN_RESOURCE`   | 403  | 他人の PLAY 等                      |

---

## 9. フロントエンド

### 9.1 新規画面

| パス               | 説明                                                   |
| ------------------ | ------------------------------------------------------ |
| `/login`           | Google ログインボタン                                  |
| `/pending`         | **承認待ち**（pending ユーザー専用）                   |
| `/auth/error`      | OAuth / disabled エラー                                |
| `/pro/admin/users` | ユーザー管理（admin）— pending キュー + 承認ダイアログ |

### 9.2 変更

| コンポーネント              | 変更                                                               |
| --------------------------- | ------------------------------------------------------------------ |
| `v2-layout-shell.tsx`       | ログイン user 表示、ログアウト                                     |
| `v2-portfolio-settings.tsx` | `GET /api/me` + self mutation（global budget API から分離）        |
| `v2-nav.tsx`                | admin リンク（role=admin）。**monitoring リンクは載せない**（D15） |
| 予測履歴 UI                 | user スコープ（API が自動フィルタ）                                |
| 自動予測ラベル              | `source=auto` → 「自動 · 標準」                                    |

### 9.3 middleware matcher

```typescript
export const config = {
  matcher: [
    "/pro/:path*",
    "/play/:path*",
    "/dev/:path*",
    "/monitoring",
    "/legacy/monitoring",
    "/legacy/monitoring/:path*",
    "/api/:path*",
    // /login, /auth, /pending, static 除外
  ],
};
```

`/dev/:path*`: `VANGUARD_DEV_UI_ENABLED=1` かつ `role=admin` のみ。

`/monitoring`・`/legacy/monitoring`: `role=admin` かつ `status=active` のみ。member は 403。

---

## 10. 管理者運用

### 10.1 ユーザー onboarding（パターン B）

```text
1. 利用者: Google で初回ログイン
   → users 行が pending で自動作成
   → /pending「管理者の承認待ち」

2. admin: /pro/admin/users の pending 一覧を確認
   → 承認（初期予算 3 項目 + role を入力）
   → status=active

3. 利用者: 再ログインまたは /pending から更新
   → /pro 利用開始
   → 以降予算は /pro/settings で本人のみ変更
```

**拒否**: admin が reject → `disabled`。同一 email の再ログインは 403。

### 10.2 bootstrap admin（D16・確定）

| 項目         | 内容                                                                 |
| ------------ | -------------------------------------------------------------------- |
| 環境変数     | `VANGUARD_BOOTSTRAP_ADMIN_EMAIL`（`.env`。Git にコミットしない実値） |
| タイミング   | migration / `init.sql` 後段、または Alembic seed                     |
| 条件         | `role='admin'` のユーザーが **0 名**のときのみ INSERT                |
| 属性         | `status=active`, `role=admin`, 予算は §2.3.1 テンプレ                |
| 初回ログイン | 該当 Google アカウントで OAuth → upsert は既存行を更新               |

手動 SQL は不要。NAS 初回 deploy 前に `.env` に bootstrap email を設定する。

### 10.3 ユーザー停止

1. `status=disabled`
2. 既存セッションは次 API 呼び出しで 403（JWT 再 lookup）

### 10.4 CF Access 削除（Phase 5 — **2026-05-29 完了**）

1. 全 active user で Google ログイン確認 — **完了**
2. Cloudflare One → Access → Application 削除 — **完了**
3. 未認証で `https://keiba-lab.com` → `/login` リダイレクト、未認証 `/api/*` → **401** — **完了**

証跡: [`multi_user_auto_predict_phase5_cutover_20260529.md`](../../../analysis/evidence/multi_user_auto_predict_phase5_cutover_20260529.md) · 手順正本: [`operations-guide.md`](../../../guide/operations-guide.md) §5.9

---

## 11. 移行・互換

### 11.1 既存グローバル予測

- パス `var/predictions/{race_id}/` は **読取専用**で残置
- 新規書込は `{user_id}/` 配下のみ
- UI は auth user のスナップショットのみ表示（旧データは admin が参照する場合のみ）

### 11.2 runtime override (`active_overrides.toml`)

- 本期: **廃止方向** — per-user DB が正本
- 移行: 既存 override 値を **admin user** に取り込み後、ファイルは無視

### 11.3 テスト

| 種別        | 内容                                                                    |
| ----------- | ----------------------------------------------------------------------- |
| unit        | auth middleware, HMAC, execution split, scheduler idempotency           |
| unit        | manual lock skip                                                        |
| integration | OAuth mock + predict per-user                                           |
| smoke       | 本番 Google login → predict → settings                                  |
| ops         | `app:verify-app-db`（Gate 0）· `app:smoke-multi-user-cutover`（Gate 5） |

---

## 12. セキュリティ

| 項目            | 対策                                                                                |
| --------------- | ----------------------------------------------------------------------------------- |
| API 直叩き      | 127.0.0.1 bind                                                                      |
| ヘッダ偽造      | HMAC + secret ローテ手順                                                            |
| CSRF            | SameSite cookie + OAuth state                                                       |
| 秘密情報        | `.env` のみ。`GOOGLE_CLIENT_SECRET`, `AUTH_SECRET`, `VANGUARD_INTERNAL_AUTH_SECRET` |
| LAN 直アクセス  | 非公開（compose 維持）                                                              |
| `app-db` ポート | 本番非公開。dev は `docker-compose.dev.yml` で `127.0.0.1:15433` のみ（§7.3）       |
| 本番 DB 分析    | export タスク正本。ad hoc 書込禁止（§7.4）                                          |
| monitoring      | **admin のみ**（§2.7）                                                              |

---

## 13. 設定一覧（追加分）

```bash
# .env.example 追記案

# --- アプリ DB（docker compose app-db） ---
VANGUARD_APP_DB_USER=vanguard_app
VANGUARD_APP_DB_PASSWORD=change-me
# compose 内 api から: postgresql://vanguard_app:pass@app-db:5432/vanguard_app
VANGUARD_APP_DATABASE_URL=postgresql://vanguard_app:change-me@app-db:5432/vanguard_app

# --- 内部認証（Next プロキシ ↔ FastAPI） ---
VANGUARD_INTERNAL_AUTH_SECRET=change-me-long-random

# --- 自動予測 ---
VANGUARD_AUTO_PREDICT_ENABLED=1
VANGUARD_AUTO_PREDICT_POLL_SECONDS=300
VANGUARD_AUTO_PREDICT_MINUTES_BEFORE=30
VANGUARD_AUTO_PREDICT_MINUTES_RETRY_UNTIL=5
VANGUARD_AUTO_PREDICT_T6_COVERAGE_RATIO=0.8

# --- ユーザー既定予算（pending 自動作成時。承認時に admin が上書き可） ---
VANGUARD_USER_BUDGET_DEFAULT_KELLY_BANKROLL_JPY=857000
VANGUARD_USER_BUDGET_DEFAULT_MAX_BET_PER_RACE_JPY=5000
VANGUARD_USER_BUDGET_DEFAULT_MAX_BET_PER_DAY_JPY=180000

# --- bootstrap admin（初回 deploy。admin 0 名のときのみ seed） ---
VANGUARD_BOOTSTRAP_ADMIN_EMAIL=admin@example.com

# --- frontend (Auth.js) ---
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
AUTH_SECRET=
AUTH_URL=https://keiba-lab.com
```

---

## 14. 確定事項

### 14.1 一覧（2026-05-28 確定）

| ID  | 論点                             | 決定                                                                               |
| --- | -------------------------------- | ---------------------------------------------------------------------------------- |
| O1  | admin が他人の予算を編集できるか | **不可**。**承認時**に初期値のみ。以降は self のみ                                 |
| O2  | `vanguard_app` DB のホスト       | **`docker-compose` の `app-db` 新設**（JVStable とは別）                           |
| O3  | Dev UI アクセス                  | **`role=admin` のみ**（+ `VANGUARD_DEV_UI_ENABLED=1`）                             |
| O4  | `/monitoring`                    | **`role=admin` のみ**（フロント + `/api/monitoring/*`）                            |
| O5  | 初回 admin seed                  | **migration / seed** + `VANGUARD_BOOTSTRAP_ADMIN_EMAIL`。admin 未存在時のみ（D16） |
| O6  | スケジューラ実装                 | **`asyncio` ポーリング**（`lifespan`）。APScheduler **不採用**（D17）              |
| O7  | WSL dev の app-db ポート         | **`docker-compose.dev.yml`** で `127.0.0.1:15433:5432`（D18）                      |
| O8  | ストレージ配置                   | **ハイブリッド**（§6.4）                                                           |
| O9  | 分析・開発 DB アクセス           | **dev override + export タスク**（§7）                                             |
| O10 | プロビジョニング                 | **パターン B**: 初回ログイン `pending` → admin 承認で `active`                     |

**未決事項なし**（本期スコープ）。

---

## 15. 改訂履歴

| 日付       | 版          | 内容                                                                                    |
| ---------- | ----------- | --------------------------------------------------------------------------------------- |
| 2026-05-28 | Draft       | 初版起票                                                                                |
| 2026-05-28 | Draft rev.1 | D10–D12・§3.0 app-db compose                                                            |
| 2026-05-28 | Draft rev.2 | §6.4 データ正本・§7 分析・開発アクセス・export 方針                                     |
| 2026-05-28 | Draft rev.3 | **パターン B** — pending 自動作成・admin 承認（§2.2–§2.3, §8, §10）                     |
| 2026-05-28 | Draft rev.4 | **D15** — `/monitoring` admin 専用（§2.7, §8.3）                                        |
| 2026-05-28 | Draft rev.5 | **O5–O7 確定** — bootstrap email・asyncio scheduler・dev compose ポート（§14 未決なし） |
