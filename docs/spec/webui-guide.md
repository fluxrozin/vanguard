# WebUI ガイド（統合版）

## 1. 目的

本書は WebUI の設計・運用・API 連携の正本である。運用フローは `docs/guide/operations-guide.md` を参照すること。

## 2. 画面構成

### 2.1 基本画面

1. レース一覧
2. レース詳細
3. 予測実行結果
4. ジョブ状態表示

### 2.2 主要導線

- 日付選択 -> レース選択 -> 予測実行 -> 結果確認
- 失敗時はジョブ状態とエラー情報を表示し、再実行導線へ戻す

## 3. UI 運用要件

### 3.1 予測モード

- `long_horizon` と `single_race_opt` を UI 上で切替可能とする
- `single_race_opt` 選択時のみ詳細設定を表示する

### 3.2 監査表示

- `no_bet_reason` および券種別の `no_bet_*` を表示する
- 予測 API 応答の `strategy_summary`（`strategy_name`, `strategy_mode`, `objective_name`, `objective_score`, `source_path`, `budget_*` 等）を正本とする
- `realtime_ml_diagnostics`（`attempted`, `success`, `failure_code`, `failure_message`, `failure_detail_code`, `failure_detail_message`）は **リアルタイム ML が試行され失敗した場合** に運用確認用として表示する（`attempted=true` かつ `success=false` のとき、レース詳細の予測結果カードに理由ブロックを出す）。`failure_detail_message` は要約メッセージの直下に本文として表示する。フィールド定義とコード一覧は `docs/spec/api-and-data-contract.md` §5.6 を正本とする
- `computed_minutes_before` / `applied_minutes_before` は予測レスポンスに含まれる（発走前分数の補正根拠）
- `single_race_opt_monitoring.selector_mode` や `runtime_minute_bucket` の**週次集計**は、REST 予測 JSON には含まれない。必要なら `artifacts/monitoring/mvp_weekly/` の成果物または `GET /api/monitoring/weekly/*` を参照する（単レース選択の実効モードはサーバ側 `VANGUARD_SINGLE_RACE_SELECTOR_MODE` または `PortfolioParams.single_race_selector_mode` に依存）

### 3.3 障害対応

- API エラー時はユーザー向けメッセージと再試行導線を表示する
- モデル未配置時はフォールバック挙動を明示する

### 3.4 Operator UX Doctrine（P16 Stage 0・Draft）

Vol.V §06-a の転写。Status: **Draft**（Stage 4 本番固定後に Stable へ格上げ）。

#### 3.4.1 設計原則

- **数式は隠してよい、理由は隠してはならない**: EV 値・Kelly 比率・MILP 制約値などの内部数値は UI に出さない。種別ラベル（例: 「期待値ゲート未達」）は必ず出す。
- **戦術の見た目・戦略の中身**: `single_race_opt` の見た目を保ち、全体最適制約はバックグラウンドで適用する。
- **上書き機能**: 本期は実装しない（Plan §10 #14）。将来実装する場合も `override_reason` 記録を必須とする。

#### 3.4.2 3 層 UX

| Layer    | ユーザーへの表現                                |
| -------- | ----------------------------------------------- |
| LAYER 01 | 単体レースの BET / NO_BET と理由ラベルのみ      |
| LAYER 02 | EV ゲート・予算・ガードレールは非表示で自動適用 |
| LAYER 03 | 理由種別ラベルのみ返却（数値詳細なし）          |

#### 3.4.3 理由ラベル正本

| 出力源                                           | 正本                                                                | Frontend                                     |
| ------------------------------------------------ | ------------------------------------------------------------------- | -------------------------------------------- |
| API `no_bet_reason_code` / `no_bet_reason_label` | `src/vanguard/models/prediction.py`                                 | API 応答を優先                               |
| `guardrail_reasons`（日次・パイプ区切り）        | `frontend/src/constants/no-bet-labels.ts` `GUARDRAIL_REASON_LABELS` | Stage 2 で Badge 表示                        |
| 週次 rollback / no_bet reason                    | 同上 `ROLLBACK_REASON_LABELS`                                       | `/monitoring` shrink インジケータ（Stage 2） |
| Portfolio 内部 reason                            | 同上 `PORTFOLIO_NO_BET_REASON_LABELS`                               | race_decision 監査用                         |

対応表の evidence: `docs/analysis/evidence/doctrine_integration_P16_stage0_labels_20260525.md`

#### 3.4.4 shrink フェーズ表示（Stage 2 予定）

- dashboard ヘッダに「通常運用 / 縮退中」のフェーズ名のみ表示する（数値は出さない）
- 入力: 週次 JSON の `recommended_action` / `rollback_reason`（`GET /api/monitoring/weekly/*`）

