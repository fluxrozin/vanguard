# Vanguard WebUI ガイド（技術選定・運用手順・CI/CD）

> 移行中注記: 本書の統合先は `docs/spec/webui-guide.md` である。最新の正本は統合先を参照すること。
> 旧参照読み替え: 本書内の `docs/analysis/*` および `docs/architecture/*` 参照は履歴表記である。現行正本は以下へ読み替えること。
>
> - `docs/analysis/next-actions.md` -> `docs/guide/execution-backlog.md`
> - `docs/analysis/operations-guide.md` -> `docs/guide/operations-guide.md`
> - `docs/analysis/roadmap.md` -> `docs/guide/strategy-and-roadmap.md`
> - `docs/analysis/model-and-text-protocol.md` / `docs/analysis/feature-dictionary.md` -> `docs/spec/methodology-and-metrics.md`
> - `docs/architecture/system-design.md` -> `docs/spec/system-design.md`
> - `docs/architecture/api-contract.md` / `docs/architecture/data-platform-design.md` -> `docs/spec/api-and-data-contract.md`
> - `docs/architecture/betting-optimization-design.md` -> `docs/spec/optimization-design.md`
> - `docs/architecture/webui-guide.md` -> `docs/spec/webui-guide.md`

## Part 1: 技術選定

### §1. 概要と要件

本ドキュメントでは、vanguard の Web UI 技術スタックの選定過程と決定事項、および運用のための手順（起動・停止・状態確認・障害切り分け）を記録する。

#### 機能要件

1. **日付選択** — 開催日を指定してレース一覧を取得する
2. **レース選択** — 対象レースを選び出馬表を表示する
3. **出馬表表示** — 枠番・馬番・馬名・騎手・オッズ等をテーブル形式で表示する
4. **予測実行** — ML 予測基盤（Stage 1 + 第2段メタモデル連携）による予測を実行し、結果を表示する。LLM による補助分析は将来的に併用する
5. **馬券購入戦略表示** — 予測結果に基づく馬券購入戦略をカード形式で表示する

#### 非機能要件

- **UX 最優先** — ユーザー体験（応答速度・操作性・視覚デザイン）を最優先とすること
- **レスポンシブデザイン** — スマートフォン（競馬場での利用想定）および PC の両方に対応すること
- **バックエンドは Python** — 既存の分析モジュール（`src/vanguard/analysis/`）・DB 接続と統合すること
- **AI によるコード生成前提** — Cursor 等の AI がコード生成しやすいエコシステムであること
- **Docker 上で動作** — コンテナデプロイに対応すること

### §2. 候補フレームワーク比較

#### 評価基準

| 基準               | 説明                                                                       |
| ------------------ | -------------------------------------------------------------------------- |
| UX 品質            | コンポーネントの洗練度・アニメーション・アクセシビリティ                   |
| レスポンシブ       | スマホ（競馬場利用）/ PC 両対応のレイアウト制御の柔軟性                    |
| テーブル表示       | 出馬表のリッチなテーブル（枠番色分け・ソート・フィルタ・セル装飾）の対応力 |
| LLM ストリーミング | ストリーミング出力・リアルタイム表示の扱いやすさ                           |
| エコシステム       | コンポーネント数・AI コード生成の精度・コミュニティ規模                    |

#### 比較表

| 構成                                   | UX 品質 | レスポンシブ | テーブル | LLM ストリーミング | エコシステム | 総合  |
| -------------------------------------- | ------- | ------------ | -------- | ------------------ | ------------ | ----- |
| **Next.js + shadcn/ui + Tailwind CSS** | ◎       | ◎            | ◎        | ◎                  | ◎            | **◎** |
| **Nuxt + PrimeVue + Tailwind CSS**     | ○       | ◎            | ◎        | ○                  | ○            | ○     |
| **SvelteKit + Tailwind CSS**           | ○       | ◎            | ○        | ○                  | △            | ○     |

##### 参考: Python ベースフレームワーク

Python のみで完結するフレームワークも比較対象として検討した。UX の自由度に限界があるため、今回は採用を見送った。

| 構成      | UX 品質 | レスポンシブ | テーブル | LLM ストリーミング | エコシステム | 総合 |
| --------- | ------- | ------------ | -------- | ------------------ | ------------ | ---- |
| NiceGUI   | △       | ◎            | ◎        | ◎                  | △            | ○    |
| Streamlit | △       | ×            | ○        | ○                  | ○            | △    |
| Reflex    | ○       | ◎            | ○        | ○                  | △            | ○    |
| Gradio    | △       | △            | ×        | ◎                  | ○            | △    |

#### 各候補の評価詳細

##### Next.js（React）+ shadcn/ui + Tailwind CSS

- **利点**: shadcn/ui は Radix UI ベースでアクセシビリティが標準搭載されており、コンポーネントの洗練度が最も高い。TanStack Table との組み合わせにより、ソート・フィルタ・セル装飾など出馬表に必要な機能をすべて実現できる。Vercel AI SDK により LLM ストリーミングの実装が最も容易である。React / Next.js は AI の学習データ量が最大であり、Cursor によるコード生成精度が最も高い。App Router + Server Components によりパフォーマンスも優秀である
- **欠点**: フロントエンドとバックエンドが分離するため、開発・デプロイの構成が増える。Node.js ランタイムが必要である

##### Nuxt（Vue）+ PrimeVue + Tailwind CSS

- **利点**: PrimeVue の DataTable コンポーネントが非常に強力で、出馬表のリッチテーブル要件にそのまま適合する。Vue の Composition API は直感的で学習コストが低い。Nuxt はファイルベースルーティング等の開発体験が優れている
- **欠点**: React エコシステムと比較してコンポーネントの選択肢が少ない。AI の学習データ量が React より劣り、Cursor によるコード生成精度がやや低い。LLM ストリーミングに特化したライブラリが React ほど充実していない

##### SvelteKit + Tailwind CSS

- **利点**: バンドルサイズが最小で、競馬場のモバイル環境でのパフォーマンスが最も良い。Svelte のリアクティビティモデルは記述量が少なく簡潔である。SvelteKit はファイルベースルーティング・SSR・SPA モードを柔軟に選択できる
- **欠点**: エコシステムが最も小さく、リッチテーブルやフォームコンポーネント等のライブラリが限られる。AI の学習データ量が最も少なく、Cursor との相性がやや劣る

##### 参考: Python ベースフレームワーク

###### NiceGUI

- **利点**: Quasar Framework ベースでレスポンシブ設計が本格的。AG Grid 統合によるリッチテーブル表示。WebSocket 永続接続による LLM ストリーミングが自然に実装可能。Python のみで完結する
- **欠点**: コンポーネントのカスタマイズに限界があり、UX の洗練度でモダンフロントエンドに劣る。コミュニティが小さく、AI の学習データも少ない

