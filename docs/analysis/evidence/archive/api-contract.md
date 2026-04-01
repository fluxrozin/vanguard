# Vanguard API 契約仕様（現行実装準拠）

> 移行中注記: 本書の統合先は `docs/spec/api-and-data-contract.md` である。最新の正本は統合先を参照すること。本書は履歴参照専用とし、更新は統合先のみで実施すること。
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

## 1. 目的

本書は、Vanguard の公開 API 契約を実装準拠で固定する正本である。  
エンドポイント、入力、出力、エラー、互換性方針を明示し、Web UI と backend の
同期不整合を防止することを目的とする。

## 2. 適用範囲

- 対象実装:
  - `src/vanguard/main.py`
  - `src/vanguard/api/routes/races.py`
  - `src/vanguard/models/race.py`
- API ベースパス: `/api`
- 現行対象ドメイン: レース一覧・レース詳細

## 3. バージョンと基本情報

- API タイトル: `Vanguard API`
- API バージョン: `0.1.0`
- OpenAPI URL: `/openapi.json`
- ドキュメント URL（FastAPI 既定）:
  - `/docs`
  - `/redoc`

## 4. 共通仕様

### 4.1 エンコーディング

- リクエスト/レスポンスは UTF-8 JSON を標準とする

### 4.2 日付形式

- 日付は `YYYY-MM-DD`（ISO 8601 date）を使用する

### 4.3 CORS

許可オリジンは `src/vanguard/main.py` の既定リストと、環境変数 **`VANGUARD_CORS_EXTRA_ORIGINS`**（カンマ区切り）の和集合である。

- 開発環境（常に含まれる）:
  - `http://localhost:3000`
  - `http://127.0.0.1:3000`
  - `http://10.255.255.254:3000`
- 本番フロントオリジン（API を別サブドメインにする場合）:
  - `.env` に `VANGUARD_CORS_EXTRA_ORIGINS=https://keiba-lab.com` を設定する

`NEXT_PUBLIC_API_URL` が `https://keiba-lab.com/api` のように **同一サイトのパス** の場合、ブラウザのオリジンは `https://keiba-lab.com` のままであるため、API を別ホストに切り替えたときだけ上記が必要である。

環境切替時は、CORS 設定値と `docs/spec/webui-guide.md` の公開先定義を同時に更新すること。

### 4.4 エラー

- `404 Not Found`
  - 対象: `GET /api/races/{race_id}` で race が存在しない場合
  - 例: `{"detail": "レースが見つからない"}`
- `422 Unprocessable Entity`
  - 対象: クエリ/パスの型不一致
- `500 Internal Server Error`
  - 対象: DB 接続失敗、予期しない例外

## 5. エンドポイント契約

## 5.1 `GET /api/races/dates`

開催日一覧を返す。

- query: なし
- response: `200 OK`
  - 型: `RaceDate[]`
  - スキーマ:
    - `race_date` (`date`)

例:

```json
[{ "race_date": "2026-03-15" }, { "race_date": "2026-03-14" }]
```

## 5.2 `GET /api/races`

指定日のレース一覧を返す。

- query:
  - `date` (`date`, required): 開催日
- response: `200 OK`
  - 型: `RaceSummary[]`
  - スキーマ:
    - `race_id` (`string`)
    - `race_name` (`string`)
    - `race_number` (`integer`)
    - `course_cd` (`string`)
    - `course_name` (`string`)
    - `start_time` (`string`, `HH:MM` または `--:--`)
    - `track_type` (`string`, 例: `芝`/`ダ`)
    - `distance` (`integer`)
    - `track_condition` (`string`)
    - `weather` (`string`)
    - `grade` (`string`)
    - `starter_count` (`integer`)

例:

```json
[
  {
    "race_id": "202605010811",
    "race_name": "11R",
    "race_number": 11,
    "course_cd": "05",
    "course_name": "東京",
    "start_time": "15:45",
    "track_type": "芝",
    "distance": 1600,
    "track_condition": "良",
    "weather": "晴",
    "grade": "G1",
    "starter_count": 18
  }
]
```

## 5.3 `GET /api/races/{race_id}`

レース詳細と出馬表を返す。

- path:
  - `race_id` (`string`, required)