## 4. API 連携仕様

### 4.1 主要エンドポイント

1. `GET /api/races/dates`
2. `GET /api/races`
3. `GET /api/races/{race_id}`
4. `POST /api/races/{race_id}/refresh`
5. `POST /api/races/{race_id}/predict`
6. `GET /api/jobs/{job_id}`
7. `GET /api/races/{race_id}/prediction/latest`
8. `GET /api/races/{race_id}/prediction/{prediction_version}`（任意）
9. `GET /api/predictions/single-race-options`（`single_race_opt` 時）
10. `GET /api/monitoring/weekly/progress` / `GET /api/monitoring/weekly/latest`（運用ダッシュボード用・任意）

### 4.2 契約整合

- OpenAPI と生成型を同期すること
- `PredictionTicket` と `PortfolioParams` の契約変更時は UI 型を同時更新すること

## 5. 例外処理

### 5.1 フォールバック規約

- 予測未生成時は明示的に状態を表示する
- 旧データ表示時は世代情報を表示する

### 5.2 見送り表示規約

- 見送り理由をユーザーが解釈可能な表現で表示する
- 券種別 no-bet 理由を確認できること

## 6. 変更管理

以下を変更した場合は同時更新を必須とする。

1. API 契約
2. 予測モード仕様
3. 監査表示項目
4. エラー/フォールバック仕様

同時更新先:

- `docs/spec/api-and-data-contract.md`
- `docs/spec/system-design.md`
- `docs/guide/operations-guide.md`
- `docs/README.md`

## 7. 画面詳細・運用履歴（転記統合）

### 7.1 実運用ユーザーフロー（固定）

1. 開催日選択
2. レース選択
3. レース詳細確認
4. 予測実行（必要時 refresh）
5. 結果確認（チケット/見送り理由/監査値）

### 7.2 画面責務と状態遷移（要約）

- 画面 A: 開催日・レース選択
- 画面 B: レース詳細・出馬表
- 画面 C: 予測結果・戦略表示

状態遷移上の必須要件:

- 失敗時は `job_id` を保持して復元可能とする
- フォールバック実行時は UI で明示表示する
- URL `pv=<prediction_version>` 指定時は該当バージョンを優先取得し、未存在時は latest へフォールバックする

### 7.3 予測モード詳細（運用固定）

- `long_horizon`: 長期運用の生存性を優先する
- `single_race_opt`: 単レース期待利益を優先する

`single_race_opt` の運用ルール:

1. **オッズスナップショット**: 予測 API は `odds_anomaly` の分前別オッズを出走表に適用する。実運用で**発走約 30 分前**付近の表示を多用する前提とし、バックテスト・メタ構築の t6（T-30）経路と整合させる（詳細は `optimization-design.md` §6.4）。
2. 詳細オプションは `single_race_opt` 選択時のみ表示する
3. プリセット（保守/標準/分散/攻め/勝負）は `GET /api/predictions/single-race-options` を正本として取得する（API キー `diversify` が分散・`gamble` が勝負）
4. カバー通過（第2段）は **`single_race_opt` の詳細オプション**（`cover_pass_enabled`）でのみ有効化する。`long_horizon` では当該ロジックを使わない
5. 週次運用証跡として `single_race_opt_monitoring.selector_mode` を確認する

### 7.4 API 依存マッピング（UI 観点）

基盤 API:

- `GET /api/races/dates`
- `GET /api/races`
- `GET /api/races/{race_id}`
- `POST /api/races/{race_id}/refresh`
- `POST /api/races/{race_id}/predict`
- `GET /api/jobs/{job_id}`

予測復元 API:

- `GET /api/races/{race_id}/prediction/latest`
- `GET /api/races/{race_id}/prediction/{prediction_version}`

### 7.5 エラー表示・フォールバック方針（詳細）

1. 一覧取得失敗時は日付選択状態を保持し、再試行導線を表示する
2. 予測失敗時は `job_id` 単位で再監視可能にする
3. `NO_BET` 時は券種別の理由・次アクション・運用状態（WARN/STOP）を表示する
4. モデル未配置時はフォールバック戦略へ遷移したことを表示する
5. リアルタイム ML を試行したが採用に至らなかった場合は、`realtime_ml_diagnostics.failure_message`（および `failure_code`）を表示し、パイプライン／オッズ近似へ落ちた理由をユーザーが追えるようにする

### 7.6 実運用 SLO / DoD（転記要約）

SLO:

- 初期一覧表示（p95）3秒以内

DoD:

