# Vanguard

**競馬予測・投票判断支援システム**

## 要点

- **この文書の目的**: 何をするシステムか、どう立ち上げるか、環境の版をどう更新するかをまとめる。
- **読者が取る判断**: 初回は「セットアップ」、既存環境は「環境のアップデート」を実行する。
- **いま関係あること**: Python は 3.13 系、Node.js は 22 系を正とする。フロントの依存一覧（`package-lock.json`）は **Node 22 / npm 10 系**で作り直すこと。新しい Node で作ると Docker の `npm ci` が失敗する。`main` への push は本番 NAS へ届く。clone 直後は学習済みモデルが無い。

同一 LAN 上の PostgreSQL に格納された競馬データ（JV-Data 由来）をもとに、**機械学習による競馬予測**と**馬券購入の判断支援**（買うか・見送るか・券種・金額）を一体で行う。馬券の自動購入や JV-Data の取り込みは行わない。

バックエンドは FastAPI、フロントエンドは Next.js の Web UI を提供する。本番想定の実行は Docker Compose を正とする。

## 主な機能

| 領域             | 内容                                                                                                                |
| ---------------- | ------------------------------------------------------------------------------------------------------------------- |
| **レース閲覧**   | 開催日・レース一覧・出馬表・オッズ表示（`GET /api/races/*`）                                                        |
| **予測**         | レース単位の勝率推定。既定は **リアルタイム推論**（`artifacts/models/`）、未配置時は週次成果物 CSV へフォールバック |
| **投票判断**     | Stage1 → Meta → Portfolio の段階処理。MILP・Kelly・戦術プリセットで **BET / NO_BET** と買い目・金額を提案           |
| **設定変更**     | PRO 向けパラメータの **プレビュー → 確定**（mutation preview / commit）                                             |
| **認証・利用者** | Google OAuth（NextAuth）。利用者・承認状態は compose 内 **app-db**（`vanguard_app`）で管理                          |
| **週次・分析**   | 週次監視・バックテスト・特徴量探索などは `uv run task analysis:*` / `scripts/` で実行                               |

Web UI の本番経路は **PRO 単一**（`/` 根）。開発用画面は `VANGUARD_DEV_UI_ENABLED=1` 時のみ `/dev/*` が有効。

## 処理の流れ（概要）

```text
[JV-Data 等] →（別システムが取り込み）→ [競馬 PostgreSQL] ← DB_* で参照
                                              ↓
[Web UI] ←→ [FastAPI] → 特徴量 → Stage1 → Meta → Portfolio → 買い目提案
                ↑
         [app-db: ユーザー・履歴]
```

詳細は [`docs/overview/04-pipeline-end-to-end.md`](docs/overview/04-pipeline-end-to-end.md) と [`docs/spec/system-design.md`](docs/spec/system-design.md) を参照すること。

## 技術スタック

| 区分           | 技術                                                                            |
| -------------- | ------------------------------------------------------------------------------- |
| 言語           | Python 3.13                                                                     |
| パッケージ管理 | uv                                                                              |
| API            | FastAPI / Uvicorn / structlog / pydantic                                        |
| UI             | Next.js 16 · React 19 · NextAuth · shadcn/ui · TanStack Table                   |
| DB             | 競馬データ用 PostgreSQL（リモート）· アプリ用 PostgreSQL 18（compose `app-db`） |
| ML             | LightGBM / CatBoost / XGBoost / scikit-learn / PyTorch 等                       |
| コンテナ       | Docker Compose（api · frontend · app-db · log-collector · cloudflared）         |

## リポジトリ構成

| パス            | 役割                                                                 |
| --------------- | -------------------------------------------------------------------- |
| `src/vanguard/` | Python 本体（API・予測・最適化・分析）                               |
| `frontend/`     | Next.js Web UI                                                       |
| `configs/`      | バックテスト・ポートフォリオ等の TOML 正本                           |
| `scripts/`      | 週次・検証・エクスポート用スクリプト                                 |
| `tests/`        | ユニット / 結合テスト                                                |
| `docs/`         | 設計・運用・入門カタログ（索引: [`docs/README.md`](docs/README.md)） |
| `artifacts/`    | 学習済みモデル・週次監視 JSON 等（多くは `.gitignore`）              |
| `var/`          | 予測スナップショット・mutation プレビュー等の実行時書き込み          |

## 前提

