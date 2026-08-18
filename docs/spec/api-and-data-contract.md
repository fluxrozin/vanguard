# API・データ契約（統合版）

## 目次

- [1. 目的](#1-目的)
- [2. 適用範囲](#2-適用範囲)
- [3. API 契約](#3-api-契約)
- [4. エンドポイント契約](#4-エンドポイント契約)
- [5. I/O 詳細契約](#5-io-詳細契約)
- [6. PortfolioParams・推論ソース契約](#6-portfolioparams推論ソース契約)
- [7. データ契約](#7-データ契約)
- [8. データ品質要件](#8-データ品質要件)
- [9. 監査チェックリスト](#9-監査チェックリスト)
- [10. 変更管理](#10-変更管理)

---

## 1. 目的

本書は API 契約とデータ契約の正本である。`docs/analysis/evidence/archive/api-contract.md` および `docs/analysis/evidence/archive/data-platform-design.md` の契約内容を本書へ統合転記し、単一文書で参照可能にすることを目的とする。

## 2. 適用範囲

- API ベースパス `/api` の公開契約
- 共通レスポンス型、エラー契約、互換性方針
- 拡張 API（refresh/predict/jobs/prediction）の運用契約
- データ入力/変換/出力契約、ETL 契約、ラインエージ
- 品質監査ルール、変更管理ルール

## 3. API 契約

### 3.1 バージョンと基本情報

- API タイトル: `Vanguard API`
- API バージョン: `0.1.0`
- OpenAPI URL: `/openapi.json`
- ドキュメント URL: `/docs`, `/redoc`
- 日付形式: `YYYY-MM-DD`（ISO 8601 date）
- エンコーディング: UTF-8 JSON

### 3.2 CORS 契約

許可オリジンは `src/vanguard/main.py` の既定リストと、`VANGUARD_CORS_EXTRA_ORIGINS`（カンマ区切り）の和集合とする。

- 開発時既定:
  - `http://localhost:3000`
  - `http://127.0.0.1:3000`
  - `http://10.255.255.254:3000`
- 本番フロント追加例:
  - `VANGUARD_CORS_EXTRA_ORIGINS=https://keiba-lab.com`

### 3.3 エラー契約

- `404 Not Found`: 対象レース/予測が存在しない
- `422 Unprocessable Entity`: パラメータ型不整合
- `500 Internal Server Error`: DB 接続失敗、予期しない例外

標準エラー形式（拡張 API 含む）:

```json
{
  "code": "PREDICTION_TIMEOUT",
  "message": "予測処理がタイムアウトした",
  "details": {
    "job_id": "job_20260318_001"
  }
}
```

### 3.4 互換性方針

1. 既存フィールド削除・型変更は破壊的変更とする
2. 追加フィールドは後方互換を維持する場合のみ許可する
3. 破壊的変更時は API バージョン更新と移行期間を必須とする

### 3.5 認証契約（2026-05 以降）

本番 Web UI は **NextAuth（Google OAuth）→ フロントが `X-Vanguard-Auth` HMAC トークンを付与**して API を呼ぶ（`src/vanguard/middleware/auth.py` · `frontend/src/auth.ts`）。

| 項目             | 契約                                                                                |
| ---------------- | ----------------------------------------------------------------------------------- |
| 公開パス         | `GET /health` のみ（認証不要）                                                      |
| API ドキュメント | `VANGUARD_API_DOCS_ENABLED=1` 時のみ `/docs` · `/redoc` · `/openapi.json`           |
| 内部認証発行     | `POST /api/internal/auth/token` — `X-Vanguard-Internal-Secret` 必須（フロント専用） |
| 利用者 API       | `/api/*` は `X-Vanguard-Auth` 必須（`/api/internal/*` を除く）                      |
| 未設定時         | `VANGUARD_INTERNAL_AUTH_SECRET` 未設定 → **503** `AUTH_NOT_CONFIGURED`              |
| 開発バイパス     | `VANGUARD_AUTH_BYPASS=1`（**本番禁止**）                                            |
| 承認待ち         | `status=pending` は **GET のみ**許可。mutating は **403**                           |
| エラー形式       | `{"code": "...", "message": "..."}`                                                 |

利用者プロファイル: `GET/PATCH /api/me`。管理者: `GET/POST/PATCH/DELETE /api/admin/users/*`（`role=admin` 必須）。詳細は [`webui-guide.md`](webui-guide.md) §7.9。

## 4. エンドポイント契約

### 4.1 `GET /api/races/dates`

- 用途: 開催日一覧取得
- query: なし
- response: `200 OK`（`RaceDate[]`）
  - `race_date` (`date`)

### 4.1.1 `GET /api/races/dates/default`

- 用途: 出馬表データがある **最も近い開催日**（未来優先）を返す
- query: `reference` (`date`, optional) — 基準日。省略時はサーバー当日
- response: `200 OK`（`RaceDate`）
- 認証: 要（§3.5）

### 4.1.2 `GET /api/races/{race_id}/snapshot-odds-by-minute`

- 用途: 発走前オッズの分前スナップショット列（チャート用）
- response: `200 OK`（`RaceSnapshotOddsByMinuteResponse`）
- 認証: 要（§3.5）

### 4.2 `GET /api/races`

- 用途: 指定日のレース一覧取得
- query:
  - `date` (`date`, required)
- response: `200 OK`（`RaceSummary[]`）
  - `race_id` (`string`)
  - `race_name` (`string`)
  - `race_number` (`integer`)
  - `course_cd` (`string`)
  - `course_name` (`string`)
  - `start_time` (`string`)
  - `track_type` (`string`)
  - `distance` (`integer`)
  - `track_condition` (`string`)
  - `weather` (`string`)
  - `grade` (`string`)
  - `starter_count` (`integer`)

### 4.3 `GET /api/races/{race_id}`

- 用途: レース詳細・出馬表取得（**ライブ DB 正本**。予測履歴再現は §4.7.1 `entry_snapshot` を正本とする）
- path:
  - `race_id` (`string`, required)
- response: `200 OK`（`RaceDetail`）
  - `entries` (`RaceEntry[]`) に以下を含む
    - `horse_number`, `horse_name`, `jockey_name`, `trainer_name`
    - `impost_weight`, `body_weight`, `odds`, `popularity`
- errors:
  - `404 Not Found`

### 4.4 `POST /api/races/{race_id}/refresh`

- 用途: 対象レースの最新データ再同期
- request body: 空オブジェクト `{}` を許容
- response: `200 OK`
  - `race_id` (`string`)
  - `refresh_status` (`success | partial | failed`)
  - `data_version` (`string`)
  - `snapshot_at` (`string`)
  - `updated_fields` (`string[]`)
  - `warnings` (`string[]`)

### 4.5 `POST /api/races/{race_id}/predict`

- 用途: 予測ジョブ起動
- request body:
  - `use_latest_data` (`boolean`, default `true`) — **現行実装では未参照**（スキーマ互換のため受け付けるのみ）
  - `allow_fallback` (`boolean`, default `true`)
  - `strategy_mode` (`long_horizon | single_race_opt`, default `long_horizon`)
  - `single_race_overrides` (`object | null`, optional) — `single_race_opt` 時の上書き（`max_bet_per_race` 等。詳細は OpenAPI `PredictRaceRequest.SingleRaceOverrides`）
  - `single_race_preset` (`conservative | standard | diversify | aggressive | gamble | null`, optional) — UI で選んだプリセット鍵。`single_race_opt` 時のみレスポンスに記録されスナップショットに保存される。`long_horizon` 時は無視され `null` として扱われる
  - `pro_race_tactic` (`conservative | standard | diversify | aggressive | gamble | focus | defensive | null`, optional) — v3 PRO 1 レース戦術。**UI 選択可能**は `null`（標準）· `focus`（利益最大）· `defensive`（別券種）のみ（Phase T U4 · [`glossary.md`](glossary.md) §3.1）。`focus` は実行時 `gamble_v1` へ解決
  - **U4 本線外**: `conservative` · `diversify` · `aggressive` 指定時は **422** — `SealedProRaceTacticError`（`U4_OFFLINE_PRO_TACTICS`）。**Q4 封印**中の実行キー（例: `gamble`）およびその UI 正本 `focus` も **422**
  - 内部で **`StandardRuntimeProfile` + `TacticDelta`** 写像 + `tactic_race_selector` + `tactic_stake_policy` を適用
  - 新規予測の snapshot / ジョブ結果には `tactic_profile_version`（`v2` | `v3` | `null`）を付与。v2 保存 snapshot の `aggressive` は表示上「勝負（旧:積極）」として `gamble` に解決
  - `idempotency_key` (`string | null`) — **現行実装では未参照**
- response: `202 Accepted`
  - `job_id` (`string`)
  - `status` (`queued | running`)
  - `race_id` (`string`)
  - `data_version` (`string`)
  - `snapshot_at` (`string`)
  - `fallback_used` (`boolean`)

### 4.6 `GET /api/jobs/{job_id}`

- 用途: 非同期ジョブ状態取得
- response: `200 OK`
  - `job_id` (`string`)
  - `race_id` (`string`)
  - `status` (`queued | running | succeeded | failed | canceled`)
  - `progress_pct` (`integer`, 0-100)
  - `started_at` (`string | null`, ISO 8601 datetime) — ジョブ開始時刻。未設定時は `null`
  - `finished_at` (`string | null`, ISO 8601 datetime) — `succeeded` / `failed` / `canceled` 時に設定。`queued` / `running` 中は `null`
  - `result` (`object | null`)
  - `error` (`object | null`)

`result` の最低契約:

- `prediction_version` (`string`)
- `decision` (`BET | NO_BET | ERROR`)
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
- `strategy_summary.source_path` (`string | null`)
- `data_version` (`string`)
- `snapshot_at` (`string`)
- `single_race_preset` (`string | null`) — 単体レース最適化時の UI プリセット。旧データ・長期運用時は `null`

### 4.7 `GET /api/races/{race_id}/prediction/latest`

- 用途: 直近成功予測の復元取得（プロセス内に無い場合は `VANGUARD_PREDICTION_SNAPSHOTS_DIR` 配下の JSON から読み込む）
- response: `200 OK`（`LatestPredictionResponse`。ジョブ成功時の `PredictionResultPayload` と同一形状）
  - トップレベル: `race_id`, `prediction_version`, `generated_at`, `data_version`, `snapshot_at`, `fallback_used`, `computed_minutes_before`, `applied_minutes_before`, `decision`, `no_bet_reason*` 各種, `tickets`, `reference_tickets`, `bet_recommendation_score`, `bet_recommendation_stars`, `single_race_preset`（`string | null`）
  - `strategy_summary` (`PredictionStrategySummary`): `strategy_name`, `strategy_mode`, `objective_name`, `objective_score`, `n_tickets`, `total_recommended_bet`, `budget_per_race`, `budget_per_day`, `caution_message`, `source_path`, `grade_special_*` 等。v2 Web UI では `grade_special_target` は常に `false`（§9.4.5）
- errors:
  - `404 Not Found`

#### 4.7.1 予測スナップショット — 出馬表時点整合（`entry_snapshot`）

Status: **実装済**（2026-05-29）。UI 正本は `webui-guide.md` §9.10.4。既存 JSON には `entry_snapshot` が無い場合がある（後方互換）。

##### 目的

予測履歴で `prediction_version` を切り替えたとき、フロントが **当該 run の推論に用いた出馬表行** を再表示できるようにする。`GET /api/races/{race_id}` の `entries` は **ライブ DB 正本**（一覧・未予測時・インフラ更新確認用）であり、履歴再現の正本ではない。

##### 追加フィールド（実装済）

`PredictionResultPayload` および `LatestPredictionResponse` のトップレベルに追加する。

| フィールド       | 型                      | 必須                  | 説明                                                                                     |
| ---------------- | ----------------------- | --------------------- | ---------------------------------------------------------------------------------------- |
| `entry_snapshot` | `RaceEntry[]` \| `null` | 新規保存分は **必須** | 予測パイプライン確定時点の全出走馬行。`RaceEntry`（§4.3 `entries[]` 要素）と同一スキーマ |

`RaceEntry` 各要素は §4.3 の `entries[]` と同じ（`bracket_number`, `horse_number`, `horse_name`, `sex`, `age`, `jockey_name`, `trainer_name`, `impost_weight`, `body_weight`, `weight_diff`, `odds`, `popularity`, `finish_position`）。

##### サーバー生成規則

1. `fetch_race_entries` 等で `RaceDetail` を組み立てる。
2. `prediction_service._apply_runtime_snapshot_odds` を適用した **後** の `entries` を deep copy して `entry_snapshot` とする（`applied_minutes_before` と一致）。
3. `snapshot_at`（ISO 8601・予測開始/確定の正本時刻）および既存 `data_version`（`{snapshot_at}#{race_id}`）と整合させる。
4. `write_prediction_snapshot` / ジョブ成功レスポンスの両方に同一 payload を載せる。

##### 既存メタとの関係

| 既存フィールド                                       | 役割（変更なし）                                               |
| ---------------------------------------------------- | -------------------------------------------------------------- |
| `snapshot_at`                                        | run の実行・保存時刻。UI 見出し「最終更新」の正本（§9.10.4）   |
| `data_version`                                       | 監査用世代キー（`snapshot_at#race_id`）                        |
| `computed_minutes_before` / `applied_minutes_before` | 発走前分数・参照オッズ分前（§3.2.1 / `PredictionSourceAudit`） |
| `entry_marks`                                        | 予想列のみ（§9.10.3）。`entry_snapshot` と独立                 |

##### クライアント契約

| 操作                                                | データ源                                                                                                                                     |
| --------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| 履歴 0 件・予測未表示                               | `GET /api/races/{race_id}` → `entries`                                                                                                       |
| `GET .../prediction/{version}` または `latest` 成功 | `entry_snapshot` が非 null なら **表の正本は `entry_snapshot`**。null なら §9.10.4 フォールバック（オッズ再構成 → 不可なら最新 DB + Banner） |
| 見出し括弧「最終更新」                              | 表示中 run の `snapshot_at`（DB `db_data_timestamp` と混同しない）                                                                           |

##### 互換性

- **後方互換**: 旧 JSON に `entry_snapshot` が無い場合はフィールド省略または `null`。404 にしない。
- **前方互換**: 新規保存分から `entry_snapshot` 必須。欠落時は保存処理を失敗させる（実装時にバリデーション追加）。
- OpenAPI / `types:generate:api` は P1 実装 PR と同一バッチで更新する。

#### 4.7.2 単一観測契約 — `OddsObservation`（Phase C / D）

Status: **実装済（Phase C コア）**（2026-05-31）。**Phase D（τ 市場レイヤ）** は段階 2–3 完了（2026-06-01）— Meta live は `artifacts/models/meta_*`（65 特徴・τ 派生列含む）を参照。設計・ロードマップの正本は [`odds-time-pipeline-design.md`](odds-time-pipeline-design.md) §2.1・§5.1・§7。`RaceInferenceCache.odds_observations` に格納し、Meta live・リアルタイム/パイプライン候補・`entry_snapshot` が同一観測を参照する。

##### 目的

1 予測 run・1 出走馬につき、**採用した pre-race 単勝オッズ観測を高々 1 件**に固定し、`entry_snapshot` の `odds`・`applied_minutes_before`・EV / Meta live・ポートフォリオ候補が同一値を参照する（§2.1 定義 1–2）。

##### 論理型（サーバー内部・将来 OpenAPI 化可）

| フィールド               | 型                                  | 必須 | 説明                                                                         |
| ------------------------ | ----------------------------------- | ---- | ---------------------------------------------------------------------------- |
| `odds_value`             | `number`                            | Yes  | 単勝オッズ（倍率）                                                           |
| `minutes_before_start`   | `integer`                           | Yes  | 発走前分数 τ（0 = 発走時点）                                                 |
| `source`                 | `"history"` \| `"anomaly_snapshot"` | Yes  | `odds_win_history` 優先経路 / `odds_anomaly` 分前キー経路                    |
| `data_kbn`               | `string` \| `null`                  | No   | `source=history` のときのみ（`1` 中間・`2` 前日売最終。購入判断は 1/2 のみ） |
| `announcement_timestamp` | `string` \| `null`                  | No   | 監査用（JV 発表時刻が取れる場合）                                            |

##### API 表面との対応（現行・C 完了まで）

| 公開フィールド            | 役割                                                                  |
| ------------------------- | --------------------------------------------------------------------- |
| `applied_minutes_before`  | run 全体の τ（全馬同一キーで採用した分前。履歴欠損時は anomaly 分前） |
| `entry_snapshot[].odds`   | 馬ごとの `odds_value`（適用後）                                       |
| `computed_minutes_before` | **別概念** — 予測ボタン押下瞬間の発走まで残り（混同禁止）             |

C 実装時: `_apply_runtime_snapshot_odds` の解決結果を `OddsObservation` として推論キャッシュに載せ、Meta live・`single_race_opt` 入力へ配線する。Stage1 DB 特徴は当面変更しない（同設計書 §2.1 定義 4）。

##### データ取得境界

- pre-race 履歴: `odds_win_history` で **`data_kbn IN ('1','2')`** のみ（確定・最終 4/5/3 等は購入判断に使わない）。
- フォールバック: `race_entries.odds_anomaly` の分前スナップショット（[`docs_jvstable/operations/realtime.md`](../../docs_jvstable/operations/realtime.md) の `snapshots` / `snapshot_minutes_before`）。

##### 完了ゲート（C）

- 同一 run で `PredictionSourceAudit` の参照オッズ表示と `entry_snapshot` オッズ列が一致する。
- EV・`meta_live_features`・リアルタイム候補生成が **同一 `odds_value` 集合**を使う（§2.1 定義 2）。

### 4.8 `GET /api/races/{race_id}/prediction/snapshots`

- 用途: **PRO** 向け — ディスクに保存済みの予測スナップショット一覧（`generated_at` 降順）。v3 `PredictionTimelinePanel` の履歴一覧用
- 保存先: `VANGUARD_PREDICTION_SNAPSHOTS_DIR`（既定 `var/predictions/{race_id}/{prediction_version}.json`）
- response: `200 OK` — `PredictionSnapshotListItem[]`
  - 必須: `prediction_version`, `generated_at`, `snapshot_at`, `decision`, `strategy_mode`, `single_race_preset`
  - 拡張（2026-05-26）: `pro_race_tactic`, `purchase_status`（常に `null`）, `total_recommended_bet`, `ticket_count`, `is_adopted`（採用 run は `true`）
  - 後方互換: 旧 PLAY スナップショットは `session_mode=play` を含みうる（読込のみ・新規保存は `pro`）

### 4.8.1 PRO 採用予測

- 正本: `var/predictions/{race_id}/adopted.json` — `race_id`, `prediction_version`, `adopted_at`, `source`（`auto` | `manual`）
- **自動採用**: PRO で BET 予測スナップショット保存時に当該 `prediction_version` を採用する（NO_BET は採用を変更しない）
- `GET /api/races/{race_id}/prediction/adopted` — `200` / `404 ADOPTED_PREDICTION_NOT_FOUND`
- `PUT /api/races/{race_id}/prediction/adopted` — body `{ "prediction_version": "..." }`。`400 INVALID_ADOPTED_PREDICTION`（版が存在しない）
- `DELETE /api/races/{race_id}/prediction/adopted` — 採用解除。`200 { "cleared": true }` / `404 ADOPTED_PREDICTION_NOT_FOUND`
- UI 既定表示: URL `pv` 省略時は **採用版**（未設定時は最新 run）。`POST .../prediction/evaluate` の `prediction_version` 省略時も採用版を優先する

### 4.8.2 レース運用ステータス（一覧）

- `GET /api/races/operational-status?date=YYYY-MM-DD`
- response: `RaceOperationalStatusItem[]` — `has_prediction`, `snapshot_count`, `adopted_prediction_version`, `evaluation_outcome`（`hit` | `miss` | 省略）
- 後方互換: レスポンスの `purchase_status` / `purchase_prediction_version` は旧 PLAY データ用に残置（新規は常に `null`）

### 4.9 `GET /api/races/{race_id}/prediction/{prediction_version}`

- 用途: **PRO** 向け — 予測バージョン指定取得（メモリに無い場合は `var/predictions/` の JSON から読み込む）
- response: `200 OK`（`latest` と同一スキーマ）
- errors:
  - `404 Not Found`

### 4.9.1 予測履歴削除（PRO）

- 用途: v3 `PredictionTimelinePanel` から当該レースのスナップショット JSON を削除する
- **1 件削除**:
  - `DELETE /api/races/{race_id}/prediction/{prediction_version}`
  - `POST /api/races/{race_id}/prediction/{prediction_version}/delete` — DELETE 非対応プロキシ（Next.js 等）向け
- **全削除**:
  - `DELETE /api/races/{race_id}/prediction/snapshots`
  - `POST /api/races/{race_id}/prediction/snapshots/delete`
- response: `200 OK` — `PredictionSnapshotDeleteResponse`（`race_id`, `deleted_count`, `deleted_versions[]`）
- errors:
  - `404 Not Found` — `PREDICTION_NOT_FOUND`（1 件削除で対象版が無い）
  - `400 Bad Request` — `INVALID_PREDICTION_VERSION`（版 ID 形式不正）

### 4.10 `POST /api/races/{race_id}/prediction/evaluate`

- 用途: 保存済み **BET** 予測の `tickets` を DB の確定払戻（`payouts`）と突合せし、払戻・損益・回収率を返す（UI 評価モード）
- request body: `EvaluatePredictionRequest`（JSON、省略可）— `prediction_version`（`string | null`）。省略時は当該レースの **採用予測**（未設定時は直近 run）を評価する
- response: `200 OK` — `PredictionEvaluationResponse`（`total_stake_jpy`, `total_return_jpy`, `total_profit_jpy`, `recovery_rate`, `tickets` 各 `EvaluatedTicketResult`）
- errors:
  - `404 Not Found` — `PREDICTION_NOT_FOUND` / `PAYOUTS_NOT_FOUND`（当該レースの払戻行が 1 件も無い場合）
  - `400 Bad Request` — `EVALUATION_NOT_APPLICABLE` / `RACE_MISMATCH`（チケット 0 件・監査上 NO_BET・レース不一致）

**返還・取消の現行境界（2026-07-17）**:

- 過去検証では `settlement_refund.py` が返還券を `profit=0` として分離する。
- 本 API は払戻表だけを参照し、取消馬・全額返還の情報を取得しない。返還対象を通常の外れとして評価する可能性がある。
- 本番評価へ接続する前に、券種別の返還規則、枠連の枠番変換、全額返還の正式データ源を決めること。
- 未確定のまま返還判定を推測して本番評価へ追加しないこと。

### 4.11 廃止 REST: `single-race-options` / `single-race-ui-overrides`（**ルート未登録**）

**現行実装（2026-06）**: `GET /api/predictions/single-race-options` および `GET/PUT /api/predictions/single-race-ui-overrides` は **FastAPI ルート未登録**。認証後の呼び出しは **404 Not Found** となる（`main.py` にハンドラなし）。

- **設計上の廃止意図**: legacy UI 用プリセット REST は Stage 4 以降不要。本番 UI は `/` のみ（[`webui-guide.md`](webui-guide.md) §1.1.4）。
- **存続する経路**: PRO 戦術は `POST /api/races/{race_id}/predict` の `pro_race_tactic` / 内部 `strategy_mode=single_race_opt` で実行する（REST プリセット取得とは分離）。
- **将来**: 410 `SINGLE_RACE_OPT_RETIRED` を返す専用ハンドラを追加する場合は本節と OpenAPI を同時更新する。

### 4.12 `GET /api/monitoring/weekly/progress` / `GET /api/monitoring/weekly/latest`

- 用途: 週次運用 JSON（`artifacts/monitoring/mvp_weekly/`）の閲覧
- response: `200 OK`（要約または週次サマリオブジェクト）。ファイル未整備時は `404` 等になり得る
- 関連: `GET /api/monitoring/weekly/recent-actions` · `GET /api/monitoring/weekly/rolling-history` — 同上データ源
- `recent-actions`: 直近 **最大 5 週**の推奨アクション行（`action` · `reason` · `recommended_bet_size_scale` · `guardrail_*`）。Dev UI 正本は [`webui-guide.md`](webui-guide.md) §9.12.8（`V2WeeklyRecentActionsCard`）。`/` は最新 1 週の要約のみ
- `latest`: 最新週 JSON。CG-1 今週増分は `n_bets` と `cg1_count_eligible` から Dev が算出（`parseCg1WeeklyIncrement`）

### 4.12.1 `GET /api/monitoring/performance`

- 用途: 性能ダッシュボード用の集約 JSON（Forward Ops 横断サマリ）。UI 正本は [`webui-guide.md`](webui-guide.md) §9.12 · 詳細設計は [`performance-dashboard-design.md`](performance-dashboard-design.md)
- データ源: オフライン生成 `artifacts/monitoring/performance_dashboard.json`（`uv run task analysis:build-performance-dashboard`）
- response: `200 OK` — 検証期間、プリセット別成績、券種別成績、予測順位別、ベースライン比較、`pro_summary`（Pro ホーム向け verdict のみ）、監査メタ（設計正本 §15.1 MVP スコープ）。未生成時は `404`
- **Phase 1（Perf-1）**: 本 endpoint は不要だった。既存 §4.12 weekly API のみで Dev 券種別表を実装した
- **Phase 2（Perf-2）**: 本 endpoint を実装。4 プリセット比較のうち本番運用のみ Forward Ops 実績、残りは `available: false`（バックテスト artifact 待ち）

### 4.13 PLAY セッション API（**廃止 — 2026-06-04**）

**Status**: **削除済**（commit `393209c`）。`/api/play/sessions/*` および PLAY 専用予測読取・purchase/pass は OpenAPI から除去した。

- 旧仕様の正本は Git 履歴および [PLAY 廃止証跡](../analysis/evidence/play_mode_removal_20260604.md) を参照する。
- 旧 `var/play_mode/{session_id}/` 配下の JSON は admin / local purge で削除可能（ランタイム正本ではなくなった）。
- 勝負相当の体験は **`pro_race_tactic=focus`**（利益最大 · §4.5）に集約する。

### 4.14 ポートフォリオ予算・mutation API（P17 Stage 1 + follow-up 2026-05-26）

- 用途: PRO 予算設定の参照、変更影響プレビュー、2 段階確定（Vol.VI §04）
- `GET /api/portfolio/budget`:
  - response: `200 OK` — `PortfolioBudgetSnapshot`（有効値: `budget_profile` + `active_overrides` マージ）
  - 主要フィールド: `kelly_bankroll_jpy`, `max_bet_per_race_jpy`, `max_bet_per_day_jpy`, `staking_mode`（budget_profile 参照）, `effective_staking_mode`（週次ガードレール適用後 · Dev 内部理由ラベルの読み替えに使用）, `guardrail_multiplier`（**0=購入停止の正本信号**）, `has_runtime_override`, `temporary_guardrail_until`, `temporary_bet_size_scale`, `budget_profile_path`, `runtime_override_path`, `pro_race_tactic_budget_caps`, `pro_race_tactic_streak_reference`（UI-19 正式表示 · 過去検証の連敗指標）
  - **I3 ガードレール契約（R-i3-001 · AUD-30 2026-06-20/21 · 2026-08-14 追記）**: 監視上の「停止相当」は **`guardrail_multiplier=0`（would-apply）** で表す。`apply_combined_guardrail_multiplier` が `staking_mode=halt` を併記するのは下流互換の派生である。**週次の見送り率監査**（`race_decision` / `no_bet_rate`）には前週 stop/shrink 乗数を **載せない**（`build_weekly_portfolio_health_audit_context` · 自己ラッチ防止）。**本番ライブ**でも週次乗数は賭け金に適用しない（`apply_runtime_bet_size_override` は手動 `temporary_bet_size_scale` のみ）。UI は監視乗数と live 購入停止を混同しない（AUD-30 Phase 2）。
- `POST /api/portfolio/mutation/preview`:
  - request body: `mutation_kind` (`parameter_change | bankroll_adjustment | temporary_guardrail`) と種別に応じたフィールド（`temporary_guardrail` では `temporary_until`・`bet_size_scale` 必須）
  - **before 計算の正本**: 有効予算（§6.3 予算レイヤ参照）。Stage 1 時点の `budget_profile` のみ読込から follow-up で変更
  - **副作用**: `VANGUARD_PORTFOLIO_MUTATION_PREVIEW_DIR` 配下に preview レコードを書込（TTL 1 時間）
  - response: `200 OK` — 必須開示 3 項目、`kelly_bankroll_before_jpy` / `kelly_bankroll_after_jpy`、`preview_hash`
  - errors: 書込先が read-only の場合は **500**（Docker で `artifacts/` に書こうとした場合。§6.3.5 参照）
- `POST /api/portfolio/mutation/commit`:
  - request body: `preview_hash`（必須）・`mutation_kind`
  - response: `200 OK` — `runtime_override_path`（既定: `var/portfolio_runtime/active_overrides.toml`）
  - errors: `422 Unprocessable Content` — `preview_hash` 省略・不一致・期限切れ
  - **消費**: commit 成功時に preview レコードを **削除**する。同一 `preview_hash` の二重 commit は **422**（R-idemp-001）
- `GET /api/portfolio/weekly-kelly-sync` — 週次 Kelly 同期状態（`WeeklyKellySyncInfo`）
- `GET /api/portfolio/auto-halt/monitoring` — auto-halt 監視スナップショット
- `POST /api/portfolio/auto-halt/release` — auto-halt 解除（管理者操作）
- `GET/POST /api/portfolio/discretionary-budget/*` — 裁量予算 vessel（§6.3 · [`portfolio-budget.md`](portfolio-budget.md)）

詳細契約は §6.3 を参照。UI 仕様は [`webui-guide.md`](webui-guide.md) §9.4。

### 4.15 その他 API（索引）

実装ルーターと OpenAPI の正本。本文未詳述の endpoint はここから辿る。

| プレフィックス                    | 用途                                                | 認証  |
| --------------------------------- | --------------------------------------------------- | ----- |
| `/api/me`                         | 利用者プロファイル                                  | 要    |
| `/api/admin/users`                | 利用者承認・ロール・履歴 purge                      | admin |
| `/api/admin/prediction-history`   | 全ユーザー予測履歴 purge                            | admin |
| `/api/dev/*`                      | Dev UI 検査・dry-run（`VANGUARD_DEV_UI_ENABLED=1`） | 要    |
| `/api/release-b/experimental/*`   | Release B 実験レーン                                | 要    |
| `/api/v2/dashboard/breaker-state` | サーキットブレーカー状態                            | 要    |
| `/api/races/operational-status`   | レース運用ステータス一覧                            | 要    |

### 4.16 サーキットブレーカー — `GET /api/v2/dashboard/breaker-state`

**Status**: **実装済**（Phase T U4 · 2026-06-11 **monitor_only クローズ**）。  
**実装型**: `src/vanguard/models/circuit_breaker_state.py` — `BreakerStateResponse`（OpenAPI 正本）。  
**UI 表示**: [`performance-dashboard-design.md`](performance-dashboard-design.md) §15.3。

#### 運用モード（monitor_only）

| 項目                              | 値                                                    |
| --------------------------------- | ----------------------------------------------------- |
| `recommended_implementation_mode` | `'monitor_only'`（固定）                              |
| `auto_switch_enabled`             | `false`（固定） — **自動プリセット切替は行わない**    |
| `breaker_state.status`            | `'design_adopted_monitor_only_auto_switch_deferred'`  |
| 閾値正本                          | `registered_threshold_version: 'u4_cb_thresholds_v2'` |

**auto_halt** · 手動 kill switch は **別系統**（別 API · 別監査ログ）。本 endpoint は **運用状態の可視化** が主目的である。

**emitter 状態ファイル（fail-safe）**: `var/monitoring/circuit_breaker_emitter_state.json` の読込に失敗した場合（欠損・破損・JSON パース失敗）は **`last_current_state=DEEP`** の保守側状態へ倒す（fail-open 禁止 · R-ops-001）。実装: `circuit_breaker_state_service._load_emitter_state`。

#### リクエスト

- **GET** `/api/v2/dashboard/breaker-state`
- 認証: 既存ダッシュボード API と同一（`X-Vanguard-Auth`）
- キャッシュ: 推奨なし（運用状態は常に最新）

#### レスポンス（`BreakerStateResponse`）

| フィールド                        | 型                                                         | 説明                                              |
| --------------------------------- | ---------------------------------------------------------- | ------------------------------------------------- |
| `breaker_state`                   | `BreakerStatePayload`                                      | 監査対象 JSON 正本（§4.16.2）                     |
| `state_label_ja`                  | `string`                                                   | 日本語ラベル（§4.16.3）                           |
| `severity`                        | `'info' \| 'watch' \| 'defensive' \| 'deep' \| 'recovery'` | 表示強度                                          |
| `reason_summary`                  | `string`                                                   | 平易な理由要約                                    |
| `trigger_distance_gauges`         | `TriggerDistanceGauge[]`                                   | WATCH 用距離ゲージ（§4.16.4）                     |
| `original_requested_preset`       | `string \| null`                                           | ユーザー選択の保持（**UI ハイライトは使わない**） |
| `effective_preset`                | `string \| 'all_stop' \| null`                             | 退避中の実効プリセット（**UI ハイライト正本**）   |
| `fallback_mode`                   | `'defensive' \| 'deep' \| 'stop' \| 'none'`                | 退避モード                                        |
| `recovery_checklist`              | `RecoveryChecklistItem[]`                                  | 復帰条件（`measured_on` 必須）                    |
| `shadow_comparison_summary`       | `ShadowComparisonSummary`                                  | シャドウ比較                                      |
| `manual_override_status`          | `ManualOverrideStatus \| null`                             | 手動解除状態                                      |
| `auto_switch_enabled`             | `false`                                                    | monitor_only 固定                                 |
| `recommended_implementation_mode` | `'monitor_only'`                                           | 固定                                              |
| `registered_threshold_version`    | `'u4_cb_thresholds_v2'`                                    | 閾値バージョン                                    |
| `post_recovery_cooldown`          | `PostRecoveryCooldownSpec`                                 | 復帰直後クールダウン                              |

**廃止**: `active_preset` — `original_requested_preset` / `effective_preset` の 2 軸のみ。

**命名 v2（旧名禁止）**: `psi_proxy` / `psi_proxy_hit_z_drift` → **`hit_z_drift_proxy`**。閾値セット **`u4_cb_thresholds_v2`**（v1 廃止）。

#### 4.16.1 `RecoveryChecklistItem`

```typescript
type RecoveryChecklistItem = {
  id: string;
  label: string;
  measured_on:
    | "shadow_standard"
    | "shadow_standard_equity"
    | "actual_fallback_stream"
    | "model_input_stream"
    | "registered_trigger_streams";
  threshold?: number | boolean | null;
  current?: number | boolean | null;
  required?: number | boolean | null;
  met: boolean;
  status?: "met" | "not_met" | "insufficient_observation" | "not_available";
};
```

復帰承認（`RECOVERY_PENDING` → `NORMAL`）では、チェックリストに加え **`all_triggers_below_fire_threshold`**（`measured_on: registered_trigger_streams`）が必須。承認直後は `post_recovery_cooldown`（既定 10 買い目）で同一 ticket/race の再発火を抑制する。**自動復帰禁止**（ヒステリシス）。

**monitor_only 実装差（2026-07-17）**:

- 監視用の再生処理は条件成立後に状態を自動で `NORMAL` へ戻す。手動復帰 API は未実装である。
- `cooldown_unit="races"` も内部の買い目番号で残数を計算しており、レース単位との一致を保証しない。
- API は復帰後クールダウンの設定値を返すが、現在の残数は返さない。
- 上記は表示・監査上の差である。`monitor_only` のため、実際の戦術や購入額は自動変更しない。

#### 4.16.2 `breaker_state` 監査フィールド（`BreakerStatePayload`）

PRO コンフィグ・プリセット設定と同列の監査対象。

- `current_state` / `previous_state` — `NORMAL` \| `WATCH` \| `DEFENSIVE` \| `DEEP` \| `RECOVERY_PENDING`
- `transition_reason` / `trigger_id` / `trigger_values`
- `thresholds` / `registered_threshold_version` / `config_hash`
- `cause_type` / `selected_fallback` / `fallback_candidates`
- `suppressed_presets` / `applied_caps`
- `recovery_conditions` / `recovery_condition_status`
- `manual_override` / `manual_override_reason`
- `shadow_results` / `audit_log_id`
- `daily_loss_jpy_scale_note` — 本番想定日次露出 100,000 円規模で fire=-50,000 円（monitor_only で再校正）

登録トリガー（v2）: `rolling_50_hit_z` · `rolling_50_roi` · `rolling_100_dd` · `daily_loss_jpy` · `consecutive_losses` · **`hit_z_drift_proxy`**（特徴量 PSI ではない）。

`rolling_50_hit_z` は **固定基準率 7.9%** · `uses_predicted_probability=false` · 必須入力は `actual_hit` のみ。

#### 4.16.3 状態ラベル

| `current_state`    | `state_label_ja` | `severity` |
| ------------------ | ---------------- | ---------- |
| `NORMAL`           | 通常運用         | info       |
| `WATCH`            | 警戒監視中       | watch      |
| `DEFENSIVE`        | 守備運転中       | defensive  |
| `DEEP`             | 深退避中         | deep       |
| `RECOVERY_PENDING` | 復帰判定中       | recovery   |

#### 4.16.4 WATCH — トリガー距離ゲージ

`trigger_distance_gauges[]`: `trigger_id` · `metric` · `value` · `fire_threshold` · **`distance_pct`**（1=余裕、0=発火）· `eligible` · `status`（`insufficient_observation` / `missing_required_inputs` 等）。

#### 4.16.5 復帰閾値（発火との差）

| 指標             | measured_on            |   発火 |            復帰 |
| ---------------- | ---------------------- | -----: | --------------: |
| hit-z (50点)     | shadow_standard        | < -2.0 |          > -1.0 |
| ROI (50点)       | shadow_standard        | < 0.75 |          > 0.85 |
| DD (100点)       | shadow_standard_equity |  < -8% |           > -4% |
| hit-z drift 代理 | shadow_standard        | > 0.20 |          < 0.10 |
| 退避観察         | actual_fallback_stream | 即時可 | 30 買い目経過後 |

#### 4.16.6 証跡・履歴設計

| 種別                       | 参照                                                                                                                                                                                |
| -------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| monitor_only クローズ      | [`phase_t_u4_circuit_breaker_monitor_only_close_20260611.md`](../analysis/evidence/phase_t_u4_circuit_breaker_monitor_only_close_20260611.md)                                       |
| 設計証跡                   | [`phase_t_u4_circuit_breaker_design_20260611.md`](../analysis/evidence/phase_t_u4_circuit_breaker_design_20260611.md)                                                               |
| 運用バックログ（宿題台帳） | [`history/design/phase_t_u4/phase_t_u4_circuit_breaker_monitor_only_backlog_20260611.md`](../history/design/phase_t_u4/phase_t_u4_circuit_breaker_monitor_only_backlog_20260611.md) |
| 設計ドラフト（アーカイブ） | [`history/design/phase_t_u4/`](../history/design/phase_t_u4/)                                                                                                                       |

再実行（設計監査）: `uv run task analysis:run-phase-t-u4-circuit-breaker-design`

## 5. I/O 詳細契約

### 5.1 データ世代情報

`refresh` / `predict` / `prediction*` は以下を必須で返すこと。

- `data_version` (`string`)
- `snapshot_at` (`string`, ISO 8601 datetime)

補足: 汎用フィールド `source`（例: `db_live`）は **現行の予測 REST レスポンス型には含まれない**。週次サマリ等の別 JSON で `source` キーが現れる場合がある。

### 5.2 レース判定状態（見送り機構）

`decision=NO_BET` は **監査・週次見送り率** 用の内部判定である。Operator 画面は「見送り」と出さず、分析信頼度・勝負度の星で判断する（§5.5 · `webui-guide.md` LAYER 01）。

予測結果は次を必須で持つこと。

- `decision`: `BET | NO_BET | ERROR`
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
- `bet_recommendation_score` (`integer`, 0〜100)
- `bet_recommendation_stars` (`integer`, 0〜5)
- `realtime_ml_diagnostics` (`object`) — §5.6 を参照

初期 reason code:

- `EV_BELOW_THRESHOLD`
- `ODDS_UNAVAILABLE`
- `EMPTY_ENTRIES`
- `WIN_EV_BELOW_THRESHOLD`
- `SHOW_EV_BELOW_THRESHOLD`
- `WIDE_EV_BELOW_THRESHOLD`
- `FRAME_QUINELLA_EV_BELOW_THRESHOLD`
- `QUINELLA_EV_BELOW_THRESHOLD`
- `EXACTA_EV_BELOW_THRESHOLD`
- `TRIO_EV_BELOW_THRESHOLD`
- `TRIFECTA_EV_BELOW_THRESHOLD`
- `FALLBACK_CIRCUIT_OPEN`

### 5.3 `PredictionTicket` 契約

- `race_id` (`string`)
- `horse_number` (`integer`)
- `horse_name` (`string`)
- `horse_number_2` (`integer | null`)
- `horse_name_2` (`string | null`)
- `horse_number_3` (`integer | null`) — 三連系
- `horse_name_3` (`string | null`)
- `bet_type` (`win | show | wide | frame_quinella | quinella | exacta | trio | trifecta`)
- `confidence` (`number`, 0.0-1.0)
- `expected_return_index` (`number`)
- `recommended_bet_unit` (`integer`, 最小 100)
- `reason` (`string`)

表示契約:

1. `wide`/`quinella` は `A番 馬名A - B番 馬名B`
2. `frame_quinella` は **枠番**を用いた「X枠 … Y枠」系（馬番表示にしない）
3. `exacta` は `A番 馬名A -> B番 馬名B`
4. `trio`/`trifecta` は 3 頭分の馬番・馬名を用いた組み合わせ表示とする
5. 単勝/複勝は `A番 馬名A`

#### 5.3.1 JRA 8 券種と API `bet_type`・DB キー（対応表）

**現行 API / OpenAPI** の `PredictionTicket.bet_type` は **8 値**（下表「API `bet_type`」列）。**枠連**は `frame_quinella` として**列挙に含まれる**。`portfolio_simulator` は **`w_frame_quinella > 0` かつ `bracket_number` 充足時**に枠連候補を生成する。**本番正本** `artifacts/portfolio_opt/best_portfolio_config.toml` では **2026-04-11** 時点で **`w_frame_quinella = 0.12`**（他券種との生重みは `_normalize_weights` で正規化）を採用している。`PortfolioParams` のモデル既定は `0.0` であり、TOML 未設定環境では枠連は出ない。

| JRA（日本語） | API `bet_type`       | `payouts.payout_type`                                             | `odds.odds_type`（参考）                                                         |
| ------------- | -------------------- | ----------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| 単勝          | `win`                | `win`                                                             | `win`                                                                            |
| 複勝          | `show`               | `place`                                                           | `place`                                                                          |
| **枠連**      | **`frame_quinella`** | **`quinella_bracket`**                                            | **`quinella_bracket`**（枠番ペア）                                               |
| 馬連          | `quinella`           | `quinella`（および JV 側 `umaren` 等の別名は `data_loader` 正本） | `quinella`                                                                       |
| ワイド        | `wide`               | `wide`                                                            | `wide`                                                                           |
| 馬単          | `exacta`             | `exacta`                                                          | `exacta`                                                                         |
| 三連複        | `trio`               | `trio`                                                            | **本テーブルには通常投入しない**（`docs_jvstable/database/tables-odds.md` 正本） |
| 三連単        | `trifecta`           | `trifecta`                                                        | 同上                                                                             |

**命名の理由（枠連）**: 馬連が API 上 `quinella` を占有しているため、**別キー**が必要である。DB・JV 系の慣習名 **`quinella_bracket`**（払戻・オッズ・`post_ticket_pools`）と 1 対 1 で対応させる API 値として、**`frame_quinella`**（枠＝ bracket、連勝式の quinella 型）を第一候補とする。実装 PR 前に別名へ変える場合は本表と `future-work-track.md` §4 を同時更新すること。

**チケット上の番号の意味（枠連）**: `frame_quinella` では `horse_number` / `horse_number_2` は **枠番**（1〜8 等）とし、**馬番ではない**。表示は「X枠 … Y枠」系とする。

**証跡**: DB 実測とローダギャップは [`docs/analysis/evidence/p42_t2_frame_quinella_db_survey_20260410.md`](../analysis/evidence/p42_t2_frame_quinella_db_survey_20260410.md)。評価 API は `payout_type=quinella_bracket` を `frame_quinella` チケットに突合せ可能である。

#### 5.3.2 枠連（`frame_quinella`）実装進捗と残タスク

本節は **P4-2 / `future-work-track.md` §4** と整合する要約である。キューの正本は **`docs/spec/future-work-track.md` §4**、DB・ローダの実測は **`docs/analysis/evidence/p42_t2_frame_quinella_db_survey_20260410.md`**、執行・オフラインシミュの補足は **`docs/spec/optimization-design.md` §4.1** とする。

**実装済み（T2-2・契約・UI）**: `BetType` 8 値・`NoBetReasonCode`・OpenAPI・`bet-types.ts`・§5.2 / §5.3 列挙・評価の `payout_type=quinella_bracket` と `frame_quinella` の突合せ。

**実装済み（T2-3・候補・オッズ・シミュレーション）**:

- 枠連候補: `portfolio_simulator`（`bracket_number` マージは週次パイプライン等で供給）
- 枠連オッズ: `data_loader.load_quinella_bracket_odds`、予測の `race_date` 範囲でまとめて取る **`load_quinella_bracket_odds_for_prediction_dataframe`**（週次券種別監査）および **`load_quinella_bracket_odds_for_prediction_csvs`**（`portfolio_optimizer`・`portfolio_simulator` CLI・`portfolio_repro_runner`・`domain_guard_evaluator`・`run_m3_calibration_optimization` の legacy 比較など）
- `simulate_window` / `simulate_windows` の **`quinella_bracket_odds`** への受け渡し（欠損時は従来の単勝由来近似へフォールバック）

**実装済み（T2-5 の一部・払戻・決済文言）**: `load_quinella_bracket_payouts`（枠番ペア・馬連ローダと同形の列）。単レース実験の補助 CSV 説明に **`quinella_bracket`** を明示済み（`optimization-design.md` §6.3）。

**実装済み（推奨スコア・§5.7 と同一実装）**: Plackett-Luce 着順シミュレーションでの枠連的中は **1・2 着馬番→出馬表の馬番→枠写像**で判定する。**枠連チケットの番号は枠番**のため、勝率辞書との「全馬番カバー」判定からは除外する（§5.7 項 2〜3）。

**運用（本番採用・2026-04-11）**: `best_portfolio_config.toml` に **`w_frame_quinella`**・`ev_threshold_frame_quinella`・枠連オッズ帯・`frame_quinella_pair_topk`・`tau_frame_quinella` を追加済みである。限定リリース時の枠連枚数既定は **`VANGUARD_LIMITED_RELEASE_MAX_FRAME_QUINELLA_TICKETS`（既定 1）** とする（`prediction_service`）。

**残タスク（概要）**:

- ~~**T2-4b（オフラインコア）**~~: **完了**（2026-04-11）— `portfolio_optimizer` が枠連を Optuna 探索に含め、`portfolio_trials.csv` に窓×券種の監査列を付与する。`portfolio_repro_runner` が CSV から平面パラメータを復元する。~~**T2-4b（正本用語）**~~: **主要 spec は 8 `BetType` に整合済み**（`future-work-track.md` §4.0a）。**`bet_recommendation_score` は本節 §5.7 どおり 8 券種・枠連写像込みで実装済み**である
- **T2-5 任意の残り**: M3 校正データセット（`build_m3_calibration_dataset`）への枠連列・週次 `train_all` への接続
- ~~**T2-6b**~~: **完了**（2026-04-11）— 当面 **`-0.20` / `-0.30`** 維持と、帯変更時の合議・spec 同期手順は [`p42_t2_6b_adoption_gate_numeric_closure_20260411.md`](../analysis/evidence/p42_t2_6b_adoption_gate_numeric_closure_20260411.md) を正本とする（`future-work-track.md` §4.3）
- ~~**T2-7**~~: **完了**（2026-04-11）— 個票は不要。週次 `metrics_by_bet_type`・多週 shadow（`operations-guide.md` §3.6）と `results-history.md` §6.3 を正本とする（`p42_t2_7_frame_quinella_monitoring_closure_20260411.md`）

### 5.4 UI フォールバック規約

1. `refresh` 失敗時でも `allow_fallback=true` で `predict` 実行可能とする
2. `predict` 成功レスポンスに `fallback_used` を必須とする
3. UI は `fallback_used=true` を明示表示する
4. 監査用に `data_version` を必須返却する

### 5.5 Operator 表示規約（星判断 · 2026-08-18）

正本 UI は `webui-guide.md` LAYER 01 / §5.2。合議: [`advisory_stars_ui_council_minutes_20260818.md`](../analysis/evidence/advisory_stars_ui_council_minutes_20260818.md)。

1. Operator 画面に `decision` の **購入推奨 / 見送り Badge を出さない**。主表示は **分析信頼度** と **勝負度** の星である
2. 差不足・期待値不足などソフトゲートで `decision=NO_BET` でも、`reference_tickets` があれば **推奨馬券** として出し、勝負度は参考買い目から算出する（監査の `decision` は残す）
3. 新馬・特徴欠損・購入停止・サーキット・オッズなし・出馬なし・日次予算上限は **分析できない** とする。推奨馬券は出さず、勝負度は 0 である
4. `no_bet_reason` / 券種別理由は **Dev と週次監査** 用に残す。Operator では出さない
5. EV ゲート系の Dev 文言は **「優位性が低い」** を用いる（`NO_BET_REASON_LABELS` / `no-bet-labels.ts`）。旧「弱い」表記は禁止。スナップショット読込時は `refresh_no_bet_display_labels()` で再生成する

### 5.6 `RealtimeMlDiagnostics` 契約（リアルタイム ML 診断）

`PredictionResultPayload` および `LatestPredictionResponse`（成功ジョブの `result` を含む）に **`realtime_ml_diagnostics`** を含める。運用者が「リアルタイム ML が使えなかった理由」を UI や JSON で確認できることを目的とする。

フィールド:

| フィールド               | 型               | 意味                                                                       |
| ------------------------ | ---------------- | -------------------------------------------------------------------------- |
| `attempted`              | `boolean`        | 当該予測リクエストでリアルタイム ML 推論を実行したか                       |
| `success`                | `boolean`        | `attempted=true` のとき、購入候補チケットの生成まで成功したか              |
| `failure_code`           | `string \| null` | 失敗時の機械可読コード（成功時または未試行時は `null`）                    |
| `failure_message`        | `string \| null` | UI 表示用の日本語メッセージ（同上）                                        |
| `failure_detail_code`    | `string \| null` | `failure_code` を細分化する補足コード（例: `empty_features` 時の DB 状況） |
| `failure_detail_message` | `string \| null` | 補足の日本語説明。UI では `failure_message` の直下に表示する               |

セマンティクス:

1. **`VANGUARD_UI_PREDICTION_MODE=pipeline_first`** でパイプラインから候補が得られた場合、リアルタイム ML は試行しないため、通常 **`attempted=false`** のままである。
2. **`realtime_first`** では先にリアルタイムを試すため、通常 **`attempted=true`** である。失敗後にパイプラインやオッズ近似へ落ちても、**失敗時の `failure_code` / `failure_message` は保持**され、採用ソースと独立して参照できる。
3. 推論エンジンは成功してもポートフォリオのオッズ帯・スリッページ等でチケットが 0 件になる場合があり、そのときは `success=false` と `empty_ticket_candidates` 等になり得る。

`failure_code` の主な値（拡張され得る）:

| コード                        | 想定原因の概要                                  |
| ----------------------------- | ----------------------------------------------- |
| `engine_unavailable`          | `stage1_model.joblib` 未配置・読込失敗など      |
| `feature_build_failed`        | 特徴量生成中の例外（DB・出走データなど）        |
| `empty_features`              | 特徴量 DataFrame が空                           |
| `inference_failed`            | `predict_proba` 等の推論例外                    |
| `empty_predictions`           | 推論結果の馬番リストが空                        |
| `prediction_sum_non_positive` | 推論確率の合計が正でない                        |
| `no_valid_odds_runners`       | 有効な単勝オッズがなく候補を構成できない        |
| `empty_ticket_candidates`     | 推論は通ったが券種・オッズ帯制約でチケット 0 件 |

`failure_code=empty_features` のとき、`failure_detail_*` には **推論用 `race_entries` 集計** に基づく次のいずれかが載り得る（拡張され得る）。

| `failure_detail_code`                     | 想定原因の概要                                                                        |
| ----------------------------------------- | ------------------------------------------------------------------------------------- |
| `races_row_missing`                       | `races` に当該 `race_id` が無い                                                       |
| `race_entries_empty`                      | `race_entries` に当該レースの行が無い                                                 |
| `data_division_mismatch`                  | 取消・例外を除く出走はあるが、推論クエリが参照する `data_division` に合致する行が無い |
| `all_entries_cancelled`                   | 全頭が取消扱いのため対象外                                                            |
| `entries_excluded_by_exception_or_filter` | `exception_cd` 等で全頭が対象外                                                       |
| `feature_pipeline_empty`                  | `fetch` 後パイプラインで特徴量 0 行（稀）                                             |
| `diagnosis_query_failed`                  | 空振り理由の DB 診断クエリ自体が失敗                                                  |

OpenAPI 上の正本は `/openapi.json` の `RealtimeMlDiagnostics` スキーマとする。

### 5.7 勝負度（`bet_recommendation_score` / `bet_recommendation_stars`）

`PredictionResultPayload` および `LatestPredictionResponse`（成功ジョブの `result` を含む）に、レース単位の推奨強さを表す次を含める。

| フィールド                 | 型        | 意味                                                                                                                                              |
| -------------------------- | --------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| `bet_recommendation_score` | `integer` | **0〜100**。表示用チケット（BET の採用券、または差・期待値ゲート時の参考買い目）があるときに算出する総合スコア。分析できないときは **0** である。 |
| `bet_recommendation_stars` | `integer` | **0〜5**。`bet_recommendation_score` を 20 点幅で量子化した UI 用の段階（1〜20→1 … 81〜100→5）。分析できないときは **0** である。                 |

算出の概要（詳細はサーバー実装 `prediction_service._compute_bet_recommendation_rating` を正とする）:

1. **期待利益・ばらつき・少なくとも1枚的中確率**を 0〜1 に正規化し、重み付きで合成したうえで内部スケール（1〜5）へ写像し、100 点化する。
2. **着順の結合**は Plackett-Luce を用い、モンテカルロで合計損益の平均・標準偏差および的中有無を推定する。**枠連**はシミュレーション着順の 1・2 着**馬番**を出馬表の **馬番→枠番**で写し、チケットの枠番ペア（順不同）と突合せる。
3. **勝率（周辺）のソース**: リアルタイム ML で当該リクエストの候補が生成された場合は **ML 出力をレース内で正規化した勝率**、それ以外は **出馬表単勝オッズの逆数正規化**である。チケットの全馬番が辞書に載らない等で Plackett-Luce が使えないときは **券間独立近似**にフォールバックする。**枠連**チケットの番号は枠番のため、上記「全馬番カバー」判定の対象外である。
4. **単勝のみかつ採用馬番が互いに異なる**とき、「少なくとも1枚的中」の確率は排他的和 **min(1, Σp_i)** で厳密化し、期待値・ばらつきは引き続きシミュレーション値とする。
5. **フォールバック経由**（`fallback_used=true` 等で定義される控えめ補正が掛かる場合）は内部スケールを 1 段下げ、星 1 段相当の保守的な補正とする。

**旧スナップショット互換**: JSON に `bet_recommendation_score` が無く `bet_recommendation_stars` のみある場合、サーバーは読み込み時に **星×20** でスコアを補完し得る。

OpenAPI 上の正本は `/openapi.json` の `PredictionResultPayload` / `LatestPredictionResponse` の各フィールド `description` とする。

## 6. PortfolioParams・推論ソース契約

### 6.1 PortfolioParams 統合規約

1. API の購入戦略パラメータは `PortfolioParams` を正本とする
2. パラメータは既定パス `artifacts/portfolio_opt/best_portfolio_config.toml`（ファイル名 `best_portfolio_config.toml`）から読み込む
3. `VANGUARD_PORTFOLIO_CONFIG_PATH` で上書き指定可能とする
4. ファイル未存在時は `PortfolioParams()` 既定値へフォールバックする
5. 購入額は 100 円単位切り捨て、最低 100 円とする
6. 戦略識別子は `portfolio_opt_*` 名前空間を用いる

### 6.2 リアルタイム ML 推論規約

`POST /api/races/{race_id}/predict` は、環境変数 `VANGUARD_UI_PREDICTION_MODE` に応じて **第1ソースと第2ソースの試行順** を切り替える（既定: `realtime_first`）。いずれのモードでも、リアルタイム ML とパイプライン CSV の **両方でチケット候補が得られない** ときにオッズ近似へ落ちる。

#### `realtime_first`（既定）

| 試行順 | ソース           | strategy_name            | 条件                                                                                                                                                                         |
| ------ | ---------------- | ------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1      | リアルタイム ML  | `portfolio_opt_realtime` | `stage1_model.joblib` 等が利用可能かつ特徴量生成・Stage1 推論（＋ **Meta live 可**）から候補が得られる                                                                       |
| 2      | パイプライン CSV | `portfolio_opt_pipeline` | 解決済み `predictions_meta.csv`（`VANGUARD_PIPELINE_PREDICTIONS_PATH` または `VANGUARD_PIPELINE_PREDICTIONS_META_RUN_NAME` 配下の最新）に当該 `race_id` があり候補が得られる |
| 3      | オッズ近似       | `portfolio_opt_fallback` | 上記いずれでも候補が得られない（限定開放モード時は `portfolio_opt_limited`）                                                                                                 |

#### `pipeline_first`

| 試行順 | ソース           | strategy_name            | 条件                                                                         |
| ------ | ---------------- | ------------------------ | ---------------------------------------------------------------------------- |
| 1      | パイプライン CSV | `portfolio_opt_pipeline` | 同上                                                                         |
| 2      | リアルタイム ML  | `portfolio_opt_realtime` | 同上（Stage1→Meta live 可→Portfolio）                                        |
| 3      | オッズ近似       | `portfolio_opt_fallback` | 上記いずれでも候補が得られない（限定開放モード時は `portfolio_opt_limited`） |

`strategy_summary.strategy_name` の `portfolio_opt_realtime` / `portfolio_opt_pipeline` は、**実際に採用した候補** がリアルタイム由来かパイプライン CSV 由来かを表す（オッズ近似採用時は上表のとおり `portfolio_opt_fallback` または `portfolio_opt_limited`）。

#### リアルタイム ML 内部パイプライン

`portfolio_opt_realtime` 採用時、サーバ内部では次の順で候補を構築する（いずれも HTTP 200 のまま、段階失敗は次段へフォールバック）。

1. DB から特徴量構築（`realtime_features`）
2. Stage1 推論（`inference_engine`・`stage1_*` 成果物）
3. Meta live 調整（`meta_inference_engine`・`meta_model.joblib` / `meta_feature_columns.json` / `meta_feature_fill_values.json` が揃う場合のみ。未配置・失敗時は Stage1 のまま）
4. 券種校正・Portfolio 最適化（`prediction_service._build_realtime_candidates`）

#### パイプライン CSV 経路と `predictions_meta.csv` 列

パイプライン CSV 経路は `predictions_meta.csv`（または DL-C1 成果物 `predictions_meta_deploy.csv`）から **Stage1 勝率** を読み、券種候補を構築する。**Meta 調整後の勝率ではない**。同一ファイルに含まれる `pred_return` は Meta R3 walk-forward の回帰出力であり、**パイプライン候補生成には用いない**（`meta_model_runner` 評価専用）。

| 列名                | 生成元                                                    | API パイプライン候補 | 週次 sim / Gate   | Meta R3 学習       | 乖離監査          | 備考                                               |
| ------------------- | --------------------------------------------------------- | -------------------- | ----------------- | ------------------ | ----------------- | -------------------------------------------------- |
| `pred_proba`        | Stage1 walk-forward **OOF**                               | フォールバック       | フォールバック    | 入力特徴           | OOF 基準 vs RT    | `profitability_runner` → `build_meta_dataset` 由来 |
| `pred_proba_deploy` | **`inference_engine.predict_race` 一括再スコア**（DL-C1） | **正本**（既定）     | **正本**（既定）  | **使用しない**     | deploy 基準 vs RT | 列欠損時は `pred_proba` へフォールバック           |
| `pred_return`       | Meta walk-forward 回帰                                    | 不使用               | 不使用            | 学習ターゲット評価 | 対象外            | パイプライン Stage1 入力ではない                   |
| `odds_t30`          | t6 スナップショット                                       | EV フォールバック    | EV フォールバック | 入力特徴           | 対象外            | ライブオッズがあれば `RaceDetail` 側を優先         |

**DL-C1 正本**: [`pipeline_stage1_deploy_rescore_entry_20260613.md`](../analysis/evidence/pipeline_stage1_deploy_rescore_entry_20260613.md) §18。再スコアは **R4 内**（または `analysis:rescore-predictions-meta-deploy` / `ops:dlc1-refresh-weekly-stage1`）。P0 Step 6.5 は **乖離監査のみ**。フラグ: `VANGUARD_PIPELINE_USE_DEPLOY_PROBA` · `VANGUARD_WEEKLY_USE_DEPLOY_PROBA`（いずれも既定 `1`）。

リアルタイム（デプロイ単一モデル + `realtime_features`）と `pred_proba`（OOF + バッチ特徴量）の **勝率ベクトル一致は保証しない**。τ（実行時オッズ）と t6（週次固定）の二系統も維持する。予測種別の表示要件は `webui-guide.md` §3.2.1、監査手順は `operations-guide.md` §5.0・§5.2.2 を正本とする。

失敗時動作:

- モデル未保存・特徴量生成失敗・推論失敗・CSV 欠損などは HTTP エラーにせず、当該モードでの **次の試行順** へ進む（詳細理由はレスポンスの **`realtime_ml_diagnostics`** で取得可能である。§5.6 参照）
- `pipeline_first` でパイプラインが空振りしリアルタイムへ降りた場合は `fallback_used=true` になり得る（`realtime_first` でリアルタイム空振り後にパイプラインを採用した場合も同様）
- レース不存在など契約外の入力は HTTP 4xx とする（全順位を試す前に終了し得る）

推論ソース関連環境変数:

- `VANGUARD_UI_PREDICTION_MODE`: `realtime_first`（既定）または `pipeline_first`
- `VANGUARD_MODELS_DIR`（既定: `artifacts/models`）
- `VANGUARD_PIPELINE_PREDICTIONS_PATH`: パイプライン予測 CSV の明示パス（任意・未指定時は下記 run 名配下の最新を探索）
- `VANGUARD_PIPELINE_PREDICTIONS_META_RUN_NAME`: 自動探索時の `meta_model_runner` の `[run].name` に対応するディレクトリ名（既定: 主レーン `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13`。空文字で `artifacts/meta_model` 全体から最新を探索する旧挙動）
- `VANGUARD_PIPELINE_USE_DEPLOY_PROBA`: `1`（既定）で `pred_proba_deploy` をパイプライン候補の Stage1 正本とする。`0` で walk-forward OOF の `pred_proba` に戻す
- `VANGUARD_WEEKLY_USE_DEPLOY_PROBA`: `1`（既定）で週次 sim / live gate の Stage1 に deploy 列を使用。`0` で OOF のみ。Meta 学習入力は OOF 維持

リアルタイム ML が読み込む成果物の一覧、券種校正のロード条件、差し替え後のキャッシュ破棄手順は **`docs/spec/system-design.md` §9.3** および **`docs/guide/operations-guide.md` §5.1** を正本とする。**パイプライン経路の成果物、ポートフォリオ設定、現行採用 TOML、API 全体としての一体更新方針**は **`docs/guide/operations-guide.md` §5.4** を正本とする。

### 6.3 ポートフォリオ予算・mutation（P17 Stage 1 + follow-up 2026-05-26）

**Status**: 実装済み（Stage 1: 2026-05-26 PR #3 / [`doctrine_integration_P17_stage1_api_20260526.md`](../analysis/evidence/doctrine_integration_P17_stage1_api_20260526.md)。予算読取・effective merge: 2026-05-26 follow-up）。設計凍結は [`webui-guide.md`](webui-guide.md) §9.4。

#### 6.3.1 予算レイヤ

| レイヤ           | パス                                                  | mutation / UI の関係                              |
| ---------------- | ----------------------------------------------------- | ------------------------------------------------- |
| 予算正本         | `configs/portfolio/budget_profile_5000_180000.toml`   | 参照正本。UI commit では直接更新しない            |
| runtime override | `var/portfolio_runtime/active_overrides.toml`         | `commit` の書込先（JSON 値行形式）                |
| preview 一時保存 | `var/portfolio_mutation_previews/{preview_hash}.json` | `preview` が作成。`commit` で hash 検証（TTL 1h） |
| 券種戦略         | `artifacts/portfolio_opt/best_portfolio_config.toml`  | mutation 対象外                                   |

**有効予算** = 予算正本 TOML + runtime override のシャローマージ（override 優先）。実装: `portfolio_mutation_service._load_effective_budget_profile()`。

#### 6.3.2 エンドポイント

| エンドポイント                         | 役割                                                                                  |
| -------------------------------------- | ------------------------------------------------------------------------------------- |
| `GET /api/portfolio/budget`            | 有効予算スナップショット（UI マウント時・commit 後再取得）                            |
| `POST /api/portfolio/mutation/preview` | 3 種ミューテーションの影響を **有効予算** を before として計算。`preview_hash` を返す |
| `POST /api/portfolio/mutation/commit`  | **`preview_hash` 必須**。省略・不一致・期限切れは **422**                             |

#### 6.3.3 mutation 種別

| 値                    | 入力フィールド（主要）                                                              |
| --------------------- | ----------------------------------------------------------------------------------- |
| `parameter_change`    | `max_bet_per_race` / `max_bet_per_day`（部分指定可）                                |
| `bankroll_adjustment` | `kelly_bankroll`（直接指定。**UI はこちらのみ**）。`bankroll_delta_jpy` は API 残置 |
| `temporary_guardrail` | `bet_size_scale`・`temporary_until`（**必須**）                                     |

#### 6.3.4 プレビュー応答

**必須項目**: (1) 1 レース上限の変化 (`max_bet_per_race_*`) (2) 過去 4 週 stake 再計算概要 (`past_4_week_avg_stake_*`) (3) 採用ゲート関係 (`adoption_gate`)。

**follow-up 追加**: `kelly_bankroll_before_jpy` / `kelly_bankroll_after_jpy`（資金調整プレビュー用）。

#### 6.3.5 ランタイム書込（Docker）

`docker-compose.yml` は `./artifacts:/app/artifacts:ro` とする。mutation の書込は **`./var:/app/var` bind mount 配下のみ**とする。

| 環境変数                                   | ホスト既定                                    | compose 内パス                                     |
| ------------------------------------------ | --------------------------------------------- | -------------------------------------------------- |
| `VANGUARD_PORTFOLIO_RUNTIME_OVERRIDE_PATH` | `var/portfolio_runtime/active_overrides.toml` | `/app/var/portfolio_runtime/active_overrides.toml` |
| `VANGUARD_PORTFOLIO_MUTATION_PREVIEW_DIR`  | `var/portfolio_mutation_previews`             | `/app/var/portfolio_mutation_previews`             |

**禁止**: Stage 1 実装にあった `artifacts/portfolio_runtime/`・`artifacts/portfolio_mutation_previews/` への書込（ro マウントで **500 Internal Server Error**）。

#### 6.3.6 ライブ予測への反映

ライブ予測（`prediction_service._load_portfolio_params()`）は `best_portfolio_config.toml` に **予算正本 + `active_overrides` の effective 予算**をマージして読込む。PRO 設定 commit 時は `invalidate_portfolio_params_cache()` で再読込する（[`webui-guide.md`](webui-guide.md) §9.4.3）。

#### 6.3.7 ライブ予測と戦術プリセット

- `pro_race_tactic` は 1 レース戦術（U4: `null` · `focus` · `defensive`）。内部 `StandardRuntimeProfile` + `TacticDelta`（`tactic_profile.py`）。重賞特例無効 · PRO 有効予算 cap — §9.4.5 / [`webui-guide.md`](webui-guide.md)
- 本格モード集計フィルタ: `src/vanguard/services/pro_mode_stats_filter.py` — 週次 JSONL に残る **`session_mode=play` 行を除外**（PLAY モード廃止後も歴史データ防御として維持）

**PLAY モード（廃止 2026-06-04）**: `session_mode` / `play_session_id` / PLAY API は削除済。証跡: [`play_mode_removal_20260604.md`](../analysis/evidence/play_mode_removal_20260604.md)。

**single_race_opt REST（Stage 4 以降）**: §4.11 — `single-race-options` / `single-race-ui-overrides` は **ルート未登録（404）**。predict 本体の `strategy_mode=single_race_opt` は存続。運用・削除方針は [legacy UI 運用証跡](../analysis/evidence/doctrine_integration_P17_legacy_ui_ops_policy_20260527.md)。

## 7. データ契約

### 7.1 設計原則

1. `race_entries` 中心のレース単位結合で構成する
2. 時点整合オッズは `race_entries.odds_anomaly.snapshots.t6` を一次ソースとする。UI 予測 API は分前別スナップショットを出走表オッズへ適用し、実運用で**発走約 30 分前（`t6`）**を主に使う前提とバックテストを揃える。Stage1→メタ→`single_race_opt` 実験まで**一連で再評価**する手順の正本は `docs/spec/optimization-design.md` の **§6.4–6.5** とする。履歴優先経路・τ 可変・市場レイヤ設計の比較と判断材料は `docs/spec/odds-time-pipeline-design.md` を正本とする。**合議（2026-05-31）**: 本番は **C（観測統一）→ D（τ 明示市場レイヤ）** を採用（同ドキュメント §2.1）
3. 学習/評価で未来情報混入を禁止する
4. 実装コード（`data_loader.py` 等）を一次正本とする

### 7.2 主要エンティティ

| 区分         | テーブル/ビュー          | 役割                           |
| ------------ | ------------------------ | ------------------------------ |
| レース基盤   | `races`, `race_entries`  | レース・出走馬の基礎情報       |
| 払戻         | `payouts`                | 単勝/複勝の教師信号            |
| 事前統計     | `race_entry_stats`       | リーク防止済み時点統計         |
| 前走情報     | `v_horse_previous_races` | 直近走・トレンド特徴の元データ |
| 追加評価     | `race_entries_extra`     | 談話評価、補助評価             |
| コメント特徴 | `race_comments_features` | `sc_*`, `ta_*` 系特徴          |
| コース       | `courses`                | コース物理特徴                 |
| 血統         | `horses`                 | `sire_cd`, `dam_sire_cd` 参照  |

### 7.2.1 `race_entries.data_division`（JV データ区分）

`race_entries` の **`data_division` 列**は、JV-Data 系の **データ区分**を表す 1 文字（または数字 1 桁）コードとして解釈する。監査スクリプトの表示ラベルは `src/vanguard/db/jv_data_division.py` の `jv_data_division_label()` を正本とする。

| 値  | 意味（JV 仕様に基づく転記。表示は `jv_data_division_label` と一致） |
| --- | ------------------------------------------------------------------- |
| `0` | 該当レコード削除(提供ミス等)                                        |
| `1` | 出走馬名表(木曜)                                                    |
| `2` | 出馬表(金/土曜)                                                     |
| `3` | 速報成績(3着まで確定)                                               |
| `4` | 速報成績(5着まで確定)                                               |
| `5` | 速報成績(全馬着順確定)                                              |
| `6` | 速報成績(全馬着順+コーナ通過順)                                     |
| `7` | 成績(月曜)/確定寄りの成績区分                                       |
| `9` | レース中止                                                          |
| `A` | 地方競馬                                                            |
| `B` | 海外国際レース                                                      |

注意:

1. **JV の公式区分が改定された場合**は一次資料を正として本表と `jv_data_division.py` を更新する。
2. 学習・バックテストでは **`data_division = '7'` を確定寄りの教師・オッズ結合の主軸**として用いている（`data_loader.py` 等）。これは上表の「成績（月曜）」区分に相当する行を前提とする。
3. 過去にリポジトリ内で用いていた便宜ラベル（例: `4` を「出馬表」と表示するなど）は **上表と一致しない**ため廃止した。
4. 運用 DB では **`race_entries.data_division` に `8` は存在しない**ことを確認済みである（`races` についても併せて確認）。よって `fetch_race_feature_data` の区分選択から `8` 分岐は除去した。将来 `8` が現れた場合は一次資料と突合し、本表・SQL・ラベルを見直す。

### 7.3 入力契約（主要）

| データ       | 取得元                      | 主キー                         | 必須条件              |
| ------------ | --------------------------- | ------------------------------ | --------------------- |
| 出走馬基盤   | `race_entries` + `races`    | `race_id`, `horse_number`      | 対象期間のレース存在  |
| 払戻         | `payouts`                   | `race_id`, `horse_numbers`     | 単勝/複勝の結合可能性 |
| 時点統計     | `race_entry_stats`          | `race_id`, `horse_cd`          | 出走時点統計          |
| 前走履歴     | `v_horse_previous_races`    | `horse_cd`, `target_race_date` | 日付整合              |
| 補助評価     | `race_entries_extra`        | `race_id`, `horse_number`      | 任意結合              |
| コメント特徴 | `race_comments_features`    | `race_id`, `horse_number`      | 任意結合              |
| 時点オッズ   | `race_entries.odds_anomaly` | `race_id`, `horse_number`      | `snapshots.t6` 存在   |

### 7.4 変換契約（ETL 契約）

1. `build_backtest_dataframe()` の結合順:
   - `race_entries` + `races`
   - `payouts`（`win_payout`/`place_payout`）
   - `race_entry_stats`（`race_id + horse_cd`）
   - `v_horse_previous_races`（`horse_cd + target_race_date`）
   - 任意結合（`race_entries_extra`, `race_comments_features`, `courses`, `horses`）
2. `build_features()` でオッズ派生・交互作用・序数化・Tier2 特徴を生成する
3. 重複は `race_id + horse_number` で排除する

### 7.5 出力契約

| 出力                     | 生成箇所                                                                    | 用途                                              |
| ------------------------ | --------------------------------------------------------------------------- | ------------------------------------------------- |
| 学習特徴行列             | `src/vanguard/analysis/model.py`                                            | Stage1 学習                                       |
| メタデータセット         | `src/vanguard/analysis/build_meta_dataset.py`                               | Stage2 学習                                       |
| 実行判定結果             | `src/vanguard/analysis/profitability_runner.py`                             | バックテスト・フォワード判定                      |
| 週次サマリ               | `scripts/mvp_weekly_summary.py`                                             | CG 監査                                           |
| バッチ成果物（ファイル） | `predictions.csv`, `run_meta.json`, `progress.json`, `mvp_weekly/*.json` 等 | オフライン評価・週次監査（REST 応答本体ではない） |

`predictions.csv` に **学習行列外**の列（例: Decision/研究用の `db_pre_race_odds` 等）を**同梱**しうる場合、API の成果物定義**そのもの**は不変（REST が当該列を返す**ことは別契約**）。正本: [`docs/analysis/evidence/layer1_predictions_db_columns_bundle_outline_20260424.md`](../analysis/evidence/layer1_predictions_db_columns_bundle_outline_20260424.md) **§3.1**、[`docs/spec/system-design.md`](system-design.md) **§5.1 項 4**。

### 7.6 ラインエージ

1. DB（外部収集済み）
2. `data_loader.py`（時点整合抽出）
3. `features.py`（特徴生成）
4. `model.py`（予測）
5. `build_meta_dataset.py`（メタ教師生成）
6. `meta_model_optimizer.py` / `profitability_runner.py`（採否評価）

## 8. データ品質要件

### 8.1 更新・監査ルール

1. 確定値を速報値で上書きしない
2. 過去日付再投入で確定データ破壊を発生させない
3. `odds_anomaly.snapshots` の時点整合を維持する
4. 日次は件数/期間監査、週次は `CG-1/CG-2/CG-4` を実施する

### 8.1.1 評価期間の開始（`test_start`）と `odds_anomaly`

Stage1・メタ・`profitability_runner` のオッズ結合は `race_entries.odds_anomaly`（正規は `snapshots.t6`）を主軸とする。履歴の前半では当該列の充足が低く、**教師・特徴と実オッズ経路が時代によって整合しない**区間が生じ得る。

そのため **`configs/backtest/*.toml` の `period.test_start` は、可能なら「`odds_anomaly`（t6 等の利用キー）が実データで意味のある水準に達し始めた時点」以降に置く**ことを推奨する。直近約1年は充足が良い一方、それより前は週次カバー率を確認して起点を選ぶのがよい。

運用上は DB 接続可能な環境で `uv run task analysis:check-backtest-data-readiness`（`scripts/check_backtest_data_readiness.py`）を、評価したい期間の `--start-date` / `--end-date` で実行し、出力 JSON の `odds_anomaly_db` に含まれる **`first_week_label_any_snapshot`**（値が最初に現れた ISO 週）および **`first_week_label_snapshot_cov_ge_threshold`**（既定 `--min-week-snapshot-cov=0.95` で週次充足が閾値以上になった最初の週）を参照する。`test_start` は当該週の開始日相当（または翌週初日）に合わせて `[period]` を更新し、`train_end` / 学習窓との整合も合わせて見直すこと。

**正本（現行）**: `odds_anomaly` 充足を踏まえ、Stage1 系 `configs/backtest/unified_opt_best_t67_fsd21*.toml` 等の `period.test_start` を **`2025-01-01`** としている。メタ `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1*.toml` は入力 CSV 上の窓下限を同じ日に合わせ、`train_start = "2025-01-01"` としている。`profitability_runner` 再実行後は `build_meta_dataset` でメタ CSV を再生成し、週次パイプラインの前提 CSV と日付を突合すること。

### 8.2 監査手段

- `scripts/check_data_summary.py`
- `scripts/stage1_data_inventory.py`

### 8.3 主要テーブル責務

| テーブル/ビュー          | 主責務                         | 主キー/結合キー                | 監査観点                                |
| ------------------------ | ------------------------------ | ------------------------------ | --------------------------------------- |
| `races`                  | レース開催情報の正本           | `race_id`                      | 開催日・場コード・発走時刻の欠損有無    |
| `race_entries`           | 出馬表と馬番単位の基礎情報正本 | `race_id`, `horse_number`      | `race_id + horse_number` 重複、馬番欠損 |
| `payouts`                | 払戻教師信号（単勝/複勝）      | `race_id`, `horse_numbers`     | 払戻値の欠損/0 値異常、対象期間整合     |
| `race_entry_stats`       | 時点整合の事前統計             | `race_id`, `horse_cd`          | 当日情報リーク有無、結合不能率          |
| `v_horse_previous_races` | 前走・履歴特徴の供給           | `horse_cd`, `target_race_date` | 参照日逆転（未来参照）有無              |
| `race_entries_extra`     | 談話評価などの補助特徴         | `race_id`, `horse_number`      | 任意結合時の欠損率トレンド              |
| `race_comments_features` | コメント由来の構造化特徴       | `race_id`, `horse_number`      | `sc_*`/`ta_*` 列の生成率                |
| `courses`                | コース物理特徴の供給           | `course_cd`                    | 主キー一意性、結合漏れ                  |
| `horses`                 | 血統参照情報の供給             | `horse_cd`                     | `sire_cd`/`dam_sire_cd` 欠損率          |

### 8.4 監査コマンド

日次/週次で最低限実行する監査コマンドは以下とする。

```bash
uv run task analysis:check-backtest-data-readiness -- --start-date <YYYY-MM-DD> --end-date <YYYY-MM-DD> --output-json <path.json>
uv run python scripts/check_data_summary.py
uv run python scripts/stage1_data_inventory.py
```

実行結果は `docs/guide/operations-guide.md` の週次記録テンプレートへ要約を残すこと。

## 9. 監査チェックリスト

1. `/openapi.json` が取得可能である
2. `GET /api/races/dates` が `200` を返す
3. `GET /api/races?date=YYYY-MM-DD` が `200` を返す
4. `GET /api/races/{race_id}` の `200/404` が契約どおりである
5. 拡張 API（refresh/predict/jobs/prediction）のレスポンス型が契約どおりである
6. CORS 設定が許可オリジン契約と一致する
7. `artifacts/openapi/openapi.json` と `frontend/src/lib/types.generated.ts` が同期している
8. データ入力/変換/出力契約が ETL 実装と一致している

### 9.1 endpoint 単位監査チェック

| Endpoint                                                      | 成否基準              | 必須検証項目                                                                                                                                                                                                                                             |
| ------------------------------------------------------------- | --------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `GET /api/races/dates`                                        | `200`                 | `race_date` が `YYYY-MM-DD` 形式で配列返却されること                                                                                                                                                                                                     |
| `GET /api/races?date=YYYY-MM-DD`                              | `200`                 | `RaceSummary[]` の必須列（`race_id`, `race_number`, `course_cd`, `starter_count`）を返すこと                                                                                                                                                             |
| `GET /api/races/{race_id}`                                    | `200` / `404`         | `entries[]` に `horse_number`, `horse_name`, `odds` が含まれること                                                                                                                                                                                       |
| `POST /api/races/{race_id}/refresh`                           | `200`                 | `refresh_status`, `data_version`, `snapshot_at`, `updated_fields`, `warnings` を返すこと                                                                                                                                                                 |
| `POST /api/races/{race_id}/predict`                           | `202`                 | `job_id`, `status`, `race_id`, `data_version`, `snapshot_at`, `fallback_used` を返すこと                                                                                                                                                                 |
| `GET /api/jobs/{job_id}`                                      | `200`                 | `job_id`, `race_id`, `status`, `progress_pct`, `started_at`, `finished_at`, `result`/`error` が契約に従うこと                                                                                                                                            |
| `GET /api/races/{race_id}/prediction/latest`                  | `200` / `404`         | `decision`, `tickets`, `reference_tickets`, `bet_recommendation_score`, `bet_recommendation_stars`, `strategy_summary`（`strategy_name`, `total_recommended_bet` 等）が契約どおりであること。§4.7.1 実装後は新規 JSON に `entry_snapshot` が含まれること |
| `GET /api/races/{race_id}/prediction/snapshots`               | `200`                 | `PredictionSnapshotListItem[]` が `generated_at` 降順。拡張フィールド（`session_mode`, `ticket_count`, `total_recommended_bet` 等）を含むこと                                                                                                            |
| `GET /api/races/{race_id}/prediction/{prediction_version}`    | `200` / `404`         | `prediction/latest` と同一スキーマで返却されること                                                                                                                                                                                                       |
| `DELETE /api/races/{race_id}/prediction/{prediction_version}` | `200` / `404`         | `PredictionSnapshotDeleteResponse`。ディスク上 JSON も削除されること                                                                                                                                                                                     |
| `POST /api/races/{race_id}/prediction/snapshots/delete`       | `200`                 | 当該レースの全スナップショット削除。`deleted_versions` が返ること                                                                                                                                                                                        |
| `POST /api/races/{race_id}/prediction/evaluate`               | `200` / `400` / `404` | BET 予測の `tickets` と `payouts` 突合せで `PredictionEvaluationResponse` が返ること（払戻未取り込み時は `PAYOUTS_NOT_FOUND`）                                                                                                                           |

### 9.2 拡張 I/O 契約監査

1. `decision=NO_BET` では `no_bet_reason_code` と `no_bet_reason` が `null` でないこと
2. `reference_tickets` がある場合は表示専用であり購入候補に混在しないこと
3. `PredictionTicket` の `recommended_bet_unit` は 100 円単位であること
4. `fallback_used=true` の場合に `data_version` と `snapshot_at` が常に返却されること

### 9.3 OpenAPI 同期コマンド

OpenAPI 契約更新時は以下を実行し、`artifacts/openapi/openapi.json` を再生成すること。

```bash
uv run task api:export-openapi -- --output-path artifacts/openapi/openapi.json
```

## 10. 変更管理

以下変更時は本書を必須更新とする。

1. ルーター追加/削除
2. request/response スキーマ変更
3. エラー形式変更
4. CORS 方針変更
5. PortfolioParams または推論ソース優先順位変更
6. データ入力/変換/出力契約変更
7. ETL フロー、品質監査ルール変更

同時更新先:

- `docs/spec/system-design.md`
- `docs/spec/webui-guide.md`
- `docs/spec/optimization-design.md`
- `docs/spec/methodology-and-metrics.md`
- `docs/guide/operations-guide.md`
- `docs/guide/strategy-and-roadmap.md`
- `docs/README.md`