###### Streamlit

- **利点**: 開発速度が最速。pandas DataFrame をそのまま表示可能。コミュニティが Python UI フレームワーク中最大規模である
- **欠点**: スクリプト再実行モデルのため状態管理が煩雑。レスポンシブ制御がほぼ不可能。ステップ型ワークフローの実装が困難である

###### Reflex（旧 Pynecone）

- **利点**: Python のみで React アプリを構築可能。Radix UI + Tailwind CSS によるモダンな UI が作れる
- **欠点**: ビルドステップ（Next.js コンパイル）が必要で Docker イメージが大きくなる。比較的新しく破壊的変更のリスクがある

###### Gradio

- **利点**: ML デモに特化し LLM 連携が最も簡単である
- **欠点**: 業務アプリ向けではない。テーブル表示が基本的。ウィザード型フローが不得意である

### §3. 決定事項とフォルダ構成

#### 決定事項

##### フロントエンド: Next.js + shadcn/ui + TanStack Table + Tailwind CSS

##### バックエンド API: FastAPI

以下の理由により上記構成を採用する。

###### 1. UX 品質の圧倒的優位性

shadcn/ui は Radix UI をベースとした高品質コンポーネントライブラリであり、以下の特徴を持つ。

- アクセシビリティ（WAI-ARIA）が標準搭載されている
- アニメーション（Framer Motion 連携）が洗練されている
- ダークモード対応が容易である
- コンポーネントのソースコードが自プロジェクトにコピーされるため、カスタマイズの自由度が最大である

Python ベースフレームワークでは、コンポーネントの見た目や挙動がフレームワークに強く制約されるが、shadcn/ui ではピクセル単位での調整が可能である。

```tsx
// 出馬表の枠番セルに色分けを適用する例
<TableCell
  className={cn(
    "text-center font-bold",
    waku === 1 && "bg-white text-black",
    waku === 2 && "bg-black text-white",
    waku === 3 && "bg-red-500 text-white",
    waku === 4 && "bg-blue-500 text-white",
    waku === 5 && "bg-yellow-400 text-black",
    waku === 6 && "bg-green-500 text-white",
    waku === 7 && "bg-orange-500 text-white",
    waku === 8 && "bg-pink-400 text-white",
  )}
>
  {waku}
</TableCell>
```

###### 2. テーブル表示の最高水準

TanStack Table + shadcn/ui DataTable の組み合わせにより、出馬表に求められる以下の機能がすべて実現可能である。

- カラムのソート・フィルタ
- 枠番の色分け（条件付きセルスタイリング）
- オッズの動的更新
- 行選択（予測対象馬の指定）
- 列の固定（横スクロール時に馬名を固定）
- レスポンシブ対応（モバイルでは重要度の低いカラムを非表示）

###### 3. LLM ストリーミングとの最適な相性

Vercel AI SDK（`ai` パッケージ）により、LLM のストリーミング出力を最も少ないコードで実装できる。
ただし、以下のコードは初期検討時の旧エンドポイント例であり、現行契約の正本は `docs/spec/api-and-data-contract.md` とする。

```tsx
// useChat フックによるストリーミング表示の例
import { useChat } from "ai/react";

export function PredictionPanel() {
  const { messages, isLoading } = useChat({
    api: "/api/predict",
  });

  return (
    <div className="space-y-4">
      {messages.map((m) => (
        <Card key={m.id}>
          <CardContent className="prose">
            <Markdown>{m.content}</Markdown>
          </CardContent>
        </Card>
      ))}
      {isLoading && <Skeleton className="h-24 w-full" />}
    </div>
  );
}
```

バックエンド側は FastAPI の `StreamingResponse` でトークンを逐次送信すれば良く、プロトコルの詳細を AI SDK が吸収する。

###### 4. AI コード生成との最高の相性

React / Next.js / shadcn/ui / Tailwind CSS はいずれも AI の学習データ量が最大級のライブラリである。Cursor によるコード生成において以下の利点がある。

- コンポーネント生成の精度が最も高い
- Tailwind CSS のユーティリティクラスはトークン効率が良く、AI が正確に生成しやすい
- shadcn/ui のパターン（`cn()` ユーティリティ、Radix プリミティブの組み合わせ）は AI が最も理解しているパターンである

###### 5. モバイル対応（競馬場利用）

Tailwind CSS のレスポンシブユーティリティにより、スマートフォンと PC で異なるレイアウトを簡潔に記述できる。

```tsx
// スマホ: 縦積み、PC: 横並び
<div className="flex flex-col md:flex-row gap-4">
  <div className="w-full md:w-1/3">
    <DateSelector />
  </div>
  <div className="w-full md:w-2/3">
    <RaceCardTable />
  </div>
</div>
```

また、Next.js の PWA 対応（`next-pwa`）により、ホーム画面への追加・オフラインキャッシュが実現可能であり、競馬場での利用体験を向上させることができる。

###### 6. バックエンド API（FastAPI）との統合

FastAPI は以下の点で本プロジェクトに最適である。

- **pydantic モデル共有**: レスポンスモデルを pydantic で定義し、自動的に OpenAPI スキーマを生成する。フロントエンドはこのスキーマから TypeScript の型定義を自動生成できる（`openapi-typescript` 等）
- **既存コードとの統合**: `src/vanguard/analysis/` の分析モジュール・`src/vanguard/db/` の DB 接続をそのまま API から呼び出せる
- **非同期処理**: `async/await` ネイティブサポートにより、LLM API 呼び出し・DB クエリの並列実行が容易である
- **WebSocket / SSE**: LLM ストリーミング用のエンドポイントを標準機能で実装できる

#### フォルダ構成

