# Vanguard

**競馬予測・投票判断支援システム**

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

- [uv](https://github.com/astral-sh/uv) がインストールされていること
- フルスタック開発・本番相当の起動には Docker / Docker Compose が必要である
- 競馬 DB（`DB_*`）と Google OAuth（`GOOGLE_CLIENT_*` · `AUTH_*`）などは **`.env`** に設定する（`.env.example` をコピーして編集。コミットしない）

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

| サービス             | 既定 URL / ポート                                |
| -------------------- | ------------------------------------------------ |
| フロント             | [`http://localhost:3000`](http://localhost:3000) |
| API                  | [`http://127.0.0.1:8000`](http://127.0.0.1:8000) |
| app-db（ホストから） | `127.0.0.1:15433`                                |

Google Console に `http://localhost:3000/api/auth/callback/google` を登録すること。詳細は [`docker-compose.dev.yml`](docker-compose.dev.yml) と [`docs/guide/operations-guide.md`](docs/guide/operations-guide.md) を参照すること。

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