- [uv](https://github.com/astral-sh/uv) がインストールされていること（プロジェクト用 Python は uv が 3.13 を管理する）
- ローカルで Frontend / Docs の品質チェックを回す場合は **Node.js 22 系**と npm があること
- **フロントの依存を追加・更新するとき**も Node 22 系を使うこと（Docker の `npm ci` と揃えるため。詳細は [環境のアップデート](#環境のアップデート)）
- フルスタック開発・本番相当の起動には Docker / Docker Compose が必要である
- **`.env`** に接続情報・認証を書く（`.env.example` をコピー。コミットしない）。最低限の項目は [初回に埋める `.env`](#初回に埋める-env) を参照すること
- ツールやライブラリの版を上げる手順は [環境のアップデート](#環境のアップデート) を参照すること
- 起動後にハマりやすい点は [注意（初回・デプロイ）](#注意初回デプロイ) を参照すること

## セットアップ（開発）

```bash
git clone <このリポジトリ>
cd vanguard
uv sync
cp -n .env.example .env   # 接続情報・認証を実値に差し替える
```

フロントエンドやドキュメントの品質チェックを行う場合は、あわせて `npm ci` を実行する。

```bash
npm ci
npm ci --prefix frontend
```

### 初回に埋める `.env`

コメント付きの全項目は [`.env.example`](.env.example) が正本である。開発起動前に、少なくとも次を実値へ差し替える。

| 目的                          | 主な変数                                                                                     |
| ----------------------------- | -------------------------------------------------------------------------------------------- |
| 競馬データ用 PostgreSQL       | `DB_*` または `DATABASE_URL` / `VANGUARD_DATABASE_URL`                                       |
| アプリ用 DB（compose app-db） | `VANGUARD_APP_DB_*` · `VANGUARD_APP_DATABASE_URL`（パスワードを `change-me` のままにしない） |
| API ↔ フロント内部認証        | `VANGUARD_INTERNAL_AUTH_SECRET`（十分な長さの乱数）                                          |
| Google ログイン（Web UI）     | `GOOGLE_CLIENT_ID` · `GOOGLE_CLIENT_SECRET` · `AUTH_SECRET` · `AUTH_URL`                     |
| ホストとコンテナの権限揃え    | `VANGUARD_HOST_UID` / `VANGUARD_HOST_GID`（WSL では `id -u` / `id -g`）                      |

ローカル Docker では `docker-compose.dev.yml` が `AUTH_URL` 等を `http://localhost:3000` 向けに上書きする。Google Console には `http://localhost:3000/api/auth/callback/google` を登録すること。

`VANGUARD_AUTH_BYPASS=1` は開発専用である。本番では使わない。

### API のみ（ホットリロード）

競馬 DB へ到達できる `.env` が必要である。

```bash
uv run task dev
```

既定で `http://127.0.0.1:8000`（`/health` · `/docs` は `VANGUARD_API_DOCS_ENABLED=1` 時）。

### Web UI 込み（Docker Compose · WSL 開発向け）

`docker-compose.dev.yml` で app-db のポート公開・OAuth を localhost に揃える。

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build
```

起動後、アプリ用 DB の接続とマイグレーションを確認する。

```bash
uv run task app:verify-app-db
```

| サービス             | 既定 URL / ポート                                |
| -------------------- | ------------------------------------------------ |
| フロント             | [`http://localhost:3000`](http://localhost:3000) |
| API                  | [`http://127.0.0.1:8000`](http://127.0.0.1:8000) |
| app-db（ホストから） | `127.0.0.1:15433`                                |

詳細は [`docker-compose.dev.yml`](docker-compose.dev.yml) と [`docs/guide/operations-guide.md`](docs/guide/operations-guide.md) を参照すること。

### 注意（初回・デプロイ）

**学習済みモデルは clone に含まれない。** `*.joblib` などは `.gitignore` 対象である。リアルタイム予測を使うには、別途用意した成果物を `artifacts/models/`（環境変数 `VANGUARD_MODELS_DIR`）へ置く。置くファイルと手順は [`operations-guide.md`](docs/guide/operations-guide.md) のリアルタイム推論節（`VANGUARD_MODELS_DIR`）を参照すること。未配置時は週次成果物 CSV へのフォールバックになりうる。

**`main` ブランチへの push は本番 NAS へ自動デプロイされる。** CI 成功後に CD が走る。検証だけの変更を `main` に直接載せないこと。リスクと最低限の確認は [`execution-backlog.md`](docs/guide/execution-backlog.md) の「開発スピード優先の本番デプロイ」を参照すること。

### 品質ゲート

```bash
uv run task quality
```

Python（lint / format / 型 / テスト）に加え、Frontend · Docs · HTML を連続実行する。

### よく使う task

| task                             | 用途                                         |
| -------------------------------- | -------------------------------------------- |
| `uv run task dev`                | API ローカル起動                             |
| `uv run task quality`            | 品質ゲート一式                               |
| `uv run task test`               | pytest                                       |
| `uv run task api:export-openapi` | OpenAPI スキーマ出力（`artifacts/openapi/`） |
| `uv run task app:verify-app-db`  | app-db 接続・マイグレーション検証            |
| `uv run task review:package`     | 外部 LLM レビュー用 zip 生成                 |

分析・週次系は `uv run task analysis:*`（定義は `pyproject.toml` の `[tool.taskipy.tasks]`）。

## 環境のアップデート

ツール本体やライブラリの版を上げるときの手順である。つまり「いま動いている開発環境を、リポジトリが想定する版に揃える」作業である。

ホストのシステム Python や Node が新しくても、**このリポジトリの正本は下表**である。勝手にメジャー版だけ上げないこと。

### 版の正本（どこを見るか）

次の表が「どのファイルが真実か」を示す。

| 対象                       | いまの想定 | 正本の場所                                                                         |
| -------------------------- | ---------- | ---------------------------------------------------------------------------------- |
| Python                     | 3.13 系    | `.python-version` · `pyproject.toml` の `requires-python` · `Dockerfile.api` · CI  |
| Python ライブラリ          | lock 固定  | `uv.lock`（宣言は `pyproject.toml`）                                               |
| Node.js                    | 22 系      | `frontend/Dockerfile`（`node:22-alpine` · npm 10 系）· CI（`node-version: "22"`）  |
| ルート npm（Docs / HTML）  | lock 固定  | `package-lock.json`（宣言は `package.json`）                                       |
| フロント npm               | lock 固定  | `frontend/package-lock.json`（宣言は `frontend/package.json`）。**Node 22 で更新** |
| パッケージ管理ツール（uv） | 最新推奨   | ホストに入れる。Docker API イメージは `ghcr.io/astral-sh/uv:latest` を参照         |

### 1. uv 本体を更新する

Python の仮想環境や依存解決に使う **uv** を最新にする。

```bash
uv self update
uv --version
```

インストール方法が `curl` 以外（Homebrew 等）の場合は、その経路で更新する。更新後に一度 `uv sync` を実行し、プロジェクト用 Python と依存が揃うことを確認する。

### 2. プロジェクト用 Python を揃える / パッチ更新する

このリポジトリは **Python 3.13 のみ**を許す（`requires-python = ">=3.13,<3.14"`）。ホストの `python3` が 3.14 でも問題ない。**uv が `.python-version` に従って 3.13 を選ぶ**ためである。

```bash
# 利用可能な 3.13 を入れる（未導入時）
uv python install 3.13

# リポジトリの指定どおりに依存を入れ直す
uv sync

# 実際に使う版を確認する（3.13.x であること）
uv run python --version
```

**3.13 のパッチ版だけ**上げたい場合も、上記の `uv python install 3.13` と `uv sync` で足りることが多い。

#### Python のマイナー / メジャーを上げるとき（例: 3.13 → 3.14）

仕様変更になる。次を **同じ PR で**揃えること。

1. `.python-version`
2. `pyproject.toml` の `requires-python` と ruff の `target-version`
3. `Dockerfile.api` の `FROM python:...`
4. `.github/workflows/ci.yml`（および関連 workflow）の `python-version`
5. `uv lock` → `uv sync` → `uv run task quality:backend`

CI・Docker・ローカルの版がずれると、片方だけ通る不具合の原因になる。

### 3. Python ライブラリを更新する

宣言は `pyproject.toml`、実際に入れる版は `uv.lock` が正本である。

```bash
# 変更を取り込んだあとの定番（lock どおりに揃える）
uv sync

# 依存をまとめて新しい互換版へ（lock を書き換え）
uv lock --upgrade
uv sync

# 特定パッケージだけ上げる
uv lock --upgrade-package fastapi
uv sync

# パッケージを追加 / 削除する（pip install は使わない）
uv add some-package
uv remove some-package
```

更新後は次を実行する。

```bash
uv run task audit    # 既知の脆弱性（pip-audit）
uv run task deps     # 未使用・欠落依存の点検（deptry）
uv run task quality:backend
```

`uv.lock` の変更はコミット対象である。Docker API イメージは `uv sync --frozen` のため、**lock を更新したらイメージの再ビルドが必要**である。

### 4. Node.js / npm を揃える

フロントと Docs 用の正は **Node.js 22 系**である（Dockerfile · CI）。Docker のフロントイメージは `node:22-alpine`（付属 npm は **10 系**）である。

ホストが 22 以外でも、**起動だけ**ならコンテナ内の 22 が使われる。ただし **依存一覧（lock）を書き換える作業**は、ホストも 22 系に揃えること。Node 25 + npm 11 などで作った lock は、Docker の `npm ci` で「lock が同期していない」と落ちることがある。

```bash
node --version   # v22.x であること（lock 更新時は必須）
npm --version    # Node 22 付属の npm（10 系）を想定

# ルート（Markdown / HTML の lint · format）
npm ci

# フロントエンド
npm ci --prefix frontend
```

日常の入れ直しは `npm install` ではなく **`npm ci`** を使う。lock と完全一致のインストールになるためである。

Node のメジャーを上げるとき（例: 22 → 24）は、次を同じ変更で揃える。

1. `frontend/Dockerfile` の `FROM node:...`
2. CI の `node-version`
3. 必要なら `package.json` / `frontend/package.json` の `engines`
4. 両 lock の再生成と `uv run task quality:frontend`（および Docs 系チェック）

### 5. npm ライブラリを更新する

ルートと `frontend/` で lock が分かれている。混ぜないこと。

**lock を書き換える前に**、`node --version` が **v22.x** であることを確認する。ホストが 22 以外なら、先に 22 へ切り替えるか、下の Docker 経由の手順を使う。

```bash
# 古くなっているパッケージを見る
npm outdated
npm outdated --prefix frontend

# package.json の範囲内で lock を更新する例（ルート · Node 22 上で）
npm update
# または lock を宣言に合わせて作り直す
rm -f package-lock.json && npm install

# フロント（Node 22 上で）
npm update --prefix frontend
# または
(cd frontend && rm -f package-lock.json && npm install)
```

ホストの Node が 22 以外でフロントの lock だけ直したい場合の例（Docker と同じ Node 22）:

```bash
docker run --rm -v "$PWD/frontend:/app" -w /app node:22-alpine \
  sh -c 'rm -rf node_modules && npm install'
```

特定パッケージだけ上げる例（これも **Node 22 上**で実行する）:

```bash
npm install prettier@latest --save-dev
npm install next@latest --prefix frontend
```

更新後:

```bash
npm ci
npm ci --prefix frontend
uv run task quality:frontend
uv run task docs:lint && uv run task docs:format:check
uv run task html:lint && uv run task html:format:check
```

フロントを変えたあとは、Docker でも依存が入ることを確認する。

```bash
docker build -f frontend/Dockerfile --target deps frontend
```

`package-lock.json` と `frontend/package-lock.json` はコミット対象である。

### 6. Docker イメージを更新する

依存やベースイメージを変えたあとは、キャッシュを疑って再ビルドする。

```bash
# 開発用（WSL）
docker compose -f docker-compose.yml -f docker-compose.dev.yml build --no-cache
docker compose -f docker-compose.yml -f docker-compose.dev.yml up

# 本番相当
docker compose build --no-cache
docker compose up -d
```

API は `Dockerfile.api`（Python 3.13 + uv）、フロントは `frontend/Dockerfile`（Node 22）である。ベースタグを変えたら、上記の「版の正本」表と CI も同時に直す。

### 7. 更新後の一括確認

版や依存を触ったら、影響範囲に応じて次を回す。

```bash
# いちばん広い確認（Python + Frontend + Docs + HTML）
uv run task quality

# 依存の健全性（Python）
uv run task audit
uv run task deps
```

PR 前は、加えて Frontend の build と API スキーマ同期（`uv run task api:export-openapi` → `npm --prefix frontend run types:generate:api`）も CI と揃えて確認すること。

## ドキュメント

正本の索引と読了順は [`docs/README.md`](docs/README.md) に集約している。

| 用途                  | 参照先                                                                                       |
| --------------------- | -------------------------------------------------------------------------------------------- |
| 入門（全体像）        | [`docs/overview/README.md`](docs/overview/README.md)                                         |
| 開発姿勢              | [`docs/guide/development-posture.md`](docs/guide/development-posture.md)                     |
| 直近作業              | [`docs/guide/execution-backlog.md`](docs/guide/execution-backlog.md)                         |
| 運用                  | [`docs/guide/operations-guide.md`](docs/guide/operations-guide.md)                           |
| Web UI 契約           | [`docs/spec/webui-guide.md`](docs/spec/webui-guide.md)                                       |
| API 契約              | [`docs/spec/api-and-data-contract.md`](docs/spec/api-and-data-contract.md)                   |
| 外部 LLM レビュー zip | [`docs/guide/external-review-package-guide.md`](docs/guide/external-review-package-guide.md) |

## コマンド実行の約束

- Python は **`uv run`** 経由で実行する（`python` 直叩きはプロジェクト規約で禁止）
- 定型タスクは **`uv run task <name>`** を用いる
- ログ出力は **structlog**（`print()` 禁止）