```
vanguard/
├── src/vanguard/                          # Python バックエンド
│   ├── __init__.py
│   ├── main.py                            # FastAPI エントリーポイント
│   ├── config.py                          # pydantic BaseSettings（既存）
│   ├── exceptions.py                      # カスタム例外（既存）
│   │
│   ├── api/                               # FastAPI ルート
│   │   ├── __init__.py
│   │   ├── routes/
│   │   │   ├── __init__.py
│   │   │   ├── races.py                   # レース関連エンドポイント
│   │   │   ├── predictions.py             # 予測実行エンドポイント（SSE）
│   │   │   └── strategies.py              # 馬券戦略エンドポイント
│   │   └── deps.py                        # 依存性注入（DB セッション等）
│   │
│   ├── services/                          # ビジネスロジック層
│   │   ├── __init__.py
│   │   ├── race_service.py                # レースデータ取得・加工
│   │   ├── prediction_service.py          # ML 予測実行と券種別戦略生成
│   │   └── strategy_service.py            # 馬券購入戦略の立案
│   │
│   ├── repositories/                      # データアクセス層
│   │   ├── __init__.py
│   │   ├── race_repository.py             # レース・出馬表の取得
│   │   ├── horse_repository.py            # 馬情報・過去成績の取得
│   │   └── result_repository.py           # レース結果・払戻の取得
│   │
│   ├── models/                            # ドメインモデル（pydantic）
│   │   ├── __init__.py
│   │   ├── race.py                        # Race, RaceCard, Entry 等
│   │   ├── horse.py                       # Horse, HorsePerformance 等
│   │   ├── prediction.py                  # PredictionResult, Confidence 等
│   │   └── strategy.py                    # BettingStrategy, Ticket 等
│   │
│   ├── analysis/                          # 分析モジュール（既存）
│   │   ├── __init__.py
│   │   ├── backtest.py
│   │   ├── data_loader.py
│   │   ├── edges.py
│   │   ├── ev_strategy.py
│   │   ├── features.py
│   │   └── model.py
│   │
│   ├── db/                                # DB 接続管理（既存）
│   │   ├── __init__.py
│   │   └── connection.py
│   │
│   └── llm/                               # LLM 連携
│       ├── __init__.py
│       ├── client.py                      # LLM API クライアント
│       └── prompts/                       # プロンプトテンプレート
│           ├── __init__.py
│           ├── race_analysis.py           # レース分析用プロンプト
│           └── strategy.py                # 馬券戦略用プロンプト
│
└── frontend/                              # Next.js フロントエンド
    ├── package.json
    ├── next.config.ts
    ├── tailwind.config.ts
    ├── tsconfig.json
    ├── components.json                    # shadcn/ui 設定
    │
    ├── app/                               # App Router
    │   ├── layout.tsx                     # ルートレイアウト
    │   ├── page.tsx                       # トップページ（日付選択）
    │   ├── races/
    │   │   └── [date]/
    │   │       └── page.tsx               # レース一覧
    │   └── race/
    │       └── [raceId]/
    │           └── page.tsx               # 出馬表・予測・戦略
    │
    ├── components/                        # UI コンポーネント
    │   ├── ui/                            # shadcn/ui ベースコンポーネント
    │   │   ├── button.tsx
    │   │   ├── card.tsx
    │   │   ├── table.tsx
    │   │   ├── skeleton.tsx
    │   │   └── ...
    │   ├── date-selector.tsx              # 日付選択
    │   ├── race-list.tsx                  # レース一覧カード
    │   ├── race-card-table.tsx            # 出馬表テーブル（TanStack Table）
    │   ├── prediction-panel.tsx           # 予測結果パネル（ストリーミング）
    │   └── strategy-summary.tsx           # 馬券戦略サマリーカード
    │
    └── lib/                               # ユーティリティ
        ├── api-client.ts                  # FastAPI との通信
        ├── utils.ts                       # cn() 等のヘルパー
        └── types.ts                       # OpenAPI スキーマから生成した型定義
```

##### レイヤー間の依存方向

```
frontend/ (Next.js)  ──HTTP/SSE──>  api/ (FastAPI)  ──>  services/  ──>  repositories/  ──>  db/
                                                     ──>  llm/
                                     models/（バックエンド全レイヤーが参照）
```

- **フロントエンドとバックエンドは HTTP / SSE で通信**する。WebSocket も必要に応じて利用可能である
- **FastAPI に依存するのは `api/` のみ**である。`services/` 以下はフレームワーク非依存であり、単体テストが容易である
- **フロントエンドの型定義は OpenAPI スキーマから自動生成**する。pydantic モデルの変更がフロントエンドの型に自動的に反映される
- **`analysis/`（既存）は `services/` から呼び出す**ことで、バックテスト・ML モデルの予測結果を API 経由でフロントエンドに提供する

---

## Part 2: 運用手順

本パートでは、vanguard の Web UI を運用するための手順（起動・停止・状態確認・障害切り分け）を定義する。  
標準運用は Docker Compose を前提とし、公開方式は `Web/API = Cloudflare Tunnel`、`SSH = 割当ポート公開` とする。ローカル開発起動は補助手順として扱う。

**対象範囲**

- API コンテナ（FastAPI）
- Frontend コンテナ（Next.js）
- `.env` を用いた環境変数管理

**前提条件**

- Docker と Docker Compose が利用可能であること
- プロジェクトルートが `/home/aoki/projects/vanguard` であること
- `.env` が作成済みであること（未作成の場合は本手順で作成する）

### §4. 初回セットアップ

#### 4-1. 環境変数ファイルを作成する

```bash
cp .env.example .env
```

最低限、以下を実環境に合わせて設定すること。

- `DB_HOST`
- `DB_PORT`
- `DB_NAME`
- `DB_USER`
- `DB_PASSWORD`
- `VANGUARD_UI_PORT`（API 内部公開ポート。DSM リバースプロキシの転送先として利用）
- `NEXT_PUBLIC_API_URL`（本番公開時は `https://keiba-lab.com/api`）

### §5. 起動手順

#### 5-1. コンテナをビルドして起動する

```bash
docker compose up -d --build
```

起動後の公開先は以下である。

- Frontend（内部確認用）: `http://127.0.0.1:3000`
- API（内部確認用）: `http://127.0.0.1:${VANGUARD_UI_PORT:-8000}`
- 利用者向け公開先: `https://keiba-lab.com/`（Frontend + API proxy 統合）

#### 5-2. ログを確認する

```bash
docker compose logs -f api frontend
```

確認ポイント:

- `api` が `uvicorn` 起動完了ログを出力していること
- `frontend` が Next.js の起動完了ログを出力していること
- エラー終了や再起動ループが発生していないこと

#### 5-3. API 応答を確認する

```bash
curl "http://127.0.0.1:${VANGUARD_UI_PORT:-8000}/api/races/dates"
```

JSON 配列が返れば API 到達性は正常である。

### §6. 停止・再起動手順

#### 6-1. 停止（コンテナのみ）

```bash
docker compose stop
```

#### 6-2. 停止（コンテナとネットワークを削除）

```bash
docker compose down
```

#### 6-3. 再起動

```bash
docker compose restart api frontend
```

### §7. 日次運用コマンド

#### 7-1. 稼働状態確認

```bash
docker compose ps
```

#### 7-2. 片系ログ確認

```bash
docker compose logs --tail=200 api
docker compose logs --tail=200 frontend
```

#### 7-3. イメージ更新を含む再展開

```bash
docker compose down
docker compose up -d --build
```

#### 7-4. 週次メタモデル・補正パイプライン（CLI と Web UI の境界）