- response: `200 OK`
  - 型: `RaceDetail`
  - スキーマ:
    - `race_id` (`string`)
    - `race_name` (`string`)
    - `race_number` (`integer`)
    - `race_date` (`date`)
    - `course_name` (`string`)
    - `track_type` (`string`)
    - `distance` (`integer`)
    - `track_condition` (`string`)
    - `weather` (`string`)
    - `grade` (`string`)
    - `starter_count` (`integer`)
    - `entries` (`RaceEntry[]`)
      - `bracket_number` (`integer`)
      - `horse_number` (`integer`)
      - `horse_name` (`string`)
      - `sex` (`string`)
      - `age` (`integer`)
      - `jockey_name` (`string`)
      - `trainer_name` (`string`)
      - `impost_weight` (`number`)
      - `body_weight` (`integer | null`)
      - `weight_diff` (`string`)
      - `odds` (`number | null`)
      - `popularity` (`integer | null`)

エラー:

- `404 Not Found`: 対象 `race_id` が存在しない

## 6. 互換性方針

1. 既存フィールドの削除・型変更は破壊的変更とする
2. 追加フィールドは後方互換を維持する場合に限り許可する
3. 破壊的変更時は API バージョンを更新し、移行期間を設ける

## 7. フロントエンド連携方針

1. 型定義は `openapi-typescript` 等で `openapi.json` から生成する
2. 手書き型の一次正本化を禁止する
3. UI 側の API モックは本契約と同一スキーマを満たすこと

型同期の標準手順:

1. OpenAPI 出力:
   - `uv run task api:export-openapi -- --output-path artifacts/openapi/openapi.json`
2. Frontend 型生成:
   - `npm --prefix frontend run types:generate:api`
3. 生成物:
   - `frontend/src/lib/types.generated.ts`

## 8. 監査チェックリスト

1. `/openapi.json` が起動環境で取得できるか
2. `GET /api/races/dates` が 200 を返すか
3. `GET /api/races?date=YYYY-MM-DD` が 200 を返すか
4. `GET /api/races/{race_id}` の 200/404 が仕様どおりか
5. CORS 設定が許可オリジン一覧と一致するか
6. `artifacts/openapi/openapi.json` と `frontend/src/lib/types.generated.ts` が最新生成物と一致するか

## 9. 変更管理ルール

以下の変更時は、本書を必須更新とする。

1. ルーター追加/削除
2. request/response スキーマ変更
3. エラー形式変更
4. CORS 方針変更

同時更新先:

- `docs/spec/system-design.md`
- `docs/spec/webui-guide.md`
- `docs/spec/optimization-design.md`
- `docs/analysis/roadmap.md`
- `docs/spec/optimization-design.md`
- `docs/README.md`

## 10. 拡張契約（Web UI 実運用向け）

本章は、画面導線
（日付選択 -> レース選択 -> 出馬表確認 -> 任意更新 -> 予測実行）
を成立させるための拡張 API 契約である。
現行実装に未着手のものを含むため、ステータスを明示して管理する。

### 10.1 ステータス定義

- `implemented`: 実装済み
- `planned`: 設計確定・未実装

### 10.2 エンドポイント一覧（拡張）

| Endpoint                                               | Method | Status      | 用途                           |
| ------------------------------------------------------ | ------ | ----------- | ------------------------------ |
| `/api/races/{race_id}/refresh`                         | `POST` | implemented | 最新オッズ・出馬状態の再同期   |
| `/api/races/{race_id}/predict`                         | `POST` | implemented | 予測ジョブ起動                 |
| `/api/jobs/{job_id}`                                   | `GET`  | implemented | 非同期ジョブ状態取得           |
| `/api/races/{race_id}/prediction/latest`               | `GET`  | implemented | 直近予測結果取得（復元用）     |
| `/api/races/{race_id}/prediction/{prediction_version}` | `GET`  | implemented | 指定予測結果取得（URL 復元用） |

### 10.3 共通レスポンス型（拡張）

#### 10.3.1 API エラー形式

拡張 API のエラーは以下の統一形式を使用する。

```json
{
  "code": "PREDICTION_TIMEOUT",
  "message": "予測処理がタイムアウトした",
  "details": {
    "job_id": "job_20260318_001"
  }
}
```

#### 10.3.2 データ世代情報

`refresh` および `predict` 系レスポンスは次を含むこと。

- `data_version` (`string`)
- `snapshot_at` (`string`, ISO 8601 datetime)
- `source` (`string`, 例: `db_live`, `fallback_cached`)

#### 10.3.3 レース判定状態（見送り機構）

予測結果は、以下の判定状態を必須で持つこと。

- `decision`:
  - `BET`: 購入候補あり
  - `NO_BET`: レース見送り
  - `ERROR`: 判定不能（失敗）