1. ユーザーフロー5ステップを UI で完走できる
2. 更新失敗時フォールバックが機能する
3. ジョブ状態復元が機能する
4. API 契約と UI 型定義が一致する

マイルストーン完了の対応表（O5 根拠）: [`m1_m5_product_ops_milestone_closure_20260411.md`](../analysis/evidence/m1_m5_product_ops_milestone_closure_20260411.md) §6.1

### 7.7 技術選定比較（転記要約）

評価基準:

- UX 品質
- レスポンシブ性
- テーブル表現力
- ストリーミング実装容易性
- エコシステムと保守性

比較結果（要約）:

| 構成                              | UX     | レスポンシブ | テーブル | ストリーミング | 総合   |
| --------------------------------- | ------ | ------------ | -------- | -------------- | ------ |
| Next.js + shadcn/ui + Tailwind    | 高     | 高           | 高       | 高             | 採用   |
| Nuxt + PrimeVue + Tailwind        | 中     | 高           | 高       | 中             | 候補   |
| SvelteKit + Tailwind              | 中     | 高           | 中       | 中             | 候補   |
| Python UI（NiceGUI/Streamlit 等） | 低〜中 | 低〜中       | 中       | 中             | 非採用 |

採用理由:

1. `shadcn/ui` + `TanStack Table` で出馬表要件（色分け、ソート、フィルタ、列制御）を満たしやすい
2. React/Next.js の周辺資産が豊富で保守性が高い
3. API 分離構成でも型同期と監査導線を保ちやすい

### 7.8 日次運用コマンド（転記要約）

起動/停止:

```bash
docker compose up -d --build
docker compose down
docker compose restart api frontend
```

状態確認:

```bash
docker compose ps
docker compose logs --tail=200 api
docker compose logs --tail=200 frontend
curl "http://127.0.0.1:${VANGUARD_UI_PORT:-8000}/api/races/dates"
```

再展開:

```bash
docker compose down
docker compose up -d --build
```

ローカル開発/品質確認:

```bash
uv run task dev
uv run task quality
uv run task analysis:run-weekly-pipeline -- --week-label "<YYYYwWW>" --run-config-path "<primary.toml>"
uv run task analysis:run-weekly-shadow-batch -- （週範囲省略時は 2026w06〜w14。別レンジは `--iso-year` / `--week-from` / `--week-to`）
```

運用境界:

- 週次パイプライン（メタ再学習、補正推定）は UI から起動せず CLI で実行する
- Web UI は `/monitoring` を含む閲覧・監査導線の正本とする

### 7.9 Cloudflare Tunnel / Access 運用注意（転記）

Web/API 公開は `Cloudflare Tunnel`、SSH は割当ポート公開を標準とする。

**本番（同一ホスト・API は `keiba-lab.com` 配下の `/api` のみ）**: Next.js が **`/api` を FastAPI（NAS 上 `localhost:8000`）へリバースプロキシ**する。ブラウザは **`https://keiba-lab.com`** オリジンのみを見る。ヘルス確認の例: **`https://keiba-lab.com/api/races/dates`**（CD の NAS ローカル `curl` と同エンドポイント。Access 前段があるため **`curl` だけでは 401/302 になりうる**ことに注意する）。

```text
ブラウザ -> keiba-lab.com/... -> Cloudflare Tunnel -> NAS localhost:3000 (Next)
ブラウザ -> keiba-lab.com/api/... -> Next リバプロ -> NAS localhost:8000 (FastAPI)
```

**別構成（API 専用サブドメインの例）**: フロントと API を別 Public hostname に分ける場合の参照図である。`.env.example` の `NEXT_PUBLIC_API_URL` と Tunnel の **Public hostname** を一致させる。

```text
ブラウザ -> api.keiba-lab.com -> Cloudflare -> Tunnel -> NAS localhost:8000
```

運用注意:

1. Tunnel 経由（`https://keiba-lab.com/`）のアクセスは Cloudflare Access 認証画面を経由する
2. LAN 直アクセス（例: `http://192.168.1.50:3000`）は Tunnel 非経由のため認証なしで到達し得る
3. Access セッションは Cookie で管理し、標準有効期間は 24 時間とする
4. 公開設定で `/monitoring` が 404 の場合は、Tunnel の向き先が `localhost:3000` であることを確認する
5. One-time PIN で運用上の支障がある場合は、Cloudflare One の Authentication 設定で Google / GitHub ログインへ切替可能である
6. LAN 内から `ssh.keiba-lab.com:15722` へ接続できない場合がある（ヘアピン NAT 非対応）。その場合は外部回線で試験すること
7. Web 公開は Cloudflare Tunnel を利用し、SSH 公開（`15722`）のみを外部開放すること