Web UI は **当日の予測表示・戦略表示**が主である。**第2段メタモデルの週次再学習**、**補正係数推定**は **ホスト上の CLI**（`uv run task analysis:run-weekly-pipeline`）で実施する。**`mvp_weekly` 進捗の表示**は Web UI の `/monitoring` ページ（`GET /api/monitoring/weekly/progress`、`GET /api/monitoring/weekly/latest`）で行う。手順・閾値・shadow の扱いの正本は **`docs/analysis/operations-guide.md`**（Part 1 週次標準運用）である。**週次を含む「いま実行する作業の並び」**は **`docs/analysis/next-actions.md` の P1** を参照する。**予測モデルの現行構成（第1段/第2段/券種別校正）の正本は `docs/spec/system-design.md` §10.8.2** とする。

**週次パイプラインは CLI で実行する**。Web UI からの起動機能は 2026-03-28 に削除した。NAS 上の Docker コンテナは Web UI 配信・予測 API 専用であり、DB 接続を伴う重い分析処理を実行する環境ではないためである。`/monitoring` ページは**閲覧専用**（進捗表示 + 実行コマンドのコピー）に徹する。

運用者向けメモ:

- **shadow A/B**: `--shadow-config-path` を複数回指定可能
- **合議後の多週監査**: `run-weekly-shadow-batch` では **primary** に `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml`、**監査用 shadow** に旧主系 `meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml` を指定する（具体コマンドは `operations-guide.md` §4.1）
- primary が週次 `stop` でも **監査目的で shadow まで続けたい**場合のみ `--continue-on-primary-stop` を付与する（**本番の無人週次では付与しない**）
- **複数 ISO 週**の横断監査は `uv run task analysis:run-weekly-shadow-batch`（手順は `operations-guide.md` §4.1）
- `single_race_opt` 段階導入時は `run-weekly-pipeline` に `--single-race-selector-mode {greedy|milp}` を付与し、`mvp_weekly/<week>.json` の `single_race_opt_monitoring.selector_mode` を証跡として残す

### §8. 障害時の切り分け

#### 8-1. Frontend は開くがデータが出ない

確認順序:

1. `docker compose ps` で `api` が Up か確認する
2. `curl "http://127.0.0.1:${VANGUARD_UI_PORT:-8000}/api/races/dates"` で API 単体確認を行う
3. `docker compose logs --tail=200 api` で DB 接続エラーの有無を確認する
4. `.env` の DB 接続情報（`DB_HOST` など）を確認する

#### 8-2. Frontend が起動しない

確認順序:

1. `docker compose logs --tail=200 frontend` を確認する
2. `docker compose up -d --build frontend` で再ビルド起動する
3. `3000` 番ポートを他コンテナが占有していないか確認する

#### 8-3. API が起動しない

確認順序:

1. `docker compose logs --tail=200 api` を確認する
2. `.env` の必須項目（特に DB 関連）を確認する
3. `docker compose up -d --build api` で再ビルド起動する

#### 8-4. `/monitoring` など Next.js のページが 404 になる

HTML ページ（`/`, `/race/...`, `/monitoring`）は **frontend コンテナ（既定ポート 3000）** が配信する。API（8000）にはこれらのルートが存在しない。

確認順序:

1. **公開 URL の向き先**: Cloudflare Tunnel やリバースプロキシの **サービス URL が `http://127.0.0.1:3000`（frontend）** であること。`8000`（api のみ）に向けていると `/monitoring` は 404 になる。
2. **イメージの再ビルド**: ルート追加後は `docker compose up -d --build frontend` で frontend を再ビルドする。
3. **パスの誤り**: ページの URL は **`/monitoring`**（先頭に `/api` を付けない）。データ取得は `NEXT_PUBLIC_API_URL` 経由で `/api/...` に飛ぶが、ページ本体は Next のパスである。

#### 8-5. API サブドメイン（`api.keiba-lab.com`）と CORS

`NEXT_PUBLIC_API_URL=https://api.keiba-lab.com/api` のように **フロントと API でホストを分ける**場合は次を行う。

1. **Cloudflare Tunnel（公開ホスト名）**: Zero Trust の該当トンネルで **Public hostname** を追加する。
   - **Subdomain**: `api`、**Domain**: `keiba-lab.com`（結果として `api.keiba-lab.com`）
   - **Service**: `http://127.0.0.1:8000`（API コンテナがホストに公開しているポート）
   - Cloudflare DNS に **`api` の CNAME**（トンネル向け）が自動または手動で存在することを確認する。
2. **`.env`**: `VANGUARD_CORS_EXTRA_ORIGINS=https://keiba-lab.com` を設定する（フロントのオリジン）。複数ある場合はカンマ区切り。
3. **`docker compose up -d --build api`** で API を再読み込みする。

フロントを **`https://keiba-lab.com/api`** 経由だけにする場合は、トンネルは `keiba-lab.com` → 3000 のみでよく、`VANGUARD_CORS_EXTRA_ORIGINS` は不要である（ブラウザから API へのリクエストは同一オリジンになる）。

### §9. ローカル開発起動（補助手順）

Docker を使わずに検証する場合のみ実施する。

#### 9-1. API をローカル起動する

```bash
uv sync
uv run task dev
```

#### 9-2. Frontend をローカル起動する

別ターミナルで以下を実行する。

```bash
cd frontend
npm install
npm run dev
```

#### 9-3. 接続先設定

Frontend から API へ接続するため、`NEXT_PUBLIC_API_URL` は
`http://localhost:${VANGUARD_UI_PORT:-8000}/api`（本番では `https://api.keiba-lab.com/api`）を指すこと。

### §10. DSM リバースプロキシ設定（参考）

DSM の「ログインポータル」->「詳細」->「リバースプロキシ」で、以下 2 ルールを作成すること。  
本章は `Cloudflare Tunnel` を使わず NAS 直公開する場合の参考設定である。  
標準構成（§11）では本章の設定は必須ではない。

#### 10-1. Frontend 用ルール（`keiba-lab.com`）

- ソース:
  - プロトコル: `HTTPS`
  - ホスト名: `keiba-lab.com`
  - ポート: `443`
- 送信先:
  - プロトコル: `HTTP`
  - ホスト名: `127.0.0.1`
  - ポート: `3000`

#### 10-2. API 用ルール（`api.keiba-lab.com`）

- ソース:
  - プロトコル: `HTTPS`
  - ホスト名: `api.keiba-lab.com`
  - ポート: `443`
- 送信先:
  - プロトコル: `HTTP`
  - ホスト名: `127.0.0.1`
  - ポート: `${VANGUARD_UI_PORT:-8000}`

#### 10-3. 証明書割り当て（HTTPS 運用時）

