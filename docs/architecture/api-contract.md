# Vanguard API 契約仕様（現行実装準拠）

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

許可オリジンは実装値に従う。

- `http://localhost:3000`
- `http://127.0.0.1:3000`
- `http://10.255.255.254:3000`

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

## 8. 監査チェックリスト

1. `/openapi.json` が起動環境で取得できるか
2. `GET /api/races/dates` が 200 を返すか
3. `GET /api/races?date=YYYY-MM-DD` が 200 を返すか
4. `GET /api/races/{race_id}` の 200/404 が仕様どおりか
5. CORS 設定が許可オリジン一覧と一致するか

## 9. 変更管理ルール

以下の変更時は、本書を必須更新とする。

1. ルーター追加/削除
2. request/response スキーマ変更
3. エラー形式変更
4. CORS 方針変更

同時更新先:

- `docs/architecture/system-design.md`
- `docs/architecture/webui-guide.md`
- `docs/README.md`