- `no_bet_reason_code` (`string | null`):
  - `NO_BET` 時は必須
  - 初期コード: `EV_BELOW_THRESHOLD`, `ODDS_UNAVAILABLE`, `EMPTY_ENTRIES`
  - 券種別コード:
    - `WIN_EV_BELOW_THRESHOLD`
    - `SHOW_EV_BELOW_THRESHOLD`
    - `WIDE_EV_BELOW_THRESHOLD`
    - `QUINELLA_EV_BELOW_THRESHOLD`
    - `EXACTA_EV_BELOW_THRESHOLD`
- `no_bet_reason_label` (`string | null`):
  - `no_bet_reason_code` の表示ラベル
- `no_bet_next_action` (`string | null`):
  - `no_bet_reason_code` に対する推奨次アクション
- `no_bet_reason_code_by_bet_type` (`object | null`):
  - `NO_BET` 時は任意
  - キー: `win`, `show`, `wide`, `quinella`, `exacta`
  - 値: 当該券種の見送り理由コード
- `no_bet_reason_label_by_bet_type` (`object | null`):
  - `NO_BET` 時は任意
  - キー: `win`, `show`, `wide`, `quinella`, `exacta`
  - 値: 当該券種の見送り理由ラベル
- `no_bet_next_action_by_bet_type` (`object | null`):
  - `NO_BET` 時は任意
  - キー: `win`, `show`, `wide`, `quinella`, `exacta`
  - 値: 当該券種の推奨次アクション
- `no_bet_status_by_bet_type` (`object | null`):
  - `NO_BET` 時は任意
  - キー: `win`, `show`, `wide`, `quinella`, `exacta`
  - 値: `warn` または `stop`
- `no_bet_reason` (`string | null`):
  - `NO_BET` 時は必須
  - `BET` 時は `null`
- `tickets` (`array`):
  - `NO_BET` 時は空配列を許可する
- `reference_tickets` (`array | null`):
  - `NO_BET` 時に参考候補を返す場合に使用する
  - 表示用途に限定し、購入候補として扱わないこと
  - 並び順は `expected_return_index` 降順、同値時は `confidence` 降順、さらに同値時は `horse_number` 昇順で固定する

#### 10.3.4 `PredictionTicket` 契約

`tickets` および `reference_tickets` の要素は `PredictionTicket` とし、以下を最低契約とする。

- `race_id` (`string`)
- `horse_number` (`integer`)
- `horse_name` (`string`)
- `horse_number_2` (`integer | null`)
  - 組み合わせ券（`wide` / `quinella` / `exacta`）の第2対象馬番
  - 単勝/複勝は `null`
- `horse_name_2` (`string | null`)
  - 組み合わせ券（`wide` / `quinella` / `exacta`）の第2対象馬名
  - 単勝/複勝は `null`
- `bet_type` (`"win" | "show" | "wide" | "quinella" | "exacta"`)
- `confidence` (`number`, 0.0-1.0)
- `expected_return_index` (`number`)
- `recommended_bet_unit` (`integer`, 最小 100)
- `reason` (`string`)

表示契約:

1. `bet_type=wide` または `bet_type=quinella` かつ `horse_number_2` が存在する場合、UI は `A番 馬名A - B番 馬名B` 形式で表示すること。
2. `bet_type=exacta` かつ `horse_number_2` が存在する場合、UI は `A番 馬名A -> B番 馬名B` 形式で表示すること。
3. それ以外の券種は `A番 馬名A` 形式で表示すること。

### 10.4 `POST /api/races/{race_id}/refresh`（implemented）

対象レースの最新データを再同期する。

- path:
  - `race_id` (`string`, required)
- request body:
  - 空オブジェクト `{}` を許可
- response: `200 OK`
  - `race_id` (`string`)
  - `refresh_status` (`"success" | "partial" | "failed"`)
  - `data_version` (`string`)
  - `snapshot_at` (`string`)
  - `updated_fields` (`string[]`)
  - `warnings` (`string[]`)

例:

```json
{
  "race_id": "202605010811",
  "refresh_status": "success",
  "data_version": "2026-03-18T10:20:00Z#202605010811",
  "snapshot_at": "2026-03-18T10:20:00Z",
  "updated_fields": ["odds", "popularity"],
  "warnings": []
}
```

### 10.5 `POST /api/races/{race_id}/predict`（implemented）

予測処理を開始する。同期・非同期のどちらでもよいが、API 契約としては非同期を正本とする。

- path:
  - `race_id` (`string`, required)
- request body:
  - `use_latest_data` (`boolean`, default `true`)
  - `allow_fallback` (`boolean`, default `true`)
  - `idempotency_key` (`string | null`)