- DSM の「セキュリティ」->「証明書」で `keiba-lab.com` と `api.keiba-lab.com` を含む証明書を取得またはインポートする
- リバースプロキシに使用する各ホストへ証明書を割り当てる
- 証明書更新後も同一ホスト名へ継続割り当てされていることを確認する
- 本章は NAS 直公開時の参考手順である。§11 の Cloudflare Tunnel 構成では、DSM 側で公開証明書を発行しなくても運用可能である

### §11. 独自ドメイン公開手順（Web/API: Cloudflare Tunnel、SSH: 割当ポート公開）

本章は、IPoE（共有 IPv4 / 利用可能ポート割当）環境を前提にした標準手順である。  
Web/API は Cloudflare Tunnel 経由で公開し、SSH は ISP から割り当てられた外部ポートのみを公開する。

#### 11-1. 全体構成

公開経路は以下とする。

- Web UI（HTTPS）  
  `ブラウザ -> keiba-lab.com -> Cloudflare -> Tunnel -> NAS localhost:3000`
- API（HTTPS）  
  `ブラウザ -> api.keiba-lab.com -> Cloudflare -> Tunnel -> NAS localhost:8000`
- SSH（管理・CD 用）  
  `ssh.keiba-lab.com:<ASSIGNED_SSH_PORT> -> ルーターNAT -> NAS:22`

注記:

- Web/API は `80/443` のポート開放を不要とする
- SSH は ISP の「利用可能ポート」範囲内のみ利用可能である

#### 11-2. 事前準備

以下を先に確定すること。

1. `keiba-lab.com` の権威DNSを Cloudflare に移管済みであること
2. NAS の固定LAN IP（例: `192.168.1.50`）
3. ルーター管理画面へログイン可能であること
4. ISP から割り当てられた SSH 公開ポート（例: `15722`）を決定済みであること
5. 代表FQDNを次で固定すること
   - Web公開: `keiba-lab.com`
   - API公開: `api.keiba-lab.com`
   - SSH公開: `ssh.keiba-lab.com`

#### 11-3. Cloudflare Tunnel 作成

Cloudflare ダッシュボードで以下を実施する。

1. `Zero Trust` -> `ネットワーク` -> `コネクタ` を開く
2. Tunnel（例: `synology-vanguard-web`）を作成する
3. Tunnel Token を発行する

注記: UI に `Tunnels` ではなく `コネクタ` と表示される場合があるが設定対象は同一である。

#### 11-4. NAS 側 cloudflared 設定

`cloudflared` を Container Manager（または Compose）で起動する。

```yaml
cloudflared:
  image: cloudflare/cloudflared:latest
  container_name: cloudflared
  restart: unless-stopped
  network_mode: host
  environment:
    - TUNNEL_TOKEN=<Cloudflare Tunnel Token>
  command: tunnel --no-autoupdate run
```

注意:

- `command` に `--token ${...}` を直接書く形式は空引数化する場合がある
- トークンは環境変数 `TUNNEL_TOKEN` で渡すこと

#### 11-5. Tunnel Public Hostname 設定

Tunnel の `公開されたアプリケーションルート` 画面で以下を作成する。  
入力欄は `Subdomain`、`Domain`、`Path`、`Type`、`URL` を使用する。

1. Frontend ルート
   - Subdomain: 空欄
   - Domain: `keiba-lab.com`
   - Path: 空欄（全パス一致）
   - Type: `HTTP`
   - URL: `127.0.0.1:3000`
2. API ルート
   - Subdomain: `api`
   - Domain: `keiba-lab.com`
   - Path: 空欄（全パス一致）
   - Type: `HTTP`
   - URL: `127.0.0.1:${VANGUARD_UI_PORT:-8000}`

注記:

- `Path` は正規表現である。今回の構成では `Path` を空欄にすること
- これらのDNSレコードは Cloudflare 側で `*.cfargotunnel.com` への CNAME として自動作成される
- Tunnel 用レコードは `Proxied`（オレンジ雲）で運用する

#### 11-6. SSH 用 DNS と NAT 設定（割当ポート）

##### 11-6-1. SSH 用 DNS

Cloudflare `DNS` で次を設定する。

- Type: `CNAME`
- Name: `ssh`
- Target: `<NAS の DDNS 名>`（例: `xxxx.synology.me`）
- Proxy status: `DNS only`（灰色雲）

##### 11-6-2. ルーター NAT

SSH のみ、割当ポートを公開する。

- `TCP <ASSIGNED_SSH_PORT> -> NAS:22`

例（本書の既定値）:

- `TCP 15722 -> NAS:22`

補足:

- `15722` は ISP の利用可能ポート範囲に含まれる値を使用すること
- LAN 内から `ssh.keiba-lab.com:15722` へ接続できない場合がある（ヘアピン NAT 非対応）。その場合は外部回線で試験すること

#### 11-7. アプリ側設定（.env）

`.env` の公開URLを独自ドメインへ合わせる。

- `NEXT_PUBLIC_API_URL=https://api.keiba-lab.com/api`

反映後に再ビルドすること。

```bash
docker compose up -d --build frontend api
```

#### 11-8. SSH hardening

SSH は CD と保守運用で使用する。次を必須とする。

1. 公開鍵認証のみ許可する（パスワード認証無効）
2. `PermitRootLogin no`
3. `AllowUsers deploy maoki` で最小化する
4. DSM の `セキュリティ -> アカウント` で `アカウント保護`（自動ブロック）を有効化する
5. NAS FW で `22/tcp` の送信元制限を可能な限り設定する

設定場所の目安:

- 自動ブロック: `DSM -> コントロールパネル -> セキュリティ -> アカウント`
- ファイアウォール: `DSM -> コントロールパネル -> セキュリティ -> ファイアウォール`
- ルール順序: 許可ルール（管理元IP）を先に作成し、その後に `22/tcp` の拒否ルールを追加する

接続確認（例）:

```bash
ssh -p 15722 deploy@ssh.keiba-lab.com
```

#### 11-9. 外部疎通確認（完了判定）

同一LAN外（スマホ回線等）から次を確認すること。

1. DNS解決

```bash
dig +short keiba-lab.com
dig +short api.keiba-lab.com
dig +short ssh.keiba-lab.com
```

1. WebUI/API

- `https://keiba-lab.com/` が表示されること
- `https://api.keiba-lab.com/api/races/dates` が JSON を返すこと
- Cloudflare 側で Tunnel が Healthy であること

1. SSH

```bash
nc -vz ssh.keiba-lab.com 15722
ssh -p 15722 -o BatchMode=yes deploy@ssh.keiba-lab.com "echo ok"
```

#### 11-10. よくある失敗と対処

- Web が開かない:
  - `cloudflared` コンテナ停止、Tunnel Hostname 未設定、ローカル `3000/8000` 未起動を確認する
