# Vanguard

同一 LAN 上の PostgreSQL に格納された競馬データ（JV-Data 由来）を入力とし、**機械学習による定量予測**と**馬券購入戦略の最適化**を行う **馬券戦略最適化システム**である。バックエンドは FastAPI、フロントエンドは Next.js による Web UI を提供する。本番想定の実行は Docker Compose を正とする。

## 主な機能

- レース・出走馬の取得、特徴量生成、予測 API（リアルタイム ML およびパイプライン予測の切替）
- ポートフォリオ型の購入戦略、週次パイプライン・メタモデル・バックテスト用スクリプト群
- 分析タスクは `taskipy` で統一（`pyproject.toml` の `[tool.taskipy.tasks]` を参照）

## 技術スタック

| 区分           | 技術                                                                        |
| -------------- | --------------------------------------------------------------------------- |
| 言語           | Python 3.13                                                                 |
| パッケージ管理 | uv                                                                          |
| API            | FastAPI / Uvicorn                                                           |
| UI             | Next.js（`frontend/`）                                                      |
| DB             | PostgreSQL（リモート接続）                                                  |
| ML             | LightGBM / CatBoost / XGBoost 等（`pyproject.toml` の dependencies を参照） |

## 前提

- [uv](https://github.com/astral-sh/uv) がインストールされていること
- 分析・API 実行時は PostgreSQL への接続情報が必要である（機密は **`.env`** に置き、コミットしないこと）

## セットアップ（開発）

```bash
git clone <このリポジトリ>
cd vanguard
uv sync
```

接続情報などは `.env` に設定する（テンプレートがあればそれに従う）。

### API のローカル起動（ホットリロード）

```bash
uv run task dev
```

### 品質ゲート（Lint / Format / 型 / テスト + Web + Docs）

```bash
uv run task quality
```

### Docker Compose（API + フロント等）

```bash
docker compose up --build
```

ポートやボリュームは `docker-compose.yml` および `.env` を参照すること。

## ドキュメント

正本の索引と読了順は **`docs/README.md`** に集約している。特に次を参照すること。

- **入門カタログ（独立文書）:** [`docs/overview/README.md`](docs/overview/README.md)
- 直近作業: [`docs/guide/execution-backlog.md`](docs/guide/execution-backlog.md)
- 運用: [`docs/guide/operations-guide.md`](docs/guide/operations-guide.md)
- 外部 LLM レビュー zip: [`docs/guide/external-review-package-guide.md`](docs/guide/external-review-package-guide.md)
- 設計: [`docs/spec/system-design.md`](docs/spec/system-design.md)、[`docs/spec/api-and-data-contract.md`](docs/spec/api-and-data-contract.md)

## コマンド実行の約束

- Python は **`uv run`** 経由で実行する（`python` 直叩きはプロジェクト規約で禁止）
- 定型タスクは **`uv run task <name>`** を用いる