- response: `202 Accepted`
  - `job_id` (`string`)
  - `status` (`"queued" | "running"`)
  - `race_id` (`string`)
  - `data_version` (`string`)
  - `snapshot_at` (`string`)
  - `fallback_used` (`boolean`)

例:

```json
{
  "job_id": "job_20260318_001",
  "status": "queued",
  "race_id": "202605010811",
  "data_version": "2026-03-18T10:20:00Z#202605010811",
  "snapshot_at": "2026-03-18T10:20:00Z",
  "fallback_used": false
}
```

### 10.6 `GET /api/jobs/{job_id}`（implemented）

ジョブ状態を取得する。

- path:
  - `job_id` (`string`, required)
- response: `200 OK`
  - `job_id` (`string`)
  - `status` (`"queued" | "running" | "succeeded" | "failed" | "canceled"`)
  - `progress_pct` (`integer`, 0-100)
  - `race_id` (`string`)
  - `started_at` (`string | null`)
  - `finished_at` (`string | null`)
  - `result` (`object | null`)
  - `error` (`object | null`, §10.3.1 準拠)

`result` の最低契約:

- `prediction_version` (`string`)
- `decision` (`"BET" | "NO_BET" | "ERROR"`)
- `no_bet_reason_code` (`string | null`)
- `no_bet_reason_label` (`string | null`)
- `no_bet_next_action` (`string | null`)
- `no_bet_reason_code_by_bet_type` (`object | null`)
- `no_bet_reason_label_by_bet_type` (`object | null`)
- `no_bet_next_action_by_bet_type` (`object | null`)
- `no_bet_status_by_bet_type` (`object | null`)
- `no_bet_reason` (`string | null`)
- `tickets` (`array`)
- `reference_tickets` (`array | null`)
- `strategy_summary` (`object`)
  - `source_path` (`string | null`): 予測で参照した入力ソース（例: `predictions_meta.csv` のパス）
- `tickets[*]` は `§10.3.4 PredictionTicket 契約` を満たすこと
- `reference_tickets[*]` は `§10.3.4 PredictionTicket 契約` を満たすこと
- `data_version` (`string`)
- `snapshot_at` (`string`)

### 10.7 `GET /api/races/{race_id}/prediction/latest`（implemented）

直近の成功予測を取得する。画面再訪時の復元に使用する。

- path:
  - `race_id` (`string`, required)
- response: `200 OK`
  - `race_id` (`string`)
  - `prediction_version` (`string`)
  - `generated_at` (`string`)
  - `data_version` (`string`)
  - `snapshot_at` (`string`)
  - `fallback_used` (`boolean`)
  - `decision` (`"BET" | "NO_BET" | "ERROR"`)
  - `no_bet_reason_code` (`string | null`)
  - `no_bet_reason_label` (`string | null`)
  - `no_bet_next_action` (`string | null`)
  - `no_bet_reason_code_by_bet_type` (`object | null`)
  - `no_bet_reason_label_by_bet_type` (`object | null`)
  - `no_bet_next_action_by_bet_type` (`object | null`)
  - `no_bet_status_by_bet_type` (`object | null`)
  - `no_bet_reason` (`string | null`)
  - `tickets` (`array`)
  - `reference_tickets` (`array | null`)
  - `strategy_summary` (`object`)
    - `source_path` (`string | null`): 予測で参照した入力ソース（例: `predictions_meta.csv` のパス）
  - `strategy_name` (`string`): 戦略識別子（例: `portfolio_opt_pipeline`, `portfolio_opt_fallback`, `portfolio_opt_limited`, `portfolio_opt_nobet`）
  - `n_tickets` (`integer`): 採用点数
  - `total_recommended_bet` (`integer`): 合計推奨投資額

エラー:

- `404 Not Found`: 直近予測が存在しない

### 10.7.1 `GET /api/races/{race_id}/prediction/{prediction_version}`（implemented）

指定した `prediction_version` の予測結果を取得する。URL の `pv` クエリ復元で利用する。

- path:
  - `race_id` (`string`, required)
  - `prediction_version` (`string`, required)
- response: `200 OK`
  - レスポンス項目は `GET /api/races/{race_id}/prediction/latest` と同一

エラー:

- `404 Not Found`: 指定予測が存在しない

### 10.8 UI フォールバック規約（契約）

1. `refresh` 失敗時でも `predict` は `allow_fallback=true` で実行可能とする
2. `predict` 成功レスポンスには `fallback_used` を含める
3. UI は `fallback_used=true` を明示表示する
4. 監査用に `data_version` を必須返却する

### 10.9 見送り表示規約（契約）