- Tunnel が不安定:
  - `TUNNEL_TOKEN` の誤設定、時刻ずれ、NAS のDNS解決不良を確認する
- SSH がつながらない:
  - `ssh` レコードが `DNS only` か、`<ASSIGNED_SSH_PORT> -> NAS:22` の転送先が正しいか確認する
- IPoE で想定外ポートが閉じる:
  - ISP の利用可能ポート範囲に含まれる番号かを再確認する
- `Permission denied (publickey)` が出る:
  - 接続元に秘密鍵が存在するか、NAS 側 `~/.ssh/authorized_keys` に対応する公開鍵が登録されているか確認する

### §11-A. Cloudflare Access による認証 (2026-03-28 設定済み)

Web UI 全体に対して Cloudflare Access (Zero Trust) によるアクセス制御を設定している。コード変更は不要である。

#### 構成

- **保護対象**: `keiba-lab.com` (Tunnel 経由の全パス)
- **認証方式**: One-time PIN (メール OTP)
- **ポリシー**: 指定メールアドレスのみ Allow
- **セッション期間**: 24 時間

#### 設定場所

Cloudflare One ダッシュボード → Access → Applications → `Vanguard Web` (Self-hosted)

#### 動作

- Tunnel 経由 (`https://keiba-lab.com/`) のアクセスには Cloudflare の認証画面が表示される
- LAN 内の直接アクセス (`http://192.168.1.50:3000`) は認証なしで通る (Tunnel を経由しないため)
- 認証セッションは Cookie で管理され、24 時間有効である
- API proxy (`/api/...`) も同一ドメインであるため、認証済みセッションで透過する

#### OTP トラブルシューティング

「This One-Time Pin has already been used!」エラーが出る場合:

- メールセキュリティツール (Safe Links 等) がメール内リンクを自動クリックし、PIN を消費している可能性がある
- 対処: メール内のリンクを無視し、**6 桁の PIN のみを手入力**する
- それでも解決しない場合は Google / GitHub ログインへの切り替えを検討する (Cloudflare One → Settings → Authentication から追加可能)

### §12. CI/CD 運用（GitHub Actions + NAS）

#### 12-0. keiba-lab.com 公開SSHの前提

`CD` は `ssh.keiba-lab.com:15722` 経由で NAS へ SSH 接続する前提である。  
Web 公開は Cloudflare Tunnel を利用し、SSH 公開（`15722`）のみを外部開放すること。

公開SSHの基本方針:

- ルーター/NAT は `TCP 15722 -> NAS:22` のみポートフォワードすること
- NAS ファイアウォールは可能な限り送信元 IP を制限すること
  - 最優先: 固定送信元（運用端末または踏み台）
  - 次善: GitHub Actions の送信元 CIDR（`https://api.github.com/meta` の `actions`）同期
  - 最終手段: 全公開 + fail2ban で遮断
- SSH は公開鍵認証のみ許可し、パスワード認証は無効化すること

#### 12-1. ワークフロー構成

本リポジトリでは以下の 2 ワークフローを利用する。

- `CI`（`.github/workflows/ci.yml`）
  - トリガー: `pull_request` / `main` への `push`
  - 実行内容:
    - backend: `uv run task quality`
    - frontend: `npm run lint` / `npm run build`
    - docs: `npm run format:md:check`
- `CD`（`.github/workflows/cd.yml`）
  - トリガー: `main` への `push`
  - 実行内容: GitHub Actions から NAS へ SSH 接続し、`/usr/local/bin/deploy-vanguard.sh` を実行する
  - 実行基盤: `self-hosted` ランナー（`linux` ラベル付き）

#### 12-2. GitHub Secrets 設定

`Settings -> Secrets and variables -> Actions` で以下を登録すること。

- `NAS_HOST`: `ssh.keiba-lab.com`
- `NAS_PORT`: `15722`
- `NAS_USER`: `deploy`（デプロイ専用ユーザー）
- `NAS_SSH_KEY`: デプロイ専用秘密鍵（OpenSSH 文字列）
- `NAS_PROJECT_PATH`: NAS 上のリポジトリ配置先（例: `/volume1/docker/vanguard`）
- `NAS_KNOWN_HOSTS`: `known_hosts` 行を固定登録する（必須）

`NAS_KNOWN_HOSTS` の設定例:

```text
[ssh.keiba-lab.com]:15722 ssh-ed25519 AAAAC3...
```

#### 12-3. デプロイの実行フロー

`main` ブランチへマージすると `CD` が実行され、NAS 側で以下が順に実行される。

1. `Validate deployment secrets` で必須Secretを検証する
2. `known_hosts` を Secret から登録する
3. `Verify SSH connectivity` で接続試験を行う
4. NAS 側の `/usr/local/bin/deploy-vanguard.sh <NAS_PROJECT_PATH>` を実行する

NAS 側デプロイスクリプトの配置手順:

```bash
sudo install -m 755 scripts/deploy/deploy-vanguard.sh /usr/local/bin/deploy-vanguard.sh
```

デプロイスクリプトは以下を実行する:

1. `git pull --ff-only`
2. `docker compose up -d --build`
3. `docker compose ps`
4. `curl "http://127.0.0.1:${VANGUARD_UI_PORT}/api/races/dates"` による疎通確認

#### 12-4. 失敗時の切り分け

順序を固定して切り分けること。

1. Workflow の `Verify SSH connectivity` 成否を確認する
2. `ssh.keiba-lab.com` の DNS 解決を確認する
3. ポート到達性 `nc -vz ssh.keiba-lab.com 15722` を確認する
4. 鍵認証 `ssh -i <deploy_key> -p 15722 -o BatchMode=yes deploy@ssh.keiba-lab.com "echo ok"` を確認する
5. NAS 側の fail2ban / firewall ログを確認する
6. NAS 側で `docker compose ps` と `docker compose logs --tail=200 api frontend` を確認する

#### 12-5. NAS の SSH hardening 手順

`/etc/ssh/sshd_config` で以下を設定すること。

- `Port 22`
- `PermitRootLogin no`
- `PasswordAuthentication no`
- `PubkeyAuthentication yes`
- `AllowUsers deploy maoki`
- `MaxAuthTries 3`
- `LoginGraceTime 20`
- `AllowTcpForwarding no`
- `X11Forwarding no`
- `PermitTunnel no`

設定反映後は SSH サービスを再起動し、別セッションを維持したまま疎通確認すること。

`deploy` ユーザーの `authorized_keys` には以下の制限オプション付与を推奨する。

```text
no-agent-forwarding,no-port-forwarding,no-X11-forwarding,no-pty ssh-ed25519 AAAAC3...
```

さらに強制コマンド化する場合は、次の形式で deploy 用鍵を限定する。

```text
command="/usr/local/bin/deploy-vanguard.sh /volume1/docker/vanguard",no-agent-forwarding,no-port-forwarding,no-X11-forwarding,no-pty ssh-ed25519 AAAAC3...
```

#### 12-6. 監視・防御と鍵ローテーション

- fail2ban を `sshd` に適用し、短時間多試行を自動遮断すること
- 認証失敗ログ（`/var/log/auth.log` 相当）を日次で確認すること
- デプロイ鍵は四半期ごとにローテーションすること
- 鍵ローテーション時は次の順で実施すること
  1. 新鍵ペア作成
  2. NAS の `authorized_keys` に新公開鍵追加
  3. GitHub Secret `NAS_SSH_KEY` を新秘密鍵へ更新
  4. `CD` で疎通確認後、旧鍵削除

### §13. 運用上の注意

- `.env` は機密情報を含むためコミット対象外とする
- 起動失敗時は再起動を繰り返す前にログを確認し、根本原因を切り分けること
- 本手順は現行構成（`api` + `frontend` の 2 サービス）を前提とする

---

## Part 3: 画面設計・実運用導線（正本）

本パートは、完成後の実運用で Web UI を主導線として使用するための画面仕様を固定する。
実装が未着手の項目を含むが、ここで定義した導線・状態遷移・API 依存を実装の正本とする。

### §14. 実運用ユーザーフロー（固定）

利用者の基本導線は以下の 5 ステップである。

1. カレンダーから日付を選択する
2. 対象レースを選択する
3. 出馬表を確認する
4. 「予測実行」を押下する（押下時に最新データ取得を先行実行する）
5. 購入馬券候補または見送り結果を表示する

補足:

- 4 の実行時に最新データ取得が失敗した場合でも、直近成功データ（last known good snapshot）で 5 を継続可能とする
- 5 の結果には必ずデータ世代（`data_version` / `snapshot_at`）を表示する
- 5 の結果が `NO_BET` の場合は、見送り理由を表示する
- `NO_BET` の場合は `no_bet_reason_label_by_bet_type` と `no_bet_next_action_by_bet_type` を表示し、券種別の見送り理由と次アクションを確認可能にする
- `NO_BET` でも `reference_tickets` がある場合は「参考候補(購入非推奨)」として表示できる
- `reference_tickets` の順序は `expected_return_index` 降順、同値時は `confidence` 降順、さらに同値時は `horse_number` 昇順で固定する
- 券種表示は UI 上で日本語に統一する。対応ラベル: `単勝` / `複勝` / `ワイド` / `馬連` / `馬単` / `三連複` / `三連単`（全 7 券種、2026-03-30 拡張）
- `tickets` / `reference_tickets` は `PredictionTicket` 契約（`horse_number_2`, `horse_name_2`, `horse_number_3`, `horse_name_3` を含む）を満たすこと
- 2 頭組券種（`wide`, `quinella`, `exacta`）は `A番 馬名A - B番 馬名B` 形式で表示すること
- 3 頭組券種（`trio`, `trifecta`）は `A番 馬名A - B番 馬名B - C番 馬名C` 形式で表示すること

### §15. 画面一覧と責務

#### 15-1. 画面構成

1. 画面 A: 開催日・レース選択
   - 役割: 日付選択、レース一覧表示、レース遷移
2. 画面 B: レース詳細・出馬表
   - 役割: 出馬表確認、最新データ更新、予測実行
3. 画面 C: 予測・馬券戦略表示
   - 役割: 推奨馬券または見送り、根拠、注意事項、データ世代表示

注記:

- UI 実装上は B/C を同一画面内のパネルとして構成してよい
- 画面分離か同一画面かは実装裁量とするが、責務分離は維持する

#### 15-2. 主要コンポーネント

- `DateSelector`: 開催日選択
- `RaceList`: レース一覧
- `RaceCardTable`: 出馬表
- `DataRefreshPanel`（新設）: 最新データ取得ボタンと状態表示
- `PredictionPanel`（新設）: 予測実行ボタン、進捗、結果表示
- `StrategySummary`（新設）: 購入馬券サマリー

### §16. UI 状態遷移（正本）

#### 16-1. 画面状態

- `S0`: 日付未選択
- `S1`: 日付選択済み（レース一覧取得済み）
- `S2`: レース選択済み（出馬表取得済み）
- `S3`: 最新データ取得中
- `S4`: 最新データ取得成功
- `S5`: 最新データ取得失敗（直近成功データあり）
- `S6`: 予測実行中
- `S7`: 予測完了（購入候補あり）
- `S9`: 予測完了（レース見送り）
- `S8`: 予測失敗

#### 16-2. 遷移ルール

1. `S2/S4/S5 -> S3`: 利用者が「予測実行」を押下（内部で最新データ再同期を試行）
2. `S3 -> S4`: 再同期成功
3. `S3 -> S5`: 再同期失敗（`allow_fallback=true` の場合のみ継続）
4. `S3/S4/S5 -> S6`: 同期完了後に予測を実行
5. `S6 -> S7`: 予測成功
6. `S6 -> S9`: `decision=NO_BET` の予測成功
7. `S6 -> S8`: 予測失敗
8. `S8 -> S6`: 再試行

制約:

- `S6` 中は二重送信を禁止する（予測ボタン disabled）
- `S5` で予測実行した場合は、結果表示に「フォールバック実行」を明示する
- `S9` では購入ボタンを表示しない

### §17. ボタン仕様（固定）

#### 17-1. 「最新のデータを取得」

- 本ボタンは廃止する
- 最新オッズ・出馬状態の再同期は「予測実行」押下時に内部実行する

#### 17-2. 「予測実行」

- 目的: 最新データ再同期を試行した上で予測と戦略生成を行う
- モード選択（`strategy_mode`）:
  1. `long_horizon`（既定）: 長期運用の生存性を優先する
  2. `single_race_opt`: 対象レース単体の期待利益最大化を優先する
- `single_race_opt` 選択時の詳細オプション:
  - レース予算、総点数、券種別点数、最低 ERI、券種別比率、最低期待利益を設定できる
  - UI には `保守 / 標準 / 攻め` のプリセットを表示する
  - プリセット値の正本は API `GET /api/predictions/single-race-options` で取得する
- モード別の目的指標:
  - `long_horizon`: `objective_name=long_horizon_survivability`
  - `single_race_opt`: `objective_name=single_race_ev_max`、`objective_score` は期待利益（円）として表示する
- モード追加の設計原則:
  - `long_horizon` は長期生存性の運用モード、`single_race_opt` は単体期待利益最大化モードとして責務分離する
  - `single_race_opt` の予算上限は `single_race_max_bet_per_race` を正本とし、`max_bet_per_race` と共用しない