1. `decision=NO_BET` の場合、UI は「購入見送り」を明示表示する
2. `decision=NO_BET` の場合、`no_bet_reason` を必ず表示する
3. `decision=BET` の場合のみ `tickets` を購入候補として表示する
4. `decision=NO_BET` で `reference_tickets` が返る場合は、「参考候補(購入非推奨)」としてのみ表示する

### 10.10 予測モデル整合・バックテスト接続規約（拡張）

本節は、API 契約と分析正本（`model-and-text-protocol.md` / `roadmap.md`）の整合要件を定める。

1. 確率入力は `pred_proba` を一次正本とし、最適化層は再学習ではなく変換・校正に限定する。
2. オッズ一次正本は `T-30` とし、欠損時は `NO_BET` または明示 fallback とする。
3. バックテスト採用判定は `ROI/DD/bets` の同時成立を必須とする。
4. 指標閾値・時点整合定義・校正方針を変更する場合は、以下を同時更新する。
   - `docs/analysis/model-and-text-protocol.md`
   - `docs/analysis/roadmap.md`
   - `docs/spec/optimization-design.md`

### 10.11 PortfolioParams 統合規約（2026-03-19 制定）

1. API の購入戦略パラメータは `PortfolioParams`(`portfolio_simulator.py` 定義)を正本とする。
2. パラメータは `best_portfolio_config.toml` から読み込む。ハードコード定数は禁止する。
3. 環境変数 `VANGUARD_PORTFOLIO_CONFIG_PATH` でファイルパスを指定可能とする。
4. ファイル未存在時は `PortfolioParams()` のデフォルト値にフォールバックする。
5. 確率・オッズ推定式は `portfolio_simulator.py` と `prediction_service.py` で同一とする。
6. 購入額は 100 円単位に切り捨て丸めする(JRA 規定)。最低保証は 100 円とする。
7. 戦略識別子は `portfolio_opt_*` 名前空間を使用する。
8. パラメータまたは推定式を変更した場合は、以下を同時更新する。
   - `src/vanguard/analysis/portfolio_simulator.py`
   - `src/vanguard/services/prediction_service.py`
   - `docs/spec/optimization-design.md` §6, §8, §17
   - `tests/unit/test_prediction_api.py`

### 10.12 リアルタイム ML 推論規約（2026-03-19 制定）

#### 10.12.1 概要

`POST /api/races/{race_id}/predict` は、以下の 3 段階で予測ソースを選択する。

| 優先度 | ソース           | `strategy_name`          | 条件                                       |
| ------ | ---------------- | ------------------------ | ------------------------------------------ |
| 1      | パイプライン CSV | `portfolio_opt_pipeline` | `predictions_meta.csv` に `race_id` が存在 |
| 2      | リアルタイム ML  | `portfolio_opt_realtime` | モデル保存済み + DB から特徴量生成に成功   |
| 3      | オッズ近似       | `portfolio_opt_fallback` | 上記いずれも利用不可                       |

#### 10.12.2 リアルタイム推論の入出力契約

入力:

- `race_id`（パスパラメータ）
- DB 上に当該レースの出馬データが存在すること
- `artifacts/models/stage1_model.joblib` が存在すること

出力:

- 通常の `PredictionResultPayload` と同一スキーマ
- `strategy_summary.strategy_name = "portfolio_opt_realtime"`
- `strategy_summary.source_path = null`（CSV 由来でないため）
- `fallback_used = false`

#### 10.12.3 エラー時の動作

リアルタイム推論の各段階で失敗した場合の動作:

| 失敗箇所       | 動作                                 |
| -------------- | ------------------------------------ |
| モデル未保存   | リアルタイム推論をスキップし次段階へ |
| DB 接続失敗    | リアルタイム推論をスキップし次段階へ |
| 特徴量生成失敗 | リアルタイム推論をスキップし次段階へ |
| モデル推論失敗 | リアルタイム推論をスキップし次段階へ |

いずれの場合も HTTP エラーにはならず、次の優先度のソースにフォールバックする。

#### 10.12.4 モデル管理の環境変数

| 環境変数              | デフォルト値       | 説明                           |
| --------------------- | ------------------ | ------------------------------ |
| `VANGUARD_MODELS_DIR` | `artifacts/models` | モデルアーティファクトの保存先 |

#### 10.12.5 変更時の同時更新先

リアルタイム推論のスキーマ・動作を変更した場合は以下を同時更新する。

- `src/vanguard/services/inference_engine.py`
- `src/vanguard/services/realtime_features.py`
- `docs/spec/system-design.md` §10.8.1
- `docs/spec/optimization-design.md` §16.2.1, §17.6
- `docs/analysis/operations-guide.md` Part 4