- 段階導入監査フロー（`P2-7 Step5`）:
  1. UI で `single_race_opt` を選択して予測を実行する
  2. 週次運用は CLI `run-weekly-pipeline` で実施し、`--single-race-selector-mode` を指定する
  3. 週次 JSON（`mvp_weekly/<week>.json`）の `single_race_opt_monitoring.selector_mode` を確認する
  4. `validate-single-race-shadow-guardrails` で `long_horizon` 副作用を検証する
- 予測ソース優先順位:
  1. `artifacts/meta_model/**/predictions_meta.csv` の最新生成物（`race_id` 一致時）
  2. 保存済み Stage 1 モデルによるリアルタイム ML 推論（`portfolio_opt_realtime`）
  3. API 内のオッズ近似フォールバック（`portfolio_opt_fallback` / 限定開放時 `portfolio_opt_limited`）
- データ優先順位:
  1. 押下時に取得した更新成功データ
  2. 画面初期表示時に取得したデータ
  3. 上記がなければ実行不可
- 実行後表示:
  - 推奨馬券（`decision=BET` の場合）
  - 見送り表示と理由（`decision=NO_BET` の場合）
  - 見送り時の参考候補（`reference_tickets`, 購入非推奨表示, `expected_return_index` 降順）
  - ワイドは 2 頭組（`horse_number`, `horse_number_2`）で表示し、単頭表示を禁止する
  - 全体見送りラベルと全体次アクション（`no_bet_reason_label`, `no_bet_next_action`）
  - 券種別見送り理由と券種別次アクション（`no_bet_reason_label_by_bet_type`, `no_bet_next_action_by_bet_type`）
  - 券種別ステータス（`no_bet_status_by_bet_type`, `WARN/STOP`）
  - 予測参照元（`strategy_summary.source_path`。パイプラインCSVの追跡用）
  - 戦略識別子と集計（`strategy_summary.strategy_name`, `strategy_summary.strategy_mode`, `strategy_summary.n_tickets`, `strategy_summary.total_recommended_bet`）
  - 目的関数表示（`strategy_summary.objective_name`, `strategy_summary.objective_score`）
  - 期待値指標
  - 注意メッセージ（運用ガード）
  - 使用データ世代

実装経緯・残タスクの詳細:

- `docs/analysis/evidence/single-race-mode-integration-20260331.md` を参照すること
- `docs/analysis/evidence/single-race-step5-rollout-prep-20260331.md` を参照すること
- 最新の未完項目は `docs/analysis/next-actions.md` の `P2-7 Step5` を正本とする

### §18. API 依存マッピング（UI 観点）

UI は以下 API 群に依存する。

1. 既存:
   - `GET /api/races/dates`
   - `GET /api/races`
   - `GET /api/races/{race_id}`
2. 拡張（実装済み）:
   - `GET /api/predictions/single-race-options`
   - `POST /api/races/{race_id}/refresh`
   - `POST /api/races/{race_id}/predict`
   - `GET /api/jobs/{job_id}`
   - `GET /api/races/{race_id}/prediction/latest`
   - `GET /api/races/{race_id}/prediction/{prediction_version}`

URL 復元規約:

- レース詳細 URL に `pv=<prediction_version>` がある場合は、latest より優先して指定バージョンを取得する
- 指定バージョンが存在しない場合は latest にフォールバックし、UI でその旨を表示する
- `prediction_version` は URL の `pv` で管理し、画面本文には表示しない

契約の詳細は `docs/spec/api-and-data-contract.md` の拡張章を正本とする。
また、予測モデル整合・バックテスト接続規約の正本は `docs/spec/system-design.md` §10.8.2 を参照すること。

### §19. エラー表示・フォールバック方針

1. レース一覧取得失敗:
   - 日付変更を維持し、再試行 UI を表示する
2. 最新データ取得失敗:
   - 画面利用を継続し、予測は直近成功データで許可する
3. 予測失敗:
   - 実行 ID を保持し、再試行導線を表示する
4. 非同期タイムアウト:
   - `job_id` で継続監視可能とし、画面離脱後も復元可能にする
5. レース見送り:
   - 失敗扱いにしない
   - `no_bet_reason` を表示し、データ世代を併記する
   - `reference_tickets` が返る場合は「参考候補(購入非推奨)」として表示する
   - `reference_tickets` / `tickets` の 2 頭組券種（`wide`, `quinella`, `exacta`）は 2 頭組表示を強制する
   - `reference_tickets` / `tickets` の 3 頭組券種（`trio`, `trifecta`）は 3 頭組表示を強制する
   - `no_bet_reason_label` と `no_bet_next_action` を表示する
   - `no_bet_reason_label_by_bet_type`, `no_bet_next_action_by_bet_type`, `no_bet_status_by_bet_type` を表示し、券種別の見送り要因・次アクション・運用状態（WARN/STOP）を明示する
   - 券種名は `単勝` / `複勝` / `ワイド` / `馬連` / `馬単` / `三連複` / `三連単` の日本語表示に統一する（全 7 券種）

### §20. 実運用 SLO（Web UI）

最低限の運用目標を以下に固定する。

1. 画面初期表示（一覧取得）: p95 3秒以内
2. 出馬表表示: p95 2秒以内
3. データ更新 API 成功率: 99.0%以上（週次）
4. 予測完了時間: p95 10秒以内（同期実行時）
5. 予測 API 失敗率: 1.0% 未満（週次）

監視対象:

- `refresh_success_rate`
- `predict_success_rate`
- `predict_latency_p95`
- `fallback_predict_rate`
- `no_bet_rate`
- `no_bet_reason_distribution`
- `no_bet_reason_distribution_by_bet_type`

### §21. 実装完了判定（DoD）

以下を満たした時点で UI 導線実装完了とする。

1. §14 の 5 ステップが UI 上で完走可能
2. 更新失敗時フォールバック実行が機能する
3. 予測結果に `data_version` が表示される
4. API 契約と UI 型定義が一致する
5. 主要エラー 3 種（更新失敗/予測失敗/タイムアウト）の表示が確認済み
6. `decision=NO_BET` の見送り表示と理由表示が確認済み
7. 券種別見送り理由・次アクション・WARN/STOP（`no_bet_reason_label_by_bet_type`, `no_bet_next_action_by_bet_type`, `no_bet_status_by_bet_type`）の表示が確認済み
8. 券種名が `単勝` / `複勝` / `ワイド` / `馬連` / `馬単` / `三連複` / `三連単` の日本語表示で統一されている（全 7 券種）
9. 2 頭組券種（`wide`, `quinella`, `exacta`）が常に 2 頭組表示で描画される
10. 3 頭組券種（`trio`, `trifecta`）が常に 3 頭組表示で描画される
11. `strategy_summary.strategy_name` / `n_tickets` / `total_recommended_bet` が表示される
