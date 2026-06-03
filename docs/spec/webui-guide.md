# WebUI ガイド（統合版）

**Status**: **Stable (v3.0)** — P17 Stage 4 リリース（2026-05-27）。PRO/PLAY 新 UI は `/pro`・`/play` を正本とし、旧 UI は `/legacy` に隔離する。

## 1. 目的

本書は WebUI の設計・運用・API 連携の正本である。運用フローは `docs/guide/operations-guide.md` を参照すること。

## 1.1 既存 UI 凍結・新設計移行予告（2026-05-25 追記）

`work/plan/doctrine-integration-plan.md` v2.3 改訂で「**Web UI 全面新設計**」（P17）への方針転換が確定したため、本書 v2.x（§2〜§5）に記述されている既存 UI は v2.3 改訂以降 **全面凍結状態**である。新規機能追加は受け入れず、バグ修正のみを最小限で受け入れる。

### 1.1.1 凍結対象と新設計への移行範囲

| 観点                 | 凍結対象（本書 v2.x）                                  | 新設計（本書 v3.0・P17）                                                                                 |
| -------------------- | ------------------------------------------------------ | -------------------------------------------------------------------------------------------------------- |
| 予測モード切替       | §3.1 `long_horizon` ↔ `single_race_opt`                | **PRO / PLAY 2 vessel**（**本格運用が既定**・遊びモードは例外起動・途中切替は明示確認モーダル）          |
| 1 レース運用 UI      | §3.1 `single_race_opt` 詳細設定                        | **PRO mode の 1 レース画面**（3 層 UX・内部数値は隠す）として再実装                                      |
| 単レース統計         | §3.2 `single_race_opt_monitoring`（mvp_weekly に混入） | **PRO mode 統計のみ採用ゲート集計**・PLAY mode は `var/play_mode/{session_id}/` に分離                   |
| Operator UX Doctrine | §3.4 Draft（理由ラベル・shrink フェーズ）              | 新 UI に統合実装（v3.0 で Stable 格上げ）                                                                |
| パラメータ変更フロー | §3.x 即時変更を許容                                    | **Vol.VI §04 影響プレビュー 2 段階ガード**（preview → commit、hash 強制）                                |
| `frontend/` 配置     | `frontend/src/app/legacy/`（旧 UI・参照のみ）          | Stage 4 完了: 新 UI は `frontend/src/app/(operator)/`（URL `/pro`・`/play`）。`/v2/*` は恒久リダイレクト |

### 1.1.2 `single_race_opt` 廃止予告

P17 Stage 4 リリース時点で **`single_race_opt` 系 API は `410 Gone` で停止**する。理由は Plan §5.17.0 で整理した過渡期タブー 4 件（統計の混入・器の分離なし・モード宣言なし・数値開示の越境）が Vol.VI §06–§08 規律と構造的に両立しないため。

- **過渡期間中（Stage 0a–3）**: `single_race_opt_monitoring` は本格モード統計（`mvp_weekly/<week>.json` の ROI / DD / n_bets）に混入し続ける。Gate 1〜3 採用ゲート判定では混入の存在を認識した上で判定する（補正方針は `docs/guide/operations-guide.md` の過渡期タブー記録節を参照）。
- **Stage 4 リリース時点**: `single_race_opt_monitoring` を含む旧統計を `artifacts/legacy_single_race/<yyyymmdd>/` にスナップショット保存（読み取り専用）。新統計は新 PRO mode 起点でリセットする（Plan §5.17.6.3 統計連続性方針）。
- **Stage 5 観察以降**: 旧 `single_race_opt` 系 API への参照は `410 Gone` 応答 + 運用ガイド指示で対応する。

### 1.1.4 レガシー UI 運用・削除方針（Stage 4 以降）

**2026-05-27 確定**（[運用方針証跡](../analysis/evidence/doctrine_integration_P17_legacy_ui_ops_policy_20260527.md)）。

| 観点             | 方針                                                                                                              |
| ---------------- | ----------------------------------------------------------------------------------------------------------------- |
| 本番正本         | 日常は **`/pro`・`/play` のみ**（§9.1 ルート表）                                                                  |
| レガシー UI      | **`/legacy/*` に隔離**しソースは残す。参照・長期運用確認用。単体最適化 UI は API 410 のため非推奨                 |
| 旧統計           | **`artifacts/legacy_single_race/<yyyymmdd>/`** を正本（UI 削除後も参照可）                                        |
| 旧 URL           | `/monitoring`・`/race/:raceId` は `next.config.ts` で **`/legacy/*` へ 301**（`/` は `/pro` のまま）              |
| レガシー内リンク | 一覧・戻る・URL 同期は **`/legacy` 配下**（`race-list.tsx` の `raceBasePath`、`legacy/race` の `router.replace`） |
| コード削除       | **即時削除しない**。Stage 5 観察（ログで `/legacy`・旧 API ヒットゼロ）後に別 PR・合議で GO                       |

### 1.1.3 新設計の仕様起票位置

新設計仕様（v3.0）は P17 Stage 0a 画面棚卸し（W1–W2）と Stage 0b 設計凍結（W3–W4）で本書に統合する。本節 §1.1 はあくまで **凍結予告と新設計の射程**を運用者と実装者に共有するための過渡期の注記であり、新設計の正本仕様は §1.1 の追記ではなく、本書 v3.0（P17 Stage 0b で凍結 PR を起票）として表現する。

### 1.1.5 v3.0 ビジュアル方針（2026-05-26 追記）

機能凍結（§9.1–§9.7）に加え、**ビジュアル・レスポンシブ設計方針**を §9.8 に凍結追記した。ゼロベース設計・モバイルファースト・netkeiba 参考（視覚/UX のみ）を規範とする。正本 evidence: [`doctrine_integration_P17_visual_design_policy_20260526.md`](../analysis/evidence/doctrine_integration_P17_visual_design_policy_20260526.md)。

**2026-05-26 追記**: 1 レース画面の **出馬表 × 予測パネル** レスポンシブ配置を §9.8.6 に凍結追記した（モバイル縦積み / PC 横並びダッシュボード）。

**2026-05-26 追記**: v3.0 初版の **カラーモードはライトのみ** を §9.8.7 に凍結追記した（ダークモード切替・OS 連動は初版非搭載）。

**2026-05-28 追記**: ダークモードは **将来 follow-up も含め非搭載**（ライトモード固定を正本とする）。§9.8.9 の BEFORE/AFTER 比較用 **AFTER スクショ手動撮影は実施しない**（§13.5 evidence 参照の設計時 BEFORE のみ残存可）。

**2026-05-26 追記**: P17 Stage 3b ビジュアルリフレッシュ要件 v0.1 を §9.8.8（デザイントークン）・§9.8.9（コンポーネント別ビジュアル仕様）に Frozen supplement として追記した。正本 evidence: [`doctrine_integration_P17_stage3b_visual_refresh_requirements_20260526.md`](../analysis/evidence/doctrine_integration_P17_stage3b_visual_refresh_requirements_20260526.md)。

**2026-05-26 追記**: §9.8.8 PRO/PLAY primary HEX 確定（PRO=`#1e3a8a` 白文字運用 / PLAY=`#f97316` **黒文字運用必須**）。コントラスト測定の誤りで暫定 `#ff7a45` 白文字運用案は不採用とした。詳細は evidence §3.1.1a / §12.3。

**2026-05-26 追記**: P17 Stage 3b ビジュアルリフレッシュ要件書を **v1.0** に格上げ。A〜E 一括合議で実装 PR 着手前準備事項（§13）・品質基盤（§14）を確定し、roadmap §1.1 加速トラックに Stage 3b（PR ①〜④）を A8〜A10 で圧縮配置した（Stage 4 リリースは A10 末で不変）。詳細は evidence §13.1。

**2026-05-26 追記**: P17 Stage 3b Frontend 実装完了（PR ①〜④ + 試用中フォローアップ）。要件書 **v1.1** に格上げ。edge-to-edge 全幅（`(legacy)` route group 分離）・`RaceCardTable` 枠列+馬番列（枠列のみ枠色背景・PC/モバイル共通）を §9.8.8 / §9.8.9 に反映。実装 evidence: [`doctrine_integration_P17_stage3b_frontend_20260526.md`](../analysis/evidence/doctrine_integration_P17_stage3b_frontend_20260526.md)。

**2026-05-26 追記（Stage 3b UX フォローアップ第 2 弾）**: PLAY 残額をサイトヘッダ常時表示（開始時予算併記）・PLAY 残額ハブ/設定画面廃止・出馬表 **「予想」列**（Vanguard 推奨印）・レース一覧行全体クリック・`V2RaceStickyHeader`・予測履歴 0 件非表示・予測実行 UI の section 化・戦術/買い方ボタン内上限表示 等 — §9.2.1 / §9.4.5.1 / §9.4.6 / §9.8.6 / §9.8.9 / §9.10 / §9.10.2。

**2026-05-26 追記**: 出馬表「予想」列の **予算執行前 EV 印**（`mark_basis: pre_budget_ev_win`）仕様を §9.10.3 に正本化。現行の予算後印は §9.10.2（legacy）として分離。

**2026-05-27 追記**: 出馬表「予想」列の EV 印 API（`entry_marks` / `mark_basis: pre_budget_ev_win`）およびフロント `entry_marks` 優先表示を実装完了。§9.10.3 を実装済に更新。旧スナップショットは §9.10.2 フォールバックを維持。

**2026-05-28 追記**: §9.8.9 — PAT パネル・予測履歴 UI・P1 ステートトークン統一を実装。`/pro/predictions` 独立ページ（P2）を追加。

**2026-05-28 追記**: [P17 UI 合議](../analysis/evidence/doctrine_integration_P17_ui_council_minutes_20260528.md) — Stage 3b フォローアップ完了可決。§10 #19 本実装延期・#20 本期構想のみ・#21 整合案 C 正式可決。

**2026-05-28 追記**: §9.8.9 — **WIN5 バッジは非採用**（netkeiba 参考の馬券種バッジは仕様に含めない）。**`/pro/races` 一覧はテーブル + edge-to-edge の現行 `V2RaceList` を正**とし、PC 2 列カードグリッドは採用しない。§9.8.9.6。

**2026-05-28 追記**: **Dev UI**（§9.11）— `/dev` 配下の閲覧専用デバッグ UI を実装（Dev-0〜Dev-4 完了）。vessel ではなく PRO データの read-only ビュー。

**2026-05-28 追記**: **性能ダッシュボード**（§9.12）— Perf-1〜4 実装完了（Dev 正本 **`/dev/pro`**・旧 `/dev/pro/performance` は 301 + Pro 要約カード）。証跡: [`doctrine_integration_P17_performance_dashboard_impl_20260528.md`](../analysis/evidence/doctrine_integration_P17_performance_dashboard_impl_20260528.md)

**2026-05-28 追記**: **P13 思想整合（doctrine_alignment）のダッシュボード統合** — 専用ルート `/pro/doctrine`・`/dev/pro/doctrine` を廃止し、`V2DoctrineAlignmentPanel` を `/pro` および Dev `/dev/pro`（「今週の運用」タブ）へ統合。Zone 配分・signed KL 6 マスを Pro でも表示。旧 URL は `#doctrine-alignment` 付きへクライアントリダイレクト。正本は §9.1・§9.11.3・§9.12.7。証跡: [`doctrine_integration_P13_dashboard_integration_20260528.md`](../analysis/evidence/doctrine_integration_P13_dashboard_integration_20260528.md)

**2026-05-28 追記**: **旧週次モニタリング（`/legacy/monitoring`）の Dev 統合** — CG-1 今週増分（加算対象/対象外）・推奨アクション推移（直近 5 週テーブル）を Dev `/dev/pro` の「今週の状況」タブ先頭（`V2DevDashboardOpsSection`）へ統合。`/legacy/monitoring` は同一コンポーネントを参照用に残す。正本 §9.11.3・§9.12.8。証跡: [`doctrine_integration_P17_legacy_monitoring_dev_integration_20260528.md`](../analysis/evidence/doctrine_integration_P17_legacy_monitoring_dev_integration_20260528.md)

**2026-05-29 追記**: **出馬表と予測履歴の時点整合** — 履歴切替時に出馬表・見出しを当該 run の参照時点に揃える。正本 §9.10.4、API `api-and-data-contract.md` §4.7.1。**実装済**（`entry_snapshot`・`useRaceEntryDisplay`・旧 JSON フォールバック Banner）。

**2026-05-28 追記**: **ダッシュボード UI 文言規約** — `/pro`・`/dev/pro` のユーザー向けラベルを平易な日本語とし、指標は **日本語(略語)** 形式に統一（§9.12.9）。実装正本 `dashboard-ui-labels.ts`、AI 用 `.cursor/rules/dashboard-ui-copy.mdc`。

**2026-05-28 追記**: **Badge 内の括弧は半角** — `<Badge>` に表示する文言の括弧は `()` に統一（§9.9.7）。AI 用 `.cursor/rules/badge-ui-copy.mdc`。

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

> **凍結注記（2026-05-25）**: §3.1 は v2.x 運用維持のため記述を残すが、新規仕様変更は受け入れない。新設計（PRO / PLAY 2 vessel）は §1.1 を参照し、本書 v3.0（P17 Stage 0b）で再起票する。

- `long_horizon` と `single_race_opt` を UI 上で切替可能とする
- `single_race_opt` 選択時のみ詳細設定を表示する
- **過渡期挙動**: P17 Stage 4 リリース時点で `single_race_opt` は廃止する（§1.1.2）。それまでの間は既存仕様のまま動作する。

### 3.2 監査表示

- `no_bet_reason` および券種別の `no_bet_*` を表示する
- 予測 API 応答の `strategy_summary`（`strategy_name`, `strategy_mode`, `objective_name`, `objective_score`, `source_path`, `budget_*` 等）を正本とする
- `realtime_ml_diagnostics`（`attempted`, `success`, `failure_code`, `failure_message`, `failure_detail_code`, `failure_detail_message`）は **リアルタイム ML が試行され失敗した場合** に運用確認用として表示する（`attempted=true` かつ `success=false` のとき、レース詳細の予測結果カードに理由ブロックを出す）。`failure_detail_message` は要約メッセージの直下に本文として表示する。フィールド定義とコード一覧は `docs/spec/api-and-data-contract.md` §5.6 を正本とする
- `computed_minutes_before` / `applied_minutes_before` は予測レスポンスに含まれる（発走前分数の補正根拠）
- `single_race_opt_monitoring.selector_mode` や `runtime_minute_bucket` の**週次集計**は、REST 予測 JSON には含まれない。必要なら `artifacts/monitoring/mvp_weekly/` の成果物または `GET /api/monitoring/weekly/*` を参照する（単レース選択の実効モードはサーバ側 `VANGUARD_SINGLE_RACE_SELECTOR_MODE` または `PortfolioParams.single_race_selector_mode` に依存）

#### 3.2.1 予測種別・参照時点の必須表示（P17・予測正本ポリシー）

v3 PRO/PLAY 1 レース結果では、`decision`（**購入推奨** / **見送り** — `prediction-decision-labels.ts`）と**独立して**次を常時表示する（`PredictionSourceAudit` / `operations-guide.md` §5.0 参照）。

| フィールド                                           | ユーザー向け表示                                                                               |
| ---------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| `strategy_summary.strategy_name`                     | **予測種別**見出し（`prediction-source-labels.ts`。§9.9.2 翻訳表）                             |
| `fallback_used`                                      | `true` のとき **フォールバック** Badge                                                         |
| 劣化経路（realtime 以外等）                          | **通常と異なる経路** Badge + 短い注記（内部用語「パイプライン」等は出さない）                  |
| `computed_minutes_before` / `applied_minutes_before` | **発走まで: N 分 / 参照オッズ: 発走 N 分前 時点**（出馬表行の正本は §9.10.4 `entry_snapshot`） |
| `strategy_summary.budget_per_race`                   | **レース予算上限**（PRO 有効 `max_bet_per_race`。§9.4.5）                                      |
| `strategy_summary.total_recommended_bet`             | **推奨合計**                                                                                   |
| `realtime_ml_diagnostics`                            | `attempted=true` かつ `success=false` のとき失敗理由（`V2PredictionResult`）                   |

**禁止**: 「採用経路」見出し + 内部 enum 名の Badge 併記、リアルタイム ML / パイプライン CSV 等の運用者向け略語（§9.9.2）。

### 3.3 障害対応

- API エラー時はユーザー向けメッセージと再試行導線を表示する
- モデル未配置時はフォールバック挙動を明示する

### 3.4 Operator UX Doctrine（P16 Stage 0・Draft）

Vol.V §06-a の転写。Status: **Draft**（Stage 4 本番固定後に Stable へ格上げ）。

> **凍結注記（2026-05-25）**: §3.4 の Doctrine 自体は v3.0 にも継承される。ただし「§3.4.1 設計原則」の「`single_race_opt` の見た目を保つ」前提は廃止する（§1.1.2）。新設計では PRO mode の 1 レース画面が `single_race_opt` の代替となり、本 Doctrine は新 UI に直接適用される。実装段階で §3.4 を v3.0 に再構成する。

#### 3.4.1 設計原則

- **数式は隠してよい、理由は隠してはならない**: EV 値・Kelly 比率・MILP 制約値などの内部数値は UI に出さない。種別ラベル（例: 「期待値ゲート未達」）は必ず出す。**ユーザー向け画面に「内部数値は非表示」等のメタ注釈を載せない**（§9.9.1）。
- **戦術は正本の下位オプション（v3）**: PRO 1 レース画面では **標準 = 長期運用**がデフォルトであり、戦術（保守/分散/積極）は 4 択ボタンで任意指定する。legacy の `long_horizon` と `single_race_opt` を同列ボタンで選ぶ UI は v3 では採用しない（§9.4.5）。
- **上書き機能**: 本期は実装しない（Plan §10 #14）。将来実装する場合も `override_reason` 記録を必須とする。

#### 3.4.2 3 層 UX

| Layer    | ユーザーへの表現                                                 |
| -------- | ---------------------------------------------------------------- |
| LAYER 01 | 単体レースの **購入推奨 / 見送り**（`decision`）と理由ラベルのみ |
| LAYER 02 | EV ゲート・予算・ガードレールは非表示で自動適用                  |
| LAYER 03 | 理由種別ラベルのみ返却（数値詳細なし）                           |

#### 3.4.3 理由ラベル正本

| 出力源                                           | 正本                                                                | Frontend                                                                                  |
| ------------------------------------------------ | ------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- |
| API `no_bet_reason_code` / `no_bet_reason_label` | `src/vanguard/models/prediction.py`                                 | API 応答を優先。スナップショット読込時は `refresh_no_bet_display_labels()` でラベル再生成 |
| `guardrail_reasons`（日次・パイプ区切り）        | `frontend/src/constants/no-bet-labels.ts` `GUARDRAIL_REASON_LABELS` | Stage 2 で Badge 表示                                                                     |
| 週次 rollback / no_bet reason                    | 同上 `ROLLBACK_REASON_LABELS`                                       | `/monitoring` shrink インジケータ（Stage 2）                                              |
| Portfolio 内部 reason                            | 同上 `PORTFOLIO_NO_BET_REASON_LABELS`                               | race_decision 監査用                                                                      |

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
- EV ゲート系のユーザー向け文言は **「優位性が低い」** を用いる（旧「弱い」表記は禁止）。正本は `NO_BET_REASON_LABELS` / `no-bet-labels.ts`（§3.4.3）
- 券種別理由は **券種バッジ → テキスト** の順で表示する（`V2PredictionResult`）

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

- 失敗時は `job_id` を保持して復元可能とする（URL `jid` + `localStorage`）
- フォールバック実行時は UI で明示表示する
- URL `pv=<prediction_version>` 指定時は **vessel スコープ内**で該当版を優先取得し、未存在時は latest へフォールバックする（§9.10）
- PRO / PLAY 1 レース詳細では **同一の予測履歴 UI**（`PredictionTimelinePanel`）を用いる（§9.10）

### 7.3 予測モード詳細（運用固定）

- `long_horizon`: 長期運用の生存性を優先する
- `single_race_opt`: 単レース期待利益を優先する

`single_race_opt` の運用ルール:

1. **オッズスナップショット**: 予測 API は `odds_anomaly` の分前別オッズを出走表に適用する。実運用で**発走約 30 分前**付近の表示を多用する前提とし、バックテスト・メタ構築の t6（T-30）経路と整合させる（詳細は `optimization-design.md` §6.4）。
2. **legacy UI のみ**: 詳細オプションは `single_race_opt` 選択時のみ表示する（`/race/[raceId]`）。v3 PRO 1 レースでは §9.4.5 の戦術 4 択に集約する
3. **legacy UI プリセット**: 5 プリセット（保守/標準/分散/攻め/勝負）は `GET /api/predictions/single-race-options` を正本として取得する（API キー `aggressive` が攻め・`gamble` が勝負・`diversify` が分散）
4. カバー通過（第2段）は **legacy `/race/*` UI の `single_race_opt` 詳細オプション**（`cover_pass_enabled`）でのみ有効化する。v2 PRO 戦術（保守 / 分散 / 積極）は **常 OFF**（§9.4.5）。`long_horizon` では当該ロジックを使わない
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

- **PRO**（`var/predictions/`）:
  - `GET /api/races/{race_id}/prediction/latest`
  - `GET /api/races/{race_id}/prediction/{prediction_version}`
  - `GET /api/races/{race_id}/prediction/snapshots`
  - `DELETE /api/races/{race_id}/prediction/{prediction_version}` または `POST .../{prediction_version}/delete`（1 件削除）
  - `DELETE /api/races/{race_id}/prediction/snapshots` または `POST .../snapshots/delete`（全削除）
- **PLAY**（`var/play_mode/{session_id}/predictions/` — セッションスコープ）:
  - `GET /api/play/sessions/{session_id}/races/{race_id}/prediction/latest`
  - `GET /api/play/sessions/{session_id}/races/{race_id}/prediction/{prediction_version}`
  - `GET /api/play/sessions/{session_id}/races/{race_id}/prediction/snapshots`
  - `DELETE .../prediction/{prediction_version}` または `POST .../{prediction_version}/delete`
  - `DELETE .../prediction/snapshots` または `POST .../snapshots/delete`

Frontend は `createPredictionSnapshotClient(vessel, playSessionId)` で上記を切り替える（`frontend/src/lib/prediction-snapshot-client.ts`）。契約詳細は `api-and-data-contract.md` §4.7–§4.9・§4.13。

### 7.5 エラー表示・フォールバック方針（詳細）

1. 一覧取得失敗時は日付選択状態を保持し、再試行導線を表示する
2. 予測失敗時は `job_id` 単位で再監視可能にする
3. `NO_BET` 時は券種別の理由・次アクション・運用状態（**警告** / **停止**）を表示する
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

### 7.9 Cloudflare Tunnel / Google OAuth 運用注意（Phase 5 正本）

Web/API 公開は **Cloudflare Tunnel**（`cloudflared`）、SSH は割当ポート公開を標準とする。**アプリ認証は Google OAuth（Auth.js）のみ**であり、Cloudflare Access は **2026-05-29 に廃止済**（Tunnel は維持）。切替証跡: [`multi_user_auto_predict_phase5_cutover_20260529.md`](../analysis/evidence/multi_user_auto_predict_phase5_cutover_20260529.md)。

**本番（同一ホスト・API は `keiba-lab.com` 配下の `/api` のみ）**: Next.js が **`/api` を FastAPI（NAS 上 `localhost:8000`）へリバースプロキシ**する。ブラウザは **`https://keiba-lab.com`** オリジンのみを見る。

```text
ブラウザ -> keiba-lab.com/... -> Cloudflare Tunnel -> NAS localhost:3000 (Next)
ブラウザ -> keiba-lab.com/api/... -> Next リバプロ -> NAS localhost:8000 (FastAPI)
```

**認証フロー（概要）**:

```text
未ログイン -> /login -> Google OAuth -> Auth.js セッション
  -> POST /api/internal/auth/upsert-on-login (HMAC 署名)
  -> status=active: /pro  |  pending: /pending  |  disabled: 403
```

| 経路                                               | 認証                   | 備考                                      |
| -------------------------------------------------- | ---------------------- | ----------------------------------------- |
| `https://keiba-lab.com/*`（Tunnel 経由）           | Google OAuth           | 未認証は `/login` へリダイレクト          |
| `http://192.168.x.x:3000`（LAN 直）                | **なし**（到達し得る） | compose は LAN 公開を最小化すること       |
| `curl https://keiba-lab.com/api/...`（ヘッダなし） | **401**                | CF Access 302 ではなく API が fail-closed |

**Google OAuth 設定（本番）**:

- **Authorized redirect URI**: `https://keiba-lab.com/api/auth/callback/google`
- **環境変数**: `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `AUTH_SECRET`, `AUTH_URL=https://keiba-lab.com`
- **内部 HMAC**: `VANGUARD_INTERNAL_AUTH_SECRET`（Next プロキシ ↔ FastAPI 共有。本番必須）

ローカル Docker は `docker-compose.dev.yml` が `AUTH_URL=http://127.0.0.1:3000` に上書きする。Google Console に `http://127.0.0.1:3000/api/auth/callback/google` を別途登録すること。

**別構成（API 専用サブドメインの例）**: フロントと API を別 Public hostname に分ける場合の参照図である。`.env.example` の `NEXT_PUBLIC_API_URL` と Tunnel の **Public hostname** を一致させる。

```text
ブラウザ -> api.keiba-lab.com -> Cloudflare -> Tunnel -> NAS localhost:8000
```

運用注意:

1. Tunnel 経由のアクセスは **Auth.js セッション**で保護する（Cloudflare Access は使わない）
2. LAN 直アクセス（例: `http://192.168.1.50:3000`）は Tunnel 非経由のため認証なしで到達し得る — **LAN から compose ポートを公開しない**
3. 未登録 Google アカウントは `pending` 作成後 `/pending`（admin 承認待ち）
4. 公開設定で `/monitoring` が 404 の場合は、Tunnel の向き先が `localhost:3000` であることを確認する
5. 切替スモーク: `uv run task app:smoke-multi-user-cutover`（NAS 上は `--api-base http://127.0.0.1:8000`）。手順正本は [`operations-guide.md`](../guide/operations-guide.md) §5.9
6. LAN 内から `ssh.keiba-lab.com:15722` へ接続できない場合がある（ヘアピン NAT 非対応）。その場合は外部回線で試験すること
7. Web 公開は Cloudflare Tunnel を利用し、SSH 公開（`15722`）のみを外部開放すること

## 8. v3.0 Draft 付録 — 現行 UI 棚卸し（P17 Stage 0a）

Status: **Draft**（2026-05-26 起票。Stage 0b で PRO/PLAY フロー・影響プレビュー UX を凍結する）。

正本 evidence: [`doctrine_integration_P17_stage0a_inventory_20260526.md`](../analysis/evidence/doctrine_integration_P17_stage0a_inventory_20260526.md)

### 8.1 ルート一覧（Next.js App Router）

| ルート           | ファイル                                  | 画面名               | 凍結状態             |
| ---------------- | ----------------------------------------- | -------------------- | -------------------- |
| `/`              | `frontend/src/app/page.tsx`               | 中央競馬レース一覧   | 凍結（バグ修正のみ） |
| `/race/[raceId]` | `frontend/src/app/race/[raceId]/page.tsx` | レース詳細・予測実行 | 凍結                 |
| `/monitoring`    | `frontend/src/app/monitoring/page.tsx`    | 週次運用状況         | 凍結                 |

グローバルレイアウト: `frontend/src/app/layout.tsx`（ヘッダーナビ: 「予測」「週次状況」）。

**Stage 2 以降の配置方針**: 新 UI は `frontend/app/v2/` に並走実装し、Stage 4 で legacy 隔離・昇格する（§1.1.1）。

### 8.2 画面遷移図（現行 v2.x）

```mermaid
flowchart TD
  layout[layout.tsx ヘッダー]
  home["/ レース一覧"]
  detail["/race/raceId レース詳細"]
  mon["/monitoring 週次状況"]

  layout --> home
  layout --> mon
  home -->|"日付・競馬場選択 → カードクリック"| detail
  detail -->|"戻る（date/course クエリ保持）"| home
  mon -->|"← トップ"| home
```

クエリパラメータ:

| 画面             | パラメータ                    | 用途                           |
| ---------------- | ----------------------------- | ------------------------------ |
| `/`              | `date`, `course`              | 選択日・競馬場（URL と同期）   |
| `/race/[raceId]` | `date`, `course`, `pv`, `jid` | 一覧復帰用・予測版・ジョブ復元 |

### 8.3 画面別機能・データ要件

#### 8.3.1 レース一覧（`/`）

| 項目             | 内容                                                                  |
| ---------------- | --------------------------------------------------------------------- |
| 主機能           | 日付選択、競馬場タブ、レースカード一覧                                |
| コンポーネント   | `DateSelector`, `RaceList`, `RaceCardTable`（一覧側は `RaceList` 内） |
| API              | `GET /api/races/dates`, `GET /api/races?date=`                        |
| クライアント状態 | `date`, `selectedCourseCd`（URL `history.replaceState` と同期）       |
| エラー           | 取得失敗メッセージ、Skeleton ローディング                             |

#### 8.3.2 レース詳細（`/race/[raceId]`）

| 項目           | 内容                                                                                                                                                                                                                                                       |
| -------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 主機能         | 出馬表、予測結果表示、予測実行、評価、スナップショット切替                                                                                                                                                                                                 |
| コンポーネント | `RaceCardTable`, `PredictionResultCard`, shadcn `Accordion` / `Card` / `Button`                                                                                                                                                                            |
| 予測モード     | `long_horizon`（長期運用） / `single_race_opt`（単体レース最適化）— §1.1.2 で廃止予定                                                                                                                                                                      |
| 単体最適化 UI  | 5 プリセット（保守/標準/分散/攻め/勝負）、9 数値パラメータ、カバー通過オプション                                                                                                                                                                           |
| API（読取）    | `GET /api/races/{id}`, `GET .../prediction/latest`, `GET .../prediction/{version}`, `GET .../prediction/snapshots`, `GET .../prediction/{version}/evaluation`, `GET /api/predictions/single-race-options`, `GET /api/predictions/single-race-ui-overrides` |
| API（書込）    | `POST /api/races/{id}/refresh`, `POST /api/races/{id}/predict`, `POST .../prediction/evaluate`, `PUT /api/predictions/single-race-ui-overrides`                                                                                                            |
| 非同期         | `GET /api/jobs/{jobId}` ポーリング（最大 45 回・指数バックオフ）                                                                                                                                                                                           |
| 永続化         | `localStorage`: ジョブ ID（`prediction-job.ts`）、UI prefs（`race-predict-ui-prefs.ts`）、サーバ側 UI overrides（persistence 有効時）                                                                                                                      |
| Operator UX    | `PredictionResultCard` が `no_bet_reason_*`・券種別 NO_BET・`realtime_ml_diagnostics`・PAT 指示を表示（§3.4）                                                                                                                                              |

#### 8.3.3 週次運用状況（`/monitoring`）

| 項目     | 内容                                                                                    |
| -------- | --------------------------------------------------------------------------------------- |
| 主機能   | CG-1 件数蓄積、推奨アクション推移（5 週）、ローリング 8 週安定性、券種別指標            |
| API      | `GET /api/monitoring/weekly/progress`, `/recent-actions`, `/rolling-history`, `/latest` |
| データ源 | `artifacts/monitoring/mvp_weekly/`（CLI 週次パイプライン出力。UI から起動不可）         |
| 制約     | `single_race_opt_monitoring` が混入しうる（§1.1.2 過渡期タブー）                        |

### 8.4 コンポーネント階層（主要）

```text
layout.tsx
├── page.tsx (Home)
│   ├── DateSelector
│   └── RaceList
├── race/[raceId]/page.tsx
│   ├── RaceCardTable
│   ├── PredictionResultCard  ← no-bet-labels.ts / format-utils
│   └── 予測実行 Card（モード切替・single_race Accordion）
└── monitoring/page.tsx
    └── Card ×4（CG-1 / 推奨アクション / ローリング / 券種別）
```

共有 UI: `frontend/src/components/ui/*`（shadcn/ui）。型: `types.ts` + OpenAPI 生成 `types.generated.ts`。

### 8.5 PRO / PLAY 2 vessel マップ草案（Stage 0b 凍結前）

| 現行（凍結 v2.x）                | PRO mode（v3.0 目標）                                         | PLAY mode（v3.0 目標）                                      |
| -------------------------------- | ------------------------------------------------------------- | ----------------------------------------------------------- |
| `/` レース一覧                   | PRO ダッシュボード + レース一覧（**起動時デフォルト**）       | 本格画面からの **二次導線** で PLAY 開始 → レース選択       |
| `/race/[id]` + `long_horizon`    | PRO 1 レース画面（3 層 UX・内部数値非表示）                   | PLAY 1 レース（残額中心・簡素 UI）                          |
| `/race/[id]` + `single_race_opt` | PRO 1 レースに統合（プリセットは PRO 内「戦術」として再設計） | PLAY 専用フロー（器分離・統計非混入）                       |
| `/monitoring`                    | PRO 監視（`mvp_weekly` 正本・auto-halt 状態）                 | PLAY セッション統計のみ（`var/play_mode/`・本格統計非混入） |
| モード切替（同一画面内トグル）   | **廃止** → PRO 暗黙宣言 + PLAY は例外起動時のみ明示           | 同上                                                        |
| `PUT single-race-ui-overrides`   | 影響プレビュー 2 段階ガードへ置換（Vol.VI §04）               | PLAY では永続 override 禁止                                 |
| ヘッダー「予測 / 週次状況」      | PRO: 予測・監視・設定                                         | PLAY: セッション・残額のみ                                  |

### 8.6 Stage 0a 完了基準（Plan §5.17）

- [x] ルート・画面・遷移の列挙（本節 §8.1–§8.2）
- [x] API / 永続化 / コンポーネント階層（§8.3–§8.4）
- [x] PRO/PLAY マップ草案（§8.5 — Stage 0b 合議で凍結）
- [ ] Stage 0b: 影響プレビュー UX ワイヤ・理由ラベル/shrink UI 詳細・統計連続性方針の PR 凍結 — **草案は §9**（合議承認待ち）

## 9. v3.0 Draft — 設計凍結（P17 Stage 0b）

Status: **Frozen**（2026-05-26 三者合議可決 — [minutes](../analysis/evidence/doctrine_integration_P17_stage0b_council_minutes_20260526.md)）。**Frozen supplement 2026-05-26**: §9.8 ビジュアル方針（ユーザー意思決定 — [evidence](../analysis/evidence/doctrine_integration_P17_visual_design_policy_20260526.md)）。**Frozen supplement 2026-05-26**: §9.9 ユーザー向け表記規約（用語・日時）。**Frozen supplement 2026-05-26**: §9.9.6 PAT 買い方表示。**Frozen supplement 2026-05-26**: §9.10 予測履歴（PRO/PLAY 同等 UX）。**Frozen supplement 2026-05-26**: §9.8.7 カラーモード（初版ライトのみ）。**Frozen supplement 2026-05-26**: §9.2.1 モード UX（PRO 既定・PLAY 例外）— [evidence](../analysis/evidence/doctrine_integration_P17_mode_ux_pro_default_20260526.md)。**Frozen supplement 2026-05-26**: §9.8.8 / §9.8.9 ビジュアルリフレッシュ要件 v0.1（デザイントークン・コンポーネント別仕様）— [evidence](../analysis/evidence/doctrine_integration_P17_stage3b_visual_refresh_requirements_20260526.md)。

正本 evidence: [`doctrine_integration_P17_stage0b_freeze_draft_20260526.md`](../analysis/evidence/doctrine_integration_P17_stage0b_freeze_draft_20260526.md)

合議パック: [`doctrine_integration_P17_stage0b_council_pack_20260526.md`](../analysis/evidence/doctrine_integration_P17_stage0b_council_pack_20260526.md)

Plan 正本: [`doctrine-integration-plan.md`](../../work/plan/doctrine-integration-plan.md) §5.17.1–§5.17.6.3

### 9.1 新 UI ルート設計（凍結案）

| ルート（v3.0）         | vessel | 画面                                                                   | 備考                                                                                                                            |
| ---------------------- | ------ | ---------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| `/`                    | PRO    | **本格ホーム**（ダッシュボード）                                       | **起動時デフォルト**。`/pro` へリダイレクト可                                                                                   |
| `/pro`                 | PRO    | 本格ダッシュボード（週次サマリ・shrink・思想整合・性能要約）           | 旧 `/monitoring` を統合。**P13** `V2DoctrineAlignmentPanel`（`#doctrine-alignment`）。初回アクセスで PRO セッションを暗黙宣言可 |
| `/pro/races`           | PRO    | レース一覧                                                             | 旧 `/` の PRO 版                                                                                                                |
| `/pro/race/[raceId]`   | PRO    | PRO 1 レース（3 層 UX）                                                | 正本 **長期運用** + 任意 **戦術**（§9.4.5.1 `ProRaceTacticField`）                                                              |
| `/pro/settings`        | PRO    | 設定（影響プレビュー 2 段階）                                          | 数値はプレビュー時のみ。**遊びモード開始**の補助導線を置いてよい                                                                |
| `/play`                | PLAY   | **レース選択へリダイレクト**                                           | 旧「残額ハブ」は廃止。`/play/races` が PLAY のホーム（§9.2.1）                                                                  |
| `/play/races`          | PLAY   | レース選択                                                             | 残額 0 ではレース選択不可・**本格運用に戻る**（§9.2.1）                                                                         |
| `/play/race/[raceId]`  | PLAY   | PLAY 1 レース                                                          | **買い方** 通常/勝負（§9.4.6）。残額はサイトヘッダ帯（§9.2.1）                                                                  |
| `/play/settings`       | —      | **廃止**（`/play/races` へリダイレクト）                               | 開始時予算・残額はヘッダ帯で表示（§9.2.1）                                                                                      |
| `/legacy`              | —      | 旧 UI トップ（レース一覧）                                             | **参照用**。本番日常は `/pro`                                                                                                   |
| `/legacy/monitoring`   | —      | 旧週次モニタリング（参照用）                                           | CG-1・推奨アクション 5 週・ローリング・券種別。**正本は Dev `/dev/pro` 週次タブ**（§9.12.8）                                    |
| `/legacy/race/[id]`    | —      | 旧 1 レース画面                                                        | **長期運用**のみ推奨。`single_race_opt` は API 410                                                                              |
| （301）                | —      | `/monitoring` → `/legacy/monitoring`、`/race/:id` → `/legacy/race/:id` | 旧ブックマーク互換（`next.config.ts`）                                                                                          |
| `/dev/pro`             | —      | Dev ダッシュボード（§9.11 + §9.12）                                    | 性能タブ統合。**週次タブ**に旧 `/legacy/monitoring` 相当（CG-1 詳細・推奨 5 週表）+ **P13** 思想整合。`/pro` からの導線なし     |
| `/dev/pro/performance` | —      | （301）→ `/dev/pro`                                                    | 旧ブックマーク互換。`?section=` を引き継ぐ                                                                                      |
| `/dev/pro/races`       | —      | Dev レース一覧                                                         | 同上                                                                                                                            |
| `/dev/pro/race/[id]`   | —      | Dev PRO 1 レース（内部数値開示）                                       | 同上                                                                                                                            |
| `/dev/pro/settings`    | —      | Dev 設定（preview GET のみ）                                           | mutation commit 不可                                                                                                            |
| `/dev/pro/predictions` | —      | Dev 予測履歴                                                           | 同上                                                                                                                            |
| （クライアント）       | —      | `/pro/doctrine` → `/pro#doctrine-alignment`                            | 旧 P13 専用画面のブックマーク互換                                                                                               |
| （クライアント）       | —      | `/dev/pro/doctrine` → `/dev/pro?section=weekly#doctrine-alignment`     | 同上                                                                                                                            |

**Stage 4 以降**: `/v2/*` は `/pro`・`/:path*` へ 301。並走実装だった `frontend/src/app/v2/` は `(operator)/` に昇格済み（§1.1.4・[Stage 4 証跡](../analysis/evidence/doctrine_integration_P17_stage4_release_20260527.md)）。

**Dev UI（§9.11）**: `/dev/*` は **Vol.VI の vessel ではない**。API は常に `session_mode=pro` を使用する閲覧専用ルート群である。

### 9.2 PRO / PLAY セッションフロー（凍結案）

**製品モデル**（§9.2.1 追補）: 日常運用は **本格運用（PRO）** が正である。**遊びモード（PLAY）** は「今日だけ別予算で試す」例外であり、PRO と同列の起動選択肢として並べない。器分離（統計・ストレージ）は §9.6・`system-design.md` §7.3 のとおり不変である。

```mermaid
flowchart TD
  start[アプリ起動] --> proDash[/pro 本格ホーム]
  proDash --> proList[/pro/races]
  proList --> proRace[/pro/race/id]
  proRace --> proList
  proDash --> proSettings[/pro/settings]
  proDash --> playConfirm{遊びモードを開始}
  proSettings --> playConfirm
  playConfirm -->|予算入力と確認| playList[/play/races]
  playList --> playRace[/play/race/id]
  playRace --> playList
  playList -->|残額 0| playEnd[本格運用に戻る]
  playEnd --> proDash
```

**凍結規律**（Plan §5.17.3）:

- **PRO 既定**: 起動時は本格ホームへ。PRO セッションは初回本格画面アクセスで **暗黙宣言** してよい（localStorage / sessionStorage の vessel 保持）。
- **PLAY 例外**: 遊びモードは **予算入力（`initial_budget_jpy`）+ 確認** を必須とする。本格の成績に含まれない旨を確認ダイアログまたは同等 UI で明示する。
- セッション中の vessel 切替は **原則禁止**。例外は AlertDialog で「遊びモードの記録は本格運用の成績に含まれない」確認必須。
- PLAY 残額 0 では次レースへ進めず、**本格ホームへ戻る**（リチャージ UI は follow-up）。
- **PLAY 再予測**: 同一レースは **購入確定** または **見送り確定** まで再予測可能である。`NO_BET` は分析結果のみでレース確定しない（直前オッズ更新後の再評価を想定）。`BET` 時は `pending` となり購入パネル表示後も再予測できる。

#### 9.2.1 導線・ナビゲーション（Frozen supplement 2026-05-26）

正本 evidence: [`doctrine_integration_P17_mode_ux_pro_default_20260526.md`](../analysis/evidence/doctrine_integration_P17_mode_ux_pro_default_20260526.md)

| 配置                       | 判定       | 規範                                                                                                                   |
| -------------------------- | ---------- | ---------------------------------------------------------------------------------------------------------------------- |
| 起動時 PRO/PLAY 二択ハブ   | **非推奨** | `/` または `/v2` をモード選択専用画面にしない                                                                          |
| ヘッダーに PLAY 常時タブ   | **不可**   | Plan §5.17.3 と同旨。本格ナビのみ常時表示                                                                              |
| 本格ホーム・設定の浅い階層 | **推奨**   | 「遊びモードで試す」等の **二次導線**                                                                                  |
| PLAY セッション中          | 必須       | PLAY 専用サブナビ（**レース選択**）+ **本格運用モードに戻る**（確認付き）+ **サイトヘッダ直下の残額帯**（§9.2.1 追補） |
| 各レース画面でのモード切替 | **不可**   | レース判断中に器を変えない                                                                                             |

**本格ナビ（常時）**: ホーム / レース一覧 / 設定（ユーザー向けラベル。内部 `vessel` 名は出さない）。

**遊びナビ（PLAY セッション中のみ）**: **レース選択** / **本格運用モードに戻る**。

#### 9.2.1a PLAY 残額帯（Frozen supplement 2026-05-26 UX follow-up）

| 項目           | 規範                                                                                                                                                |
| -------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| コンポーネント | `V2PlayBalanceBar`（`frontend/src/components/v2/v2-play-balance-bar.tsx`）                                                                          |
| 配置           | **サイトヘッダ**（`V2LayoutShell`）のサブナビ直下。PLAY セッション中は **全 PLAY 画面で常時表示**（レース選択・1 レース・設定リダイレクト先を含む） |
| 表示形式       | 左: **残額** ラベル + Wallet アイコン / 右: **`{残額} 円 / {開始時予算} 円`**（開始時予算は `text-sm`・薄色。残額はコーラル accent・`text-lg`）     |
| データ         | `V2PlaySessionProvider` + `useV2PlaySession()`（`frontend/src/lib/v2-play-session-context.tsx`）。購入確定後の `reload` もヘッダに反映              |
| 廃止           | `/play` 残額専用ハブ、`/play/settings` 読取専用画面、レース一覧 `headerExtra` 残額、1 レース sticky 内残額帯（`V2RaceStickyHeader` から除去）       |
| 残額 0         | レース選択画面・1 レース画面でメッセージ + **本格運用に戻る**。ヘッダ帯は `0 円 / {開始時} 円` を表示しうる（§9.2 凍結規律）                        |

**Stage 2 並走ギャップ**: 初版 `/v2` 二択カード・ナビの本格/遊び並列は過渡実装である。§9.2.1 準拠の follow-up PR で解消する。

#### 9.2.2 モード関連のユーザー向け表記（§9.9 追補）

| 用途             | 表示（正）                                       | 禁止（例）                                               |
| ---------------- | ------------------------------------------------ | -------------------------------------------------------- |
| モード名         | **本格運用** / **遊びモード**                    | `PRO`/`PLAY` 単独、`vessel`、`session_mode`              |
| 起動・続行       | **続ける** / **本格運用を始める**                | セッション宣言、declare、Stage 2                         |
| PLAY 開始        | **遊びモードを始める**                           | PLAY セッション、使い切り、session: `play_…`             |
| PLAY 終了        | **本格運用に戻る**                               | モード選択へ（一般ユーザー向け中間画面を主導線にしない） |
| PLAY ナビ終了    | **本格運用モードに戻る**                         | 「本格に戻る」等の短縮表記は使用しない                   |
| 切替確認         | **遊びモードの記録は本格運用の成績に含まれない** | 統計汚染、mvp_weekly、器                                 |
| 開発・並走バナー | **非表示**                                       | P17、Stage 2、`/v2/*` 並走                               |

内部実装名（`declareProSession`・`V2Vessel` 等）はコード・API のみ。画面ラベルは `frontend/src/lib/v2-mode-labels.ts` に集約する。

### 9.3 Operator UX — 理由ラベル・shrink 表示（凍結案）

| 要素                      | 表示場所                                  | 表示内容                                                                                    | 非表示                                                         |
| ------------------------- | ----------------------------------------- | ------------------------------------------------------------------------------------------- | -------------------------------------------------------------- |
| `no_bet_reason_label`     | PRO/PLAY 1 レース結果                     | 種別ラベル + `no_bet_next_action`                                                           | EV・Kelly・MILP 内部値                                         |
| `decision`                | 同上（Badge）                             | **購入推奨** / **見送り**（`prediction-decision-labels.ts`）                                | `BET` / `NO_BET` 生表示                                        |
| 予測種別・参照時点        | 同上（`PredictionSourceAudit`）           | §3.2.1・`prediction-source-labels.ts`                                                       | 採用経路・内部略語                                             |
| 券種別見送り理由          | **Dev `/dev/pro` のみ**（アコーディオン） | **券種別の見送り理由**（`no_bet_*_by_bet_type` ラベル）                                     | Operator `/pro`・`/play` では非表示。閾値数値・`NO_BET` 生表示 |
| 運用の状態（旧 shrink）   | PRO / Dev ダッシュボード                  | **いまの運用の状態**等の平易ラベル（§9.12.9・`resolveShrinkPhaseLabel`）                    | `shrink` / `continue` 生値・乗数の生値                         |
| auto-halt                 | PRO ダッシュボード                        | 停止シグナル(監視) — 発火条件の参考表示。運用正本は「運用の指示」（operations-guide §4.2）  | —                                                              |
| `realtime_ml_diagnostics` | 1 レース（失敗時のみ）                    | 既存 v2.x 同等                                                                              | —                                                              |
| 予測履歴（Timeline）      | PRO/PLAY 1 レース                         | `PredictionTimelinePanel` — 実行日時・購入推奨/見送り・戦略・点数・金額（§9.10）            | `prediction_version` 生表示                                    |
| 推奨馬券（PAT）           | PRO/PLAY 1 レース                         | `PatInstructionPanel` compact 表記（§9.9.6）                                                | 馬名付き 1 点 1 行                                             |
| PLAY 購入確定             | PLAY 1 レースのみ                         | `V2PredictionResult` 内 `V2PlayPurchaseActions` — 表示中 run と `race_decisions` 一致時のみ | —                                                              |

正本ラベル: `frontend/src/constants/no-bet-labels.ts`（P16 Stage 0）。v3.0 では Badge + Tooltip コンポーネントに統一（Stage 2）。

### 9.4 影響プレビュー UX（Vol.VI §04・凍結案）

**API（Stage 1 + follow-up 2026-05-26）**:

| メソッド | パス                              | 役割                                                                   |
| -------- | --------------------------------- | ---------------------------------------------------------------------- |
| `GET`    | `/api/portfolio/budget`           | 有効予算スナップショット（`budget_profile` + runtime override マージ） |
| `POST`   | `/api/portfolio/mutation/preview` | 影響計算 + `preview_hash`                                              |
| `POST`   | `/api/portfolio/mutation/commit`  | **`preview_hash` 必須**（不一致・省略は 422）                          |

OpenAPI 正本: `PortfolioBudgetSnapshot` / `PortfolioMutationPreviewResponse`（`kelly_bankroll_before_jpy` / `kelly_bankroll_after_jpy` 含む）。

#### 9.4.1 予算設定の正本レイヤ（follow-up 2026-05-26）

PRO 設定 UI が触るのは **予算層のみ**である。券種戦略 TOML とは分離する。

| レイヤ           | パス                                                  | 内容                                                                                                 | UI からの更新                                                                                 |
| ---------------- | ----------------------------------------------------- | ---------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------- |
| 予算正本         | `configs/portfolio/budget_profile_5000_180000.toml`   | `kelly_bankroll`（年間予算・Kelly 母数）、`max_bet_per_race`、`max_bet_per_day`、`kelly_fraction` 等 | **直接は書かない**（参照のみ）。月初の正規更新は `uv run task analysis:update-kelly-bankroll` |
| runtime override | `var/portfolio_runtime/active_overrides.toml`         | UI commit で確定した mutation の上書きキー                                                           | **commit で上書き**                                                                           |
| preview 一時保存 | `var/portfolio_mutation_previews/{preview_hash}.json` | `preview_hash` 検証用（TTL 1 時間）                                                                  | preview API が自動作成。**commit 後も参照**                                                   |
| 券種戦略         | `artifacts/portfolio_opt/best_portfolio_config.toml`  | 券種重み・EV 閾値等                                                                                  | **触らない**                                                                                  |

**Docker**: `./artifacts` は **read-only** マウントのため、runtime override / preview 一時保存は **`./var` bind mount 配下のみ**に書く（§9.4.4）。`artifacts/portfolio_runtime/` 等への書込は PermissionError → API **500** となる。

**有効値** = 予算正本を読み、`active_overrides.toml` が存在すれば同一キーを上書きマージした結果。`preview` / `commit` の before 計算および `GET /api/portfolio/budget` はこの有効値を正とする。

**PLAY mode**: 遊び予算はセッション開始時の `initial_budget_jpy` のみ。本節の PRO 予算レイヤとは無関係。

#### 9.4.2 PRO 設定画面（`/pro/settings` — follow-up 2026-05-26）

実装: `frontend/src/components/v2/v2-portfolio-settings.tsx`。

| ブロック                     | 内容                                                                    |
| ---------------------------- | ----------------------------------------------------------------------- |
| **現在の設定**（読取専用）   | 有効値の総資金・1 レース上限・1 日上限。runtime override 適用時は注記   |
| **編集**（1 画面・タブなし） | 下記 3 セクションを常時表示。マウント時に有効値でフォームをプリフィル   |
| **プレビュー**               | 必須 3 項目 + 資金調整時は総資金 before → after                         |
| **確定**                     | AlertDialog 二次確認 → commit 後に `GET /api/portfolio/budget` で再取得 |

**編集セクション**（内部キー名は UI に出さない）:

| セクション | ラベル                                                           | 対応 `mutation_kind`  |
| ---------- | ---------------------------------------------------------------- | --------------------- |
| ベット上限 | 1 レース上限（円）・1 日上限（円）                               | `parameter_change`    |
| 総資金     | 総資金（円）— Kelly 母数。臨時調整用（月初正規更新はスクリプト） | `bankroll_adjustment` |
| 一時調整   | ベットサイズ乗数（0〜1）・期限日 — 縮小稼働用                    | `temporary_guardrail` |

**mutation 種別の選び方**: 変更種別タブは設けない。フォーム値と読込時の有効値を比較し、**変更が 1 種類だけ**のときのみプレビューを許可する。複数セクションを同時に変えた場合はエラー表示とする。一時調整は **期限日が空の間は変更対象に含めない**（ベット上限・総資金のみ触る誤判定を防ぐ）。

**資金調整 UI**: `bankroll_delta_jpy`（入出金差分）は **UI から削除**。`kelly_bankroll` の直接指定のみ（API フィールドとして `bankroll_delta_jpy` は残置可）。

**UI 2 段階ガード**（Stage 2 凍結 — 構造は維持）:

1. **編集** — 上記 3 セクション
2. **プレビュー** — 必須 3 項目を**ユーザー向け日本語**で表示（Plan §5.17.4 / §9.9）。内部キー名・監視略語（`stake` / `max_drawdown` / `DD` / `採用ゲート PASS` 等）は **禁止**
   - **運用上の見通し**（総合）— 現時点の運用基準の範囲内 / 注意 / 週次実績不足のいずれかを先頭に表示
   - **1 レースあたりの購入上限** — 変更前 → 変更後（円・%）
   - **1 レースあたりの平均購入額（目安）** — 直近 4 週実績に基づく試算。データ不足時は「試算不可」と理由文（`— → —` のみ禁止）
   - （資金調整時）**総資金** before → after
3. **確定** — 「この変更を適用する」二次確認

**実装**: 文言変換は `frontend/src/lib/portfolio-preview-copy.ts`、表示は `PreviewMandatoryItems`（`v2-portfolio-settings.tsx`）。日時は `formatJstTimestamp`（§9.9.3）。

**一時調整**（ガードレール乗数）: 期限日必須（date picker）。期限なしで `temporary_guardrail` としてプレビューすることは UI・API 双方で不可。

**PLAY mode**: 影響プレビュー対象外（使い切りセッション。`total_bankroll` 連動なし）。

#### 9.4.3 予算レイヤとライブ予測（2026-05-26 配線済み）

| 項目                   | 状態                                                                                                                                                             |
| ---------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 設定 UI / mutation API | `budget_profile` + `active_overrides` を有効値として参照・書込                                                                                                   |
| ライブ予測 API         | `prediction_service._load_portfolio_params()` が `best_portfolio_config.toml` に **予算正本 + `active_overrides` をマージ**して読込。commit 後はキャッシュを破棄 |
| 正規の年間予算更新     | UI 資金調整は臨時用。月初は `analysis:update-kelly-bankroll`（50% / 100% ルール）                                                                                |

実装: `load_params_from_toml(..., runtime_override_path=...)` / `portfolio_toml.load_effective_budget_dict()`。

#### 9.4.4 PRO mutation ランタイム書込（Docker follow-up 2026-05-26）

PLAY セッション（`VANGUARD_PLAY_MODE_DIR`）と同様、mutation preview / commit の書込先は **Git 管理外の `var/`** とする。`docker-compose.yml` では `./artifacts:/app/artifacts:ro` のため `artifacts/` 配下へは書けない。

| 環境変数                                   | ホスト既定                                    | コンテナ（compose 既定）                           |
| ------------------------------------------ | --------------------------------------------- | -------------------------------------------------- |
| `VANGUARD_PORTFOLIO_RUNTIME_OVERRIDE_PATH` | `var/portfolio_runtime/active_overrides.toml` | `/app/var/portfolio_runtime/active_overrides.toml` |
| `VANGUARD_PORTFOLIO_MUTATION_PREVIEW_DIR`  | `var/portfolio_mutation_previews`             | `/app/var/portfolio_mutation_previews`             |

実装: `src/vanguard/config.py` `ApiSettings` / `portfolio_mutation_service.py`。`.gitignore` で `var/portfolio_runtime/`・`var/portfolio_mutation_previews/` を除外する。

#### 9.4.5 v2 ライブ予測の予算・戦術（follow-up 2026-05-26）

`session_mode=pro|play` の v3 Web UI 経由予測（`_uses_v2_simple_budget`）に適用するルール。legacy `/race/[id]` やバックテスト（`portfolio_simulator`）は本節の対象外である。

| 項目                     | v2 ライブ予測の挙動                                                                                                                                                                                                                                                            |
| ------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **予算正本**             | PRO: `budget_profile` + `active_overrides` の **有効 `max_bet_per_race`**（§9.4.1–§9.4.3）。PLAY: セッション残額                                                                                                                                                               |
| **重賞特例**             | **無効**。`grade_special_target` は常に `false`。倍率・重賞 cap・重賞日次枠は適用しない                                                                                                                                                                                        |
| **正本戦略（未指定時）** | `strategy_mode=long_horizon` — ポートフォリオ MILP。1 レース cap = PRO 有効予算                                                                                                                                                                                                |
| **戦術（任意）**         | `pro_race_tactic` 指定時のみ内部で `single_race_opt`。UI は「戦術」見出し下の **5 択**（標準 / 保守 / 分散 / 積極 / 勝負）                                                                                                                                                     |
| **戦術の数値**           | v3（`VANGUARD_TACTIC_PROFILE_V2=1`・**既定 ON**）: **`TacticDelta` 正本**（`tactic_profile.py`）が \(B*0\) から \(B*{\mathrm{disp}}\)・点数上限・1 点 cap・券種重み・選抜器を一括算出。`build_single_race_option_presets()` は **参考表示・PLAY 勝負のみ**（執行正本ではない） |
| **legacy との差**        | legacy は `long_horizon` / `single_race_opt` を**同列 UI**で選択。v3 では同列ボタン列を**廃止**                                                                                                                                                                                |

実装: `prediction_service._apply_pro_race_tactic_preset` → v2 時 `apply_tactic_profile_to_portfolio_params` + `tactic_race_selector` + `apply_tactic_stake_policy`。`PredictRaceRequest` validator（`pro_race_tactic` → `strategy_mode=single_race_opt` + `single_race_preset` 写し）。

**UI 禁止**: PRO 設定画面・レース一覧に Kelly 比率・MILP・3 層 UX 等の**設計メモ**を出さない（§9.9.1）。

#### 9.4.5.1 戦術 UI 文言・配置（follow-up 2026-05-26）

v3 PRO / PLAY 1 レース（`/v2/pro/race/[raceId]`・`/v2/play/race/[raceId]`）の**予測実行 UI** 配置:

| UI 要素      | 文言・挙動                                                                                                                                                                | 実装                                                       |
| ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------- |
| ブロック     | **`<section aria-label="予測実行">`**（Card 不使用。`V2PredictionResult` と同型）                                                                                         | 各 race page                                               |
| 見出し       | **予測実行**（vessel 名 `(PRO)` / `(PLAY)` は付けない）                                                                                                                   | `<h3>`                                                     |
| 戦術見出し   | **戦術**（PRO のみ。ボタン群の直上）                                                                                                                                      | `ProRaceTacticField`                                       |
| 戦術ボタン   | **標準** / **保守** / **分散** / **積極** / **勝負**（5 択）。各ボタン内に **上限 {n} 円**（2 段表示）。ツールチップは `PRO_RACE_TACTIC_HINTS`（積極=参戦 · 勝負=期待値） | `PRO_RACE_TACTIC_UI_CHOICES` · `pro-race-tactic-field.tsx` |
| 買い方見出し | **買い方**（PLAY のみ）                                                                                                                                                   | `PlayRaceStanceField`                                      |
| 買い方ボタン | **通常** / **勝負**。各ボタン内に **上限 {n} 円**（2 段表示）                                                                                                             | `PLAY_RACE_STANCE_UI_CHOICES`                              |
| 実行ボタン   | **予測実行**                                                                                                                                                              | `Button variant="pro"\|"play"`                             |

**廃止**: 戦術フィールド下の「保守は設定上限の 60% 目安…」補足文。PLAY 買い方下の「このレース上限目安: …」独立行（上限はボタン内表示に統合）。

**API 写し**（`pro_race_tactic` 未指定 = 標準）:

| UI ボタン | リクエスト             | 内部 `strategy_mode` | 備考                                        |
| --------- | ---------------------- | -------------------- | ------------------------------------------- |
| 標準      | `pro_race_tactic=null` | `long_horizon`       | 正本どおり MILP                             |
| 保守      | `conservative`         | `single_race_opt`    | —                                           |
| 分散      | `diversify`            | `single_race_opt`    | v3: 多点数・小額・券種 cap (カバー通過 OFF) |
| 積極      | `aggressive`           | `single_race_opt`    | v3: **参戦機会最大化** (greedy)             |
| 勝負      | `gamble`               | `single_race_opt`    | v3: **期待値最大化** (MILP)                 |

v3 UI から **`standard` キーを直接選ばない**（legacy API 互換用）。**PLAY では `gamble` 戦術ボタンを出さない**（勝負は `play_race_stance=all_in` のみ）。旧 snapshot の `aggressive` は UI 表示 **「勝負（旧:積極）」**（`tactic_profile_version` が v2 または null）。

**TacticProfile 数値例**（v3 正本・\(B_0=5000\) 円時。詳細は [`tactic_profile.py`](../../src/vanguard/services/tactic_profile.py)）:

| 戦術 | \(B\_{\mathrm{disp}}\) | 点数上限（目安） | 1 点 cap（目安） | 選抜器 | カバー通過 |
| ---- | ---------------------: | ---------------: | ---------------: | ------ | ---------- |
| 保守 |            3000（60%） |                6 |      1260（42%） | greedy | **OFF**    |
| 分散 |           5000（100%） |               25 |      1250（25%） | greedy | **OFF**    |
| 積極 |           5000（100%） |               20 |      1750（35%） | greedy | **OFF**    |
| 勝負 |           5000（100%） |               15 |      2500（50%） | MILP   | **OFF**    |

legacy（`VANGUARD_TACTIC_PROFILE_V2=0`）では `build_single_race_option_presets()` が strike / gamble ブレンド等を用いる（`_blend_single_race_presets`）。

#### 9.4.5.2 戦術プリセット doctrine 整合（v2.6 同期・Vol.III §07）

**製品哲学（2026-06-03 v3）**: 戦術プリセットは **`StandardRuntimeProfile` + `TacticDelta` 正本**（`tactic_profile.py`）+ **§B 選抜** + **§C 賭け金** の 4 段パイプラインである。`VANGUARD_TACTIC_PROFILE_V2=1`（**既定 ON**）で Delta 経路が有効。legacy では `build_single_race_option_presets` + `tactical_policy` の二重経路（参考表示 · PLAY 勝負のみ）。標準（未指定）は週次 `long_horizon` MILP 正本。

| Doctrine 要素                  | v3 実装                                                                                                                                                                                                          | 整合性                    |
| ------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------- |
| **TacticDelta（v3 正本）**     | `StandardRuntimeProfile` + `apply_tactic_delta` — [v3 O1 evidence](../analysis/evidence/tactic_preset_v3_o1_implementation_20260603.md) · [v2 OOF](../analysis/evidence/tactic_preset_redesign_oof_20260530.md)  | **整合**（2026-06-03 O1） |
| **TacticalPolicy（legacy）**   | `tactical_policy.py` thin wrapper（v2 OFF 時）                                                                                                                                                                   | **deprecated**            |
| **リスクダイヤル（②）**        | v2: `TacticProfile`（`budget_ratio` / `ticket_slot_jpy` / `stake_scaling_mode`）。legacy: `build_single_race_option_presets`                                                                                     | **整合**（2026-05-30）    |
| 4 不変要素（EV/¼Kelly/GR/L1）  | プリセットは ② 賭け金層のみ。EV・Kelly・ガードレール・Layer1 は不変                                                                                                                                              | **整合**                  |
| PLAY × プリセット直交性        | PLAY は `play_race_stance` のみ。`pro_race_tactic` 禁止（§9.4.6）                                                                                                                                                | **構造的に整合**          |
| 心理吸収 (b)                   | 最大連敗開示 UI は **本実装延期**（2026-09 GO/NO-GO）。**暫定テーブル起票済**（`preset_streak_reference` / MILP BT）— [UI minutes](../analysis/evidence/doctrine_integration_P17_ui_council_minutes_20260528.md) | **暫定テーブル済**        |
| 心理吸収 (c)                   | 裁量枠隔離は本期構想のみ。OVERRIDE_LOSS 記録継続（Plan §10 #20）                                                                                                                                                 | **本期非着手**            |
| 的中率文脈 (a)                 | PRO ホーム `V2HitRateContextCard` が `hit_rate_context.verdict` を表示                                                                                                                                           | **整合**（Plan §5.13.4）  |
| **採用券種マトリクス**（v2.7） | v2: §9.4.5.2a ↔ `TacticProfile.bet_type_weights` / `ev_threshold_add`。legacy: `tactical_policy._TACTIC_BET_MATRIX`                                                                                              | **整合**（2026-05-30）    |
| **ワイド組み込み**（v2.7）     | 8 券種正本順序は [`system-design.md`](system-design.md) §5.3・[`glossary.md`](glossary.md) §2。WIN5 は補遺                                                                                                       | **整合**（2026-05-28）    |

正本: `methodology-and-metrics.md` §3.5（期待レンジ表）・`doctrine_alignment.py`。

#### 9.4.5.2a 採用券種マトリクス（UX ガイダンス・Vol.III §07）

Doctrine Vol.III §07「全プリセット × 採用券種マトリクス」の **転記**である。**標準**（`pro_race_tactic=null`）は本表から除外する。

**実行契約（2026-05-30 v2）**: `VANGUARD_TACTIC_PROFILE_V2=1`（既定 ON）時、◎○△✗ は `tactic_profile.py` の `bet_type_weights` / `ev_threshold_add`（primary / adopt / auxiliary / excluded）と一致する。legacy（`=0`）時は `tactical_policy._TACTIC_BET_MATRIX` を参照。標準・週次 MILP は週次 TOML `w_*` を使用。セル改訳は四半期合議。実装: [v2 OOF evidence](../analysis/evidence/tactic_preset_redesign_oof_20260530.md) · [TacticalPolicy impl（legacy）](../analysis/evidence/doctrine_integration_tactical_policy_impl_20260528.md)。

| 券種   | 的中条件              | 保守 | 分散 | 積極 | 選択の理由（要約）                                                       |
| ------ | --------------------- | ---- | ---- | ---- | ------------------------------------------------------------------------ |
| 単勝   | 1 着 / 1 頭           | ✗    | ✗    | ◎    | 積極の主役。1 頭集中 × 高オッズ。保守・分散では面的カバーの恩恵がゼロ    |
| 複勝   | 3 着以内 / 1 頭       | ◎    | △    | ✗    | 保守の主役。分散では低回収のため補助。積極には旨みがない                 |
| 枠連   | 1・2 着 / 2 枠        | △    | △    | ✗    | レース条件依存が強く標準採用しにくい。同枠複数頭の場面に限り条件付き有効 |
| 馬連   | 1・2 着 / 2 頭        | △    | ○    | △    | 分散の軸 × 相手流し。積極では馬単が代替                                  |
| ワイド | 3 着以内 / 2 頭       | ○    | ◎    | ✗    | 面的カバーに最適。保守でも 1 頭軸の安全出口。積極には低オッズすぎる      |
| 馬単   | 1・2 着 / 2 頭（順）  | ✗    | ✗    | ○    | 着順まで当てる高オッズ券。積極の補助的主力                               |
| 三連複 | 3 着以内 / 3 頭       | ✗    | ○    | △    | 3〜4 頭カバー時の網。積極では 1 頭集中方針と相性が悪く補助的             |
| 三連単 | 3 着以内 / 3 頭（順） | ✗    | ✗    | △    | 最高オッズ・点数爆発リスク。積極でも補助的。保守・分散には根本的に不整合 |

**凡例**: ◎ 中心（主たる券種）／ ○ 採用（積極的使用）／ △ 補助（条件次第）／ ✗ 不採用（プリセット目的と不整合）。

**②+③ の分担**: ② は §9.4.5 の数値束（予算・点数・ERI 等）。③ は上表に従い券種重み・EV 加算・単レース目的関数を切替える。8 券種の API キー・正本順序は [`system-design.md`](system-design.md) §5.3・[`glossary.md`](glossary.md) §2・[`api-and-data-contract.md`](api-and-data-contract.md) §5.3.1。

出典: [`work/materials/vanguard_doctrine_vol3_means.html`](../../work/materials/vanguard_doctrine_vol3_means.html) §07（Plan v2.7 同期・2026-05-28）。

#### 9.4.5.3 推奨される使い方（戦術切替・Plan §10 #21）

実装は **レース毎** に `pro_race_tactic` を変更可能である。Doctrine Vol.III §07 の切替規律（セッション開始時／週の区切り）は **推奨** として以下を UI に明示する。

- **推奨**: 週の初回 PRO 予測前、またはセッション開始時に戦術を決め、週を通して維持する
- **許容**: レース毎の切替（実装どおり）。過度な切替は週次 `tactic_switch_count` で監視し、四半期合議のレビュー対象とする
- **禁止**: 連敗直後の衝動的切替を「改善」とみなすこと（verdict が `below_low` の週は設定変更を控える）

#### 9.4.6 PLAY 買い方（通常 / 勝負 — follow-up 2026-05-26）

PLAY 1 レース（`/v2/play/race/[raceId]`）の予測実行カード内で **レースごと** に買い方を選ぶ。PRO の 4 戦術とは別フィールド（`play_race_stance`）。

| UI ボタン        | API `play_race_stance` | 予算 cap                  | エンジン                                                        |
| ---------------- | ---------------------- | ------------------------- | --------------------------------------------------------------- |
| **通常**（既定） | `normal`               | 残額 × 30%（最低 100 円） | `long_horizon`                                                  |
| **勝負**         | `all_in`               | **残額フル**              | `single_race_opt` + 内部 `gamble`（残額に応じて点数上限を縮小） |

- 実装: `PlayRaceStanceField` / `play-race-stance.ts`
- 履歴ラベル: `prediction-timeline-labels.ts` — PLAY は **通常 / 勝負**
- 上限表示: 各買い方ボタン内 **上限 {n} 円**（通常 = 残額 × 30% 最低 100 円、勝負 = 残額フル）。`ProRaceTacticField` と同型の 2 段ボタン
- 購入確定 UI: 勝負時のみ「確定後残額目安」を `V2PlayPurchaseActions` に表示（§9.4.6 従来どおり）
- **禁止**: PLAY から `pro_race_tactic` を送らない。PRO 予算 mutation API とは無関係

### 9.5 `single_race_opt` 廃止方針（凍結案）

| 段階                | API / UI                                             | 統計                                                                                                                                                 |
| ------------------- | ---------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| Stage 0–3（過渡期） | 旧 UI 凍結。`single_race_opt` は legacy のみ動作     | `single_race_opt_monitoring` が `mvp_weekly` に混入しうる（タブー明示）                                                                              |
| Stage 1             | `Deprecation` ヘッダ付与                             | 変更なし                                                                                                                                             |
| Stage 4             | `single_race_opt` 系 API → **410 Gone**              | 旧統計を `artifacts/legacy_single_race/<yyyymmdd>/` にスナップショット                                                                               |
| Stage 5 以降        | legacy UI は `/legacy` 隔離（**ソース削除は別 PR**） | **新 PRO mode 統計のみ**で Gate 4 評価。削除 GO は [運用方針証跡](../analysis/evidence/doctrine_integration_P17_legacy_ui_ops_policy_20260527.md) §4 |

PRO 1 レースの戦術は **標準 = 長期運用**、または **保守 / 分散 / 積極** の 4 択ボタン（`ProRaceTacticField`・見出し「戦術」）。**積極**は旧攻めと勝負の中間リスク（予算・点数・ERI 等を両者の中間で補間）。指定時は API 内部で `single_race_opt` に切替え、**PRO 有効予算基準のプリセット数値**を適用する。

### 9.6 統計連続性方針（凍結案・Plan §5.17.6.3）

| 項目        | 方針                                                                               |
| ----------- | ---------------------------------------------------------------------------------- |
| 新統計起点  | Stage 4 リリース週                                                                 |
| Gate 4 判定 | P17 リリース + 新統計 forward 1 週体制。**n_bets 不足時は PASS/FAIL を次四半期へ** |
| PLAY 混入   | 単体テストで `mvp_weekly` 集計から除外を保証                                       |
| 旧統計      | 参考値として monitoring に並記可。判定には不使用                                   |

### 9.7 Stage 0b 合議決議事項（§10 #18）

| ID       | 論点                  | 凍結案                                                                       |
| -------- | --------------------- | ---------------------------------------------------------------------------- |
| P17-0b-1 | §9.1 ルート表         | 上表を v3.0 正本とする                                                       |
| P17-0b-2 | §9.2 セッションフロー | PRO 既定・PLAY 例外起動・PLAY 残額 0 で本格へ（**2026-05-26 追補**: §9.2.1） |
| P17-0b-3 | §9.4 影響プレビュー   | preview/commit 2 API + UI 3 項目必須表示                                     |
| P17-0b-4 | §9.5 廃止             | Stage 4 で 410 + legacy スナップショット                                     |
| P17-0b-5 | §9.6 統計             | 新 PRO 起点リセット。Gate 4 は体制確立まで                                   |

**合議後**: 本節 Status を **Frozen** に格上げし、checklist §5.13 の Stage 0b を `[x]` にする。→ **2026-05-26 可決済**（[minutes](../analysis/evidence/doctrine_integration_P17_stage0b_council_minutes_20260526.md)）

### 9.8 Visual & Responsive Design Policy（凍結追記）

Status: **Frozen supplement**（2026-05-26 ユーザー意思決定 — [evidence](../analysis/evidence/doctrine_integration_P17_visual_design_policy_20260526.md)）。

本節は §9.1–§9.7 の**機能凍結を変更しない**。v3.0 UI の**ビジュアル層・レスポンシブ設計**のみを規範とする。

#### 9.8.1 ゼロベース原則（legacy 非継承）

| 観点            | 規範                                                                                                                                    |
| --------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| 設計起点        | v3.0 UI は **完全ゼロベース** で設計する。v2.x の見た目を前提にしない                                                                   |
| 非継承対象      | `frontend/src/app/` 配下の legacy UI、`frontend/src/app/v2/` 配下の Stage 2 実装を含む **既存ビジュアル**（配色・余白・密度・部品配置） |
| 技術スタック    | shadcn/ui + Tailwind CSS の **現代的パターン**（contemporary patterns、コンポーネント best practices）を正とする                        |
| legacy との関係 | legacy は **機能参照・棚卸し**（§8）に留め、色・レイアウト・コンポーネント見た目の **コピー禁止**                                       |

#### 9.8.2 モバイルファースト + PC ブレークポイント

- **モバイルファースト**を既定とする。デフォルトスタイルは狭幅（スマートフォン）向けとし、ブレークポイントで段階的に PC 向けレイアウトへ拡張する。
- **別アプリ化禁止**: モバイル用・PC 用の二重実装ではなく、**同一コードベースのレスポンシブ**で両方に適応する。
- **Tailwind CSS デフォルトブレークポイント**を参照する（プロジェクト設定で上書きしない限り正本とする）:

| プレフィックス | 最小幅  | 想定用途                                   |
| -------------- | ------- | ------------------------------------------ |
| （なし）       | 0px     | モバイル（基準）— タップ領域・縦積みを優先 |
| `sm`           | 640px   | 大型スマートフォン・小型タブレット         |
| `md`           | 768px   | タブレット — 2 カラム化の開始点            |
| `lg`           | 1024px  | PC — サイド余白拡大・横並び情報密度の調整  |
| `xl` / `2xl`   | 1280px+ | ワイド PC — 最大幅コンテナで可読性を維持   |

- モバイルでは **タッチ操作**（十分なタップ領域、横スクロール可能タブ、ボトム寄りの主要操作）を優先する。PC では hover・キーボードフォーカス・マウス操作を追加で最適化する。

#### 9.8.3 netkeiba 参考ガイドライン（視覚/UX のみ）

netkeiba のレース一覧 UI を **視覚・UX の参考**として用いる。以下は **参考パターン**であり、ピクセルパーフェクトなクローンではない。

**許容する参考対象**（色遣い・スペーシング・配置密度・情報階層）:

| パターン     | 参考内容                                                                        | v3.0 への適用例                              |
| ------------ | ------------------------------------------------------------------------------- | -------------------------------------------- |
| 競馬場タブ   | 横スクロール可能な venue タブ、選択状態の色分け、コンパクトなタブ高さ           | `/pro/races`・`/play/races` の競馬場フィルタ |
| 日付ピッカー | 日付選択 UI のコンパクトさ、前後日ナビ、選択日の強調                            | PRO/PLAY レース一覧の開催日選択              |
| レースカード | レース番号・条件・発走時刻・距離/馬場の情報階層、カード間余白、一覧密度         | レース一覧のカード/行コンポーネント          |
| 情報密度     | 一覧画面における primary / secondary 情報の視覚的重み、余白と区切り線のバランス | モバイル 1 カラム → PC で横並び補助情報      |

**明示的禁止**:

1. **netkeiba ブランディングの不正利用** — ロゴ、商標、独自配色の模倣、netkeiba 固有の UI 文言の流用
2. **netkeiba データ API への結合** — 本参考はビジュアル/UX のみ。データ取得・表示契約は Vanguard API（§4）を正本とする
3. **コードベース内 netkeiba 参照の混同禁止** — 既存の netkeiba 関連コードは **データ層**（JV-Data 等）に限定され、UI 層から netkeiba 表示データを直接引かない

#### 9.8.4 §9.1–§9.7 との関係

| 層               | 正本節 | 本節 §9.8 との関係                                                                                                                  |
| ---------------- | ------ | ----------------------------------------------------------------------------------------------------------------------------------- |
| ルート・遷移     | §9.1   | 不変更。ビジュアルのみ刷新                                                                                                          |
| セッションフロー | §9.2   | **§9.2.1 追補**（PRO 既定・PLAY 例外導線）。vessel 宣言 UI の見た目は §9.8・§9.9.2 に従う                                           |
| Operator UX      | §9.3   | 不変更（理由ラベル・shrink 表示規律は維持）。Badge/Tooltip のスタイルのみ刷新                                                       |
| ユーザー向け表記 | §9.9   | 不変更（用語・日時規範）。新 UI でも §9.9 準拠必須                                                                                  |
| 影響プレビュー   | §9.4   | 2 段階ガード・必須 3 項目は不変更。**§9.4.2** の 1 画面フォーム・日本語ラベル・有効値表示は follow-up で確定。ビジュアル刷新は §9.8 |
| 廃止方針         | §9.5   | 不変更                                                                                                                              |
| 統計連続性       | §9.6   | 不変更                                                                                                                              |
| 合議決議         | §9.7   | 不変更。§9.8 は Stage 0b 合議後の **Frozen supplement** である                                                                      |

#### 9.8.6 1 レース画面 — 出馬表 × 予測パネル（レスポンシブ配置）

Status: **Frozen supplement**（2026-05-26 ユーザー意思決定）。

**対象ルート**: `/pro/race/[raceId]`・`/play/race/[raceId]`（並走実装: `/v2/pro/race/*`・`/v2/play/race/*`）。

**対象ブロック**:

| ブロック         | 内容                                                                                                                                               |
| ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| **レースヘッダ** | `V2RaceStickyHeader` — 2 行 sticky（開催メタ + R バッジ/レース名/前後レース）。PLAY 残額は **サイトヘッダ帯**（§9.2.1a）                           |
| **出馬表**       | `RaceCardTable` — §9.10.2 / §9.10.3（**予想**列含む）。**行データの時点**は §9.10.4（履歴切替と整合）                                              |
| **予測パネル**   | ステータス（`PredictionSourceAudit`）→ 予測履歴（`PredictionTimelinePanel`）→ 結果詳細（`V2PredictionResult` / PAT）→ 実行 UI（§9.4.5.1 / §9.4.6） |

§9.3 の Operator UX 規律（内部数値非表示・理由ラベル必須）は**不変更**。

##### モバイル（`< lg` / 1024px 未満）

- **縦積み + 縦スクロール**を正とする。
- 表示順（上 → 下）: レースヘッダ → **出馬表** → **予測パネル**（ステータス → 予測履歴 → 予測結果詳細 → 予測実行 UI）。§9.10
- タブや画面切替で出馬表と予測を**排他表示しない**（同一ページ内でスクロールして両方に到達できること）。
- 出馬表は横スクロール可能なテーブルでよい（§9.8.2 タッチ操作優先）。

##### PC（`lg` 以上 / ≥ 1024px）

- **ダッシュボード型 2 カラム**を正とする（画面幅を活かした横並び）。
- レースヘッダは **全幅**（2 カラムの上）。
- 本文: **左カラム = 出馬表**、**右カラム = 予測パネル**（ステータス → 予測履歴 → 結果詳細 → 実行 UI）。§9.10
- 左右は **同一画面内で同時表示**する。モバイル用のタブ切替にフォールバックしない。
- 左カラム（出馬表）は必要に応じ `overflow-y: auto` と最大高（例: `calc(100vh - ヘッダ)`）で**独立スクロール**可能とする。
- 右カラム（予測パネル）は `lg:sticky lg:top-*` による**追従表示**を許容する（実装詳細は follow-up PR で調整可）。

##### レイアウト模式図

```text
【モバイル — 縦スクロール】          【PC — lg+ ダッシュボード 2 カラム】

┌─────────────────────┐            ┌──────────────────────────────────┐
│ レースヘッダ（全幅）  │            │ レースヘッダ（全幅）                │
├─────────────────────┤            ├─────────────────┬────────────────┤
│ 出馬表               │            │ 出馬表           │ 予測パネル      │
│ （縦に続く）         │            │ （左・scroll可） │ （右・sticky可）│
├─────────────────────┤            │                 │ ・ステータス    │
│ 予測パネル           │            │                 │ ・予測履歴      │
│ ・ステータス         │            │                 │ ・予測結果      │
│ ・予測履歴           │            │                 │ ・予測実行 UI   │
│ ・予測結果           │            └─────────────────┴────────────────┘
│ ・予測実行 UI        │
└─────────────────────┘
```

##### 実装メモ

- 予測パネル内の配置順: **ステータス**（`PredictionSourceAudit` — 購入推奨/見送り・予測種別）→ **予測履歴** → **予測結果詳細**（見送り理由・PAT 含む `V2PredictionResult`）→ **予測実行 UI** → PLAY 購入 / PRO 評価（§9.10）
- Stage 2 並走実装の正本レイアウトコンポーネント: `frontend/src/components/v2/v2-race-detail-layout.tsx`
- 1 レース sticky ヘッダ: `V2RaceStickyHeader`。前後レースボタンは **モバイル（`< md`）では矢印非表示・レース番号のみ**、`md+` で矢印 + 番号

- Tailwind: モバイル `flex flex-col gap-*`、PC `lg:grid lg:grid-cols-2 lg:items-start lg:gap-8`（または同等の flex 2 カラム）。
- 共通レイアウトコンポーネント（例: `V2RaceDetailLayout`）で PRO / PLAY の 1 レース画面を揃える。
- 配色・netkeiba 参考の視覚刷新は §9.8.3 と **別 PR** でもよいが、**本節の配置規範はビジュアルリフレッシュ PR の必須要件**とする。

#### 9.8.7 カラーモード（テーマ）

Status: **Frozen supplement**（2026-05-26 ユーザー意思決定 — [evidence](../analysis/evidence/doctrine_integration_P17_visual_design_policy_20260526.md)）。

v3.0 UI（`/v2/*` 並走実装を含む）の**初版リリース（P17 Stage 4）**は **ライトモードのみ** を搭載する。

| 観点                         | 規範                                                                                                                                                                 |
| ---------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 初版スコープ                 | **ライトモードのみ**。ダークモードは v3.0 初版の搭載対象外とする                                                                                                     |
| UI 要件                      | テーマ切替トグル・ダーク/ライト選択 UI を **実装しない**                                                                                                             |
| OS / ブラウザ連動            | `prefers-color-scheme: dark` による **自動ダーク切替を v3 ルートで有効化しない**。`<html>` に `.dark` クラスを付与しない                                             |
| 配色設計                     | netkeiba 参考（§9.8.3）・ゼロベース配色（§9.8.1）は **ライトパレットを正** とする                                                                                    |
| shadcn/ui 共有コンポーネント | スキャフォールド由来の `dark:` Tailwind 修飾子は残存しうるが、v3 画面の**見た目の正本はライト表示**とする。ビジュアルリフレッシュ PR（§9.8.5）でライト配色を確定する |
| legacy UI                    | `frontend/app/legacy/` 側の既存ダーク対応は v3 初版スコープ外（隔離維持）                                                                                            |
| 将来                         | ダークモードは **非搭載**（2026-05-28 ユーザー決定）。follow-up・別 Phase への再検討も行わない。v3 UI のカラーモード正本は **ライト固定** とする                     |
| Dev UI 帯色（§9.11）         | **黒ヘッダー/フッター**（`#171717` 暫定）は **vessel アクセント** であり、§9.8.7 のダークモード非搭載と矛盾しない。本文はライトのまま                                |

#### 9.8.8 デザイントークン（P17 Stage 3b ビジュアルリフレッシュ要件 v1.1）

Status: **Frozen supplement**（2026-05-26 ユーザー意思決定 — [evidence](../analysis/evidence/doctrine_integration_P17_stage3b_visual_refresh_requirements_20260526.md)）。

本節は §9.8.1〜§9.8.7 を**変更しない**。v3.0 ビジュアルリフレッシュ PR（PR ①〜④）の**デザイントークン正本**を凍結追記する。詳細（HEX 候補・採用理由・代替案）は evidence §3 を参照。

##### 9.8.8.1 ブランド色（PRO / PLAY 視覚対比） — 2026-05-26 ユーザー合議で確定

| トークン                  | HEX       | Tailwind 既定相当 | 用途・運用                                                                                  |
| ------------------------- | --------- | ----------------- | ------------------------------------------------------------------------------------------- |
| `--vg-pro-primary`        | `#1e3a8a` | `blue-900`        | PRO ヘッダ帯・選択 Tab・主要 CTA 背景。**白文字運用**（AAA 11.2:1）                         |
| `--vg-pro-primary-hover`  | `#1e40af` | `blue-800`        | PRO 主要 CTA hover                                                                          |
| `--vg-pro-accent`         | `#2563eb` | `blue-600`        | PRO リンク・focus ring                                                                      |
| `--vg-pro-subtle-bg`      | `#eff6ff` | `blue-50`         | PRO カード hover・選択行背景                                                                |
| `--vg-play-primary`       | `#f97316` | `orange-500`      | PLAY ヘッダ帯・選択 Tab・主要 CTA 背景。**黒文字運用必須**（`text-neutral-900`・AAA 6.4:1） |
| `--vg-play-primary-hover` | `#ea580c` | `orange-600`      | PLAY 主要 CTA hover（黒文字運用維持）                                                       |
| `--vg-play-accent`        | `#c2410c` | `orange-700`      | PLAY リンク・focus ring。**白文字運用に切替えたい場合の代替 primary**（AA 5.6:1）           |
| `--vg-play-subtle-bg`     | `#fff7ed` | `orange-50`       | PLAY カード hover・残額バナー薄背景                                                         |

- PLAY primary `#f97316` は **Tailwind 標準色 `orange-500`** であり、独自 CSS 変数なしでも `bg-orange-500` で参照可能である。
- **PLAY 黒文字運用は必須**である。PLAY CTA・ヘッダ帯・残額 sticky・PLAY 一覧の R バッジ等、`bg-orange-500` 上のテキスト/アイコンは `text-neutral-900` を既定とする。白文字運用に切替えたい場合は背景を `#c2410c` (`orange-700`) へ置換が必須である（黒文字運用と混在させない）。詳細・コントラスト比根拠は evidence §3.1.1a。
- **意図的に採用しない色**: netkeiba 純粋赤 `#e60012`（ブランド配色不正利用回避 — §9.8.3）。R バッジは PRO/PLAY のモード色で着色する。

##### 9.8.8.2 ニュートラル・ステート色

ニュートラル: Tailwind `neutral-50` (`#fafafa`) 〜 `neutral-950` (`#0a0a0a`) スケールを正本とする。ステート色: `success` = `emerald-600` (`#059669`) / `warning` = `amber-500` (`#f59e0b`) / `destructive` = `rose-600` (`#e11d48`) / `info` = `sky-600` (`#0284c7`) / `featured-bg` = `yellow-50` (`#fefce8`)。

shrink / halt フェーズは色のみで状態を伝えず、**フェーズ名ラベル**と必ず併用する（§9.3 規律）。

##### 9.8.8.3 JRA 標準枠番 8 色（正本）

`RaceCardTable` の**「枠」列セル**に適用する。実装正本: `frontend/src/components/race-card-table.tsx` の `bracketFrameCellClass`。

**表示規範（v1.1 確定 — netkeiba 参考）**:

- **バッジ禁止**: 枠色は角丸バッジではなく **`TableCell` 全面背景** とする。
- **枠列 + 馬番列**: 「枠」「馬番」を**別列**で表示する（モバイル/PC 共通）。枠色は**「枠」列のみ**に適用し、「馬番」列は通常背景とする。
- **1 人気行**: 枠色セルの背景色は維持し、他列のみ `bg-sky-50`（`info-bg`）で薄青ハイライトする。
- **a11y**: 「枠」列 `aria-label="枠N番"`、「馬番」列 `aria-label="馬番N"` を必須付与する（色のみに依存しない）。

| 枠番 | 背景 HEX  | Tailwind        | 文字 HEX  | Tailwind           | 適用列 | 備考                                           |
| ---- | --------- | --------------- | --------- | ------------------ | ------ | ---------------------------------------------- |
| 1    | `#ffffff` | `bg-white`      | `#0a0a0a` | `text-neutral-950` | **枠** | `border-x border-neutral-300` 必須（紙色区別） |
| 2    | `#000000` | `bg-black`      | `#ffffff` | `text-white`       | **枠** | —                                              |
| 3    | `#ef4444` | `bg-red-500`    | `#ffffff` | `text-white`       | **枠** | netkeiba 純粋赤 `#e60012` は採用しない         |
| 4    | `#3b82f6` | `bg-blue-500`   | `#ffffff` | `text-white`       | **枠** | PRO `primary` より明るい青を採用               |
| 5    | `#facc15` | `bg-yellow-400` | `#0a0a0a` | `text-neutral-950` | **枠** | 黒文字                                         |
| 6    | `#22c55e` | `bg-green-500`  | `#0a0a0a` | `text-neutral-950` | **枠** | 黒文字                                         |
| 7    | `#f97316` | `bg-orange-500` | `#0a0a0a` | `text-neutral-950` | **枠** | PLAY `accent` と色相が近い                     |
| 8    | `#f472b6` | `bg-pink-400`   | `#0a0a0a` | `text-neutral-950` | **枠** | 黒文字                                         |

`RaceNumberBadge`（レース R バッジ — 一覧/ヘッダ用）とは別コンポーネントである。

##### 9.8.8.4 タイポグラフィ

- フォント: **Geist Sans (UI)** / **Geist Mono (数値)** — Next.js 16 既定。`globals.css` の `@theme inline` 既存値を維持する。
- **数値表示の規律**: 馬番・枠番・オッズ・馬体重・斤量・予測点数・推奨金額・残額・時刻・最終更新日時は `font-mono` + `tabular-nums` を**必須**とする。
- スケール: Tailwind 既定 `text-xs` (12px) / `text-sm` (14px) / `text-base` (16px) / `text-lg` (18px) / `text-xl` (20px) / `text-2xl` (24px) / `text-3xl` (30px)。
- ウェイト: 見出し `font-semibold` (600) / ボタン `font-medium` (500) / 本文 `font-normal` (400) / 数値強調 `font-semibold` (600)。

##### 9.8.8.5 スペーシング・グリッド + モバイル edge-to-edge 原則

- 基本単位: Tailwind デフォルト 4px グリッド。
- カード padding: モバイル `p-4` (16px) / PC `p-6` (24px)。セクション gap: モバイル `gap-4` / PC `gap-6` 〜 `gap-8`。
- PC コンテナ: `max-w-screen-xl mx-auto px-6 md:px-8`（最大幅 1280px）。

**モバイル edge-to-edge 原則**（追加観察反映・2026-05-26）:

netkeiba モバイルは**画面全幅レイアウト**であり、Vanguard も**リスト/シート型コンポーネントは画面端から端まで広げる**ことを正本とする。具体には、モバイル（`< md` / 768px 未満）のコンテナ水平 padding を **0**（`px-0`）または最小（`px-2`）とし、行間は `border-b border-neutral-200` のみで区切り、カードを `margin` で浮かせない。横スクロールは回避し、出馬表は列を絞って `tabular-nums` + 改行 2 段で全幅収納する。例外として入力フォーム・AlertDialog・モーダル・トースト等の**操作系**は水平 padding を残す。PC（`md+`）では中央寄せ max-width コンテナに戻し、カードレイアウトに切替える（**レイアウトメタファ自体を画面サイズで切替える**）。適用対象は `RaceCardTable` / `PredictionTimelinePanel` / `PatInstructionPanel` / `/v2/pro/races` 一覧 / `/v2/play/races` 一覧 等のリスト系コンポーネント全般である。

**App Router 分離（v1.1 実装確定）**:

`/v2/*` の edge-to-edge を阻害しないよう、ルート `app/layout.tsx` は `html` / `body` / フォントのみとし、従来 UI（`/` / `monitoring` / `race/*`）は **`app/(legacy)/layout.tsx`** に `container mx-auto px-4` + 従来ヘッダを隔離する。`/v2/*` は `V2LayoutShell` が viewport 全幅（ヘッダ帯 `w-full`、本体モバイル `px-0`）を担う。子コンポーネントでの `-mx-4` 相殺は**正本としない**。

##### 9.8.8.6 エレベーション（shadow / radius / border）

| 用途                              | shadow                    | radius                     | border                             |
| --------------------------------- | ------------------------- | -------------------------- | ---------------------------------- |
| **モバイル リスト要素**           | **なし**（`shadow-none`） | **なし**（`rounded-none`） | `border-b border-neutral-200` のみ |
| **PC カード（基本）**             | `shadow-sm`               | `rounded-md` (6px)         | `border border-neutral-200`        |
| **PC パネル（ダッシュボード等）** | `shadow-md`               | `rounded-lg` (8px)         | `border border-neutral-200`        |
| **ダイアログ・モーダル**          | `shadow-lg`               | `rounded-2xl`              | なし（影で浮かせる）               |
| **トースト・ポップオーバー**      | `shadow-md`               | `rounded-md`               | `border border-neutral-200`        |

border 既定は 1px solid `neutral-200` (`#e5e5e5`)。border の色を **モード色に変えない**（PRO/PLAY 識別はヘッダ帯・CTA 色で行う）。

##### 9.8.8.7 アイコン体系

`lucide-react` を正本とする。サイズは 16px / 20px / 24px の 3 段階。詳細サブセット（`Trophy` / `Flag` / `Settings` / `Play` / `Pause` / `AlertTriangle` / `AlertCircle` / `Check` / `X` / `ChevronDown` / `ChevronRight` / `History` / `Clock` / `Calendar` / `Coins` / `Wallet` / `ArrowLeft` / `ArrowRight` / `Sparkles` 等）は evidence §3.5.2 を参照。

#### 9.8.9 コンポーネント別ビジュアル仕様（P17 Stage 3b ビジュアルリフレッシュ要件 v1.1）

Status: **Frozen supplement**（2026-05-26 ユーザー意思決定 — [evidence](../analysis/evidence/doctrine_integration_P17_stage3b_visual_refresh_requirements_20260526.md) v1.1）。

本節は §9.8.8 と対をなし、ビジュアルリフレッシュ PR（PR ①〜④）における**コンポーネント別の BEFORE/AFTER と優先度**のサマリを正本とする。実装記録は [Stage 3b Frontend evidence](../analysis/evidence/doctrine_integration_P17_stage3b_frontend_20260526.md)。詳細・段階 PR 分割・残課題は evidence §5 / §6 / §10 / §15 を参照。

##### 9.8.9.1 共通コンポーネント（PR ② スコープ・抜粋）

| コンポーネント             | リフレッシュ後の目標（サマリ）                                                                                                                                                                                                                                                        | 優先度    |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------- |
| `RaceNumberBadge` （新規） | `vessel: "pro" \| "play"` で背景色切替（PRO=ネイビー / PLAY=コーラル）。`aria-label="第N R"` 必須                                                                                                                                                                                     | **P0**    |
| `RaceCardTable`            | **edge-to-edge** + 列: **枠** / **馬番** / 馬名+性齢/騎手/斤量 2 段 / **予想**（§9.10.3 正本、§9.10.2 フォールバック）/ オッズ / 馬体重 / 着順。一覧 R バッジは `md` サイズ（`RaceNumberBadge`）。1 人気行は枠色セル維持 + 他列 `bg-sky-50`、最低オッズ `text-rose-600 font-semibold` | **P0** ✅ |
| `V2RaceList`               | レース一覧行 **全体クリック**で出馬表へ（`colSpan` + 内部 `Link`）。運用状態アイコン列含む                                                                                                                                                                                            | **P0** ✅ |
| `PatInstructionPanel`      | **モバイル時 edge-to-edge + `border-b`**、PC 時 `rounded-lg shadow-sm`。compact 文字は `font-mono tabular-nums`                                                                                                                                                                       | **P0** ✅ |
| `PredictionTimelinePanel`  | **カスタムプルダウン**（Popover — 2 件以上時）。**トリガー・メニュー項目とも 2 行固定**（`TimelineOptionLines`）。1 件のみ時は読取専用 2 行。採用 run は 2 行目に **採用** を付与（`formatPredictionTimelineMeta`）                                                                   | **P0** ✅ |
| `V2Nav` ヘッダ             | ヘッダ帯背景を **vessel 色**（PRO=`bg-blue-900` + `text-white` / **PLAY=`bg-orange-500` + `text-neutral-900`**（黒文字必須・§9.8.8.1））。モバイル時 `sticky top-0`                                                                                                                   | **P0**    |
| `V2LayoutShell`            | §9.8.8.5 edge-to-edge。**`(legacy)` route group 分離** + モバイル `px-0`、PC `max-w-screen-xl mx-auto px-8`                                                                                                                                                                           | **P0** ✅ |
| `V2RaceDetailLayout`       | §9.8.6 の 2 カラム配置 + `V2RaceStickyHeader`（大型 R バッジ・グレード badge。**WIN5 バッジは非採用** §9.8.9.6）                                                                                                                                                                      | **P0** ✅ |
| `Button` (shadcn 拡張)     | `variant: "pro" \| "play"` を追加                                                                                                                                                                                                                                                     | **P0**    |
| `Card` (shadcn 拡張)       | `variant: "edge"`（モバイル edge-to-edge 用 — `rounded-none shadow-none border-0 border-b border-neutral-200`）を追加                                                                                                                                                                 | **P1**    |
| `ShrinkPhaseIndicator`     | `phase: "normal" \| "shrink" \| "halt"` で `success` / `warning` / `destructive` を適用。数値非表示（§9.3）                                                                                                                                                                           | **P1** ✅ |
| `ReasonLabelBadge`         | 独自 `variant` 整備（`no_bet` / `evidence` / `warning`）                                                                                                                                                                                                                              | **P1** ✅ |
| `PredictionSourceAudit`    | Badge アクセント色を vessel ごとに切替                                                                                                                                                                                                                                                | **P1** ✅ |
| アイコン barrel export     | `frontend/src/components/icons/index.ts`（新規）                                                                                                                                                                                                                                      | **P2**    |

##### 9.8.9.2 PRO 画面群（PR ③ スコープ・抜粋）

| ルート                           | リフレッシュ後の目標（サマリ）                                                                                                                                     | 優先度    |
| -------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------- |
| `/v2/pro` ダッシュボード         | **3 列パステル KPI グリッド**（PC）+ shrink/halt に warning/destructive トークン + 週次 KPI `text-3xl tabular-nums`。モバイル時は edge-to-edge 縦積み              | **P0**    |
| `/pro/races` 一覧                | **テーブル行**（`V2RaceList`）: モバイル edge-to-edge + 行全体クリック + 大 R バッジ（PRO ネイビー）+ 運用状態アイコン。**PC 2 列カードグリッドは非採用** §9.8.9.6 | **P0** ✅ |
| `/v2/pro/race/[raceId]` 1 レース | `V2RaceStickyHeader` + `RaceCardTable`（予想列）+ 予測パネル section 化。モバイル前後レースは番号のみ                                                              | **P0** ✅ |
| `/v2/pro/settings`               | 1 画面フォーム維持（§9.4.2）。プレビュー必須 3 項目は `text-3xl tabular-nums`。確定ダイアログは `rounded-2xl shadow-lg`                                            | **P1** ✅ |
| `/pro/predictions` 履歴          | 日付・会場・レース選択 + `PredictionTimelinePanel`。出馬表へ `?pv=` 連携。ナビ「予測履歴」から到達                                                                 | **P2** ✅ |

##### 9.8.9.3 PLAY 画面群（PR ④ スコープ・抜粋）

| ルート                            | リフレッシュ後の目標（サマリ）                                                                 | 優先度    |
| --------------------------------- | ---------------------------------------------------------------------------------------------- | --------- |
| `/v2/play`                        | **`/v2/play/races` へリダイレクト**（残額ハブ廃止）                                            | **P0** ✅ |
| `/v2/play` 起動ダイアログ         | コーラル基調 CTA + 確認文。開始後 **`/v2/play/races` へ**（§9.2.2）                            | **P0** ✅ |
| `/v2/play/races` 一覧             | **モバイル edge-to-edge** + R バッジ operational 3 色 + **行全体クリック**                     | **P0** ✅ |
| `/v2/play/race/[raceId]` 1 レース | コーラル CTA + **`V2PlayBalanceBar` はサイトヘッダ**（1 レース sticky から除去）+ 出馬表予想列 | **P0** ✅ |
| `/v2/play/settings`               | **廃止**（`/v2/play/races` リダイレクト）                                                      | **—** ✅  |

##### 9.8.9.4 段階 PR 分割（既決 4 PR・加速トラック A8〜A10 圧縮配置）

| PR  | 内容                                                           | 状態（2026-05-26） | コミット  |
| --- | -------------------------------------------------------------- | ------------------ | --------- |
| ①   | デザイントークン + `globals.css` + `.list-edge` ユーティリティ | **完了**           | `4f28439` |
| ②   | 共通コンポーネント（§9.8.9.1）                                 | **完了**           | `2d0073e` |
| ③   | PRO 画面群（§9.8.9.2）                                         | **完了**           | `8dc23ec` |
| ④   | PLAY 画面群（§9.8.9.3）                                        | **完了**           | `9bbd07d` |

**試用中フォローアップ**（マージ前・同一ブランチ）: edge-to-edge 全幅（`(legacy)/layout.tsx` 分離）/ `RaceCardTable` 枠色セル全面背景 / **UX 第 2 弾**（§9.2.1a・§9.10.2 等）— evidence §2 / §6。

詳細（対象ファイル単位・依存関係・ロールバック方針・段階リリース中の見た目混在・C-1〜C-5 技術調査結果）は evidence §6 / §13 / §14 / §15 を参照。roadmap 配置の正本は [`doctrine-integration-roadmap.md`](../../work/plan/doctrine-integration-roadmap.md) §1.1 加速トラック gantt である。

##### 9.8.9.5 モード視覚差の二重保護

PRO/PLAY 両者の 1 レース画面 / 一覧画面はレイアウト構造が同型のため、**ヘッダ帯色 + R バッジ色 + 主要 CTA 色**の 3 点でモード差を担保する。§9.2.2 のモード文言（「本格運用」「遊びモード」）と併せて二重で誤認を防ぐ。

##### 9.8.9.6 netkeiba 参考からの除外（2026-05-28 確定）

Stage 3b 要件書の netkeiba 観察に含まれる次のパターンは、**v3.0 正本仕様に採用しない**。

| 項目                                                                            | 扱い                                                                                                 |
| ------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| **WIN5 バッジ**（および netkeiba 型の馬券種小バッジをレースヘッダに並べる要件） | **非採用**。重賞は既存の **グレード badge**（G1/G2/G3 等）のみ。WIN5 対象レースの特別表示は行わない  |
| **PRO レース一覧の PC 2 列カードグリッド**                                      | **非採用**。正は **`V2RaceList` のテーブル行**（会場タブ + edge-to-edge + 行全体クリック）の現行実装 |

evidence の netkeiba スクショ記述は参考資料として残してよいが、未実装ギャップではない。

#### 9.8.5 実装上の注記

- ~~Stage 3 内部試用中または Stage 4 リリース前に、**ビジュアルリフレッシュ PR**（§9.8.6 配置・§9.8.7 ライト配色・モバイルファースト・netkeiba 参考パターン）を起票する。~~ **2026-05-26 完了** — PR ①〜④ + 試用中フォローアップ（[evidence](../analysis/evidence/doctrine_integration_P17_stage3b_frontend_20260526.md)）。
- 現行 `frontend/src/app/v2/*` は Stage 3b ビジュアルリフレッシュ適用済である（マージ前ブランチ `feat/doctrine-P17-stage3b-visual-refresh`）。
- ビジュアル刷新 PR では §9.1–§9.7 の **API 契約・Operator UX 規律**を変更しないこと（**Frozen supplement** による §9.2.1 / §9.2.2 の追補は除外）。

### 9.9 ユーザー向け表記規約（用語・日時）

Status: **Frozen supplement**（2026-05-26 ユーザー意思決定）。

本節は v3.0 UI（`/v2/*` 並走実装を含む）における**ユーザー可視テキスト**の規範である。§9.3 Operator UX（内部数値非表示・理由ラベル必須）を**補完**し、API・監視 JSON・ログ由来の**識別子・略語・生 ISO 日時**を UI に出さないことを定める。

#### 9.9.1 基本原則

1. **内部キー禁止**: JSON フィールド名（`snake_case`）、DB/API 識別子、監視用コードを**そのままラベルや本文に表示しない**。
2. **ユーザー向け日本語**: 画面文言は**日本語**とし、運用者が日常語で理解できる表現に**翻訳**する（§3.4・§9.3 の理由ラベル規律と整合）。
3. **日時は必ず整形**: ISO 8601 生文字列・マイクロ秒付き UTC・Unix epoch を**ユーザー向け UI に出さない**。表示前に **JST** へ変換し、読みやすい形式に統一する。
4. **正本は Frontend 整形層**: 日時・週ラベル・監視用語・予測種別・購入判定の変換は `frontend/src/lib/format-utils.ts` および `frontend/src/constants/*-labels.ts`（`prediction-source-labels.ts` / `prediction-decision-labels.ts` 等）に集約し、各画面で ad hoc に `toString()` や生 JSON キーを使わない。
5. **ダッシュボード**: `/pro`・`/dev/pro` ダッシュボードの表記は §9.12.9 を優先する（全画面共通の §9.9 を補完する）。

#### 9.9.2 禁止例と翻訳（代表）

| 内部・禁止表示（例）                          | ユーザー向け表示（例）                                       | 備考                                                                                                                                                 |
| --------------------------------------------- | ------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| `n_bets` / `cg1_cumulative_n_bets`            | **購入件数** / **累積購入件数**                              | 「n_bets」「件数 n_bets」等の混在禁止                                                                                                                |
| `2026w17` / `week_label`                      | **2026年 第17週**                                            | ISO 週番号は括弧内に `(2026-W17)` 可                                                                                                                 |
| `rollback_reason` / `rollback_status`         | **運用状態** + 理由ラベル（`ROLLBACK_REASON_LABELS` 経由）   | 生コード（`rollback_roi_streak_warn` 等）禁止                                                                                                        |
| `recommended_action`                          | **通常運用** / **縮退中** 等のフェーズ名（§9.3 shrink 表示） | `shrink` / `continue` 等の生値禁止                                                                                                                   |
| `session_mode` / `vessel` / `play_session_id` | **本格運用** / **遊びモード**（§9.2.2）                      | `PRO`/`PLAY` 単独、`session:` 接頭辞、セッション ID、Stage 番号                                                                                      |
| `job_id` / `prediction_version`               | **非表示**（開発・サポート用コピーは別途検討可）             | ジョブ復元用 URL クエリは可、本文ラベル禁止                                                                                                          |
| `race_id`（12 桁）                            | レース名・**N R**・競馬場名                                  | 識別子単体の見出し禁止                                                                                                                               |
| `BET` / `NO_BET`（単独英字）                  | **購入推奨** / **見送り**                                    | `prediction-decision-labels.ts`。Badge でも内部 enum 名禁止                                                                                          |
| `data_version` / `snapshot_at` 生文字列       | **最終更新: 2026/05/25 16:17**（JST）                        | 下記 §9.9.3                                                                                                                                          |
| `EV_BELOW_THRESHOLD` 等 reason code           | `no_bet_reason_label` または定数表の日本語ラベル             | §9.3・`no-bet-labels.ts`。レース全体: **現時点では優位性が低いため**。券種別（Accordion）: 券種 Badge + **優位性が低いため**（券種名の二重表示禁止） |
| `portfolio_opt_realtime`                      | **リアルタイム予測**                                         | `prediction-source-labels.ts`                                                                                                                        |
| `portfolio_opt_pipeline`                      | **保存データ予測**                                           | 同上。「パイプライン CSV」等の内部名禁止                                                                                                             |
| `portfolio_opt_fallback`                      | **簡易予測**                                                 | 同上                                                                                                                                                 |
| `portfolio_opt_limited`                       | **試用予測**                                                 | 同上                                                                                                                                                 |
| `portfolio_opt_nobet`                         | **見送り(購入候補なし)**                                     | 同上（`PredictionSourceAudit` の予測種別 Badge）。未登録キーは **予測種別を特定できない**                                                            |
| `max_drawdown` / `roi_proxy` 等               | **非表示**（数値・略語とも）                                 | 設定プレビュー（§9.4）では **要約文**に翻訳してよい（生の metric 名・PASS/FAIL 禁止）                                                                |

上表は代表例である。**新規 API フィールドを UI に載せる前**に、本節または `format-utils` / 定数ラベルへマッピングを追加すること。

#### 9.9.3 日時・データ世代の表示形式

**禁止**（ユーザー向け UI）:

```text
更新: 2026-05-25T16:17:04.071126+00:00
2026-05-25T16:17:04Z
1716652624
```

**必須**:

| 用途                     | 形式（JST）                                       | 実装参照（Frontend）                                                                                                                |
| ------------------------ | ------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| 日時（一般）             | `yyyy/MM/dd HH:mm`                                | `formatJstTimestamp`                                                                                                                |
| 日付のみ                 | `yyyy/MM/dd` または `yyyy年M月d日`                | 一覧・日付ピッカー連動                                                                                                              |
| 発走時刻                 | `HH:mm 発走`                                      | レース一覧・出馬表                                                                                                                  |
| データ世代・最終更新     | **最終更新: yyyy/MM/dd HH:mm**                    | `formatLastUpdatedText`（`RaceDetail.db_data_timestamp_*` — **DB 鮮度**。出馬表見出しでは使わない）                                 |
| 出馬表見出し（括弧書き） | **最終更新: yyyy/MM/dd HH:mm**（JST）             | 予測表示中: `formatRaceEntryTableAsOfParenthetical`（run の `snapshot_at`）。未実行: `formatRaceEntryTableDbFreshnessParenthetical` |
| データ世代（詳細行）     | **データ世代: yyyy/MM/dd HH:mm**                  | `formatDataVersionTimestamp`                                                                                                        |
| 予測実行直後の更新情報   | 上記 2 行を「予測実行」直下に表示                 | **Dev `/dev/pro` のみ**（`showInternalMetrics`）。`/pro`・`/play` では非表示                                                        |
| 予測履歴ごとの更新情報   | 履歴行に最終更新・データ世代を 2 行表示           | **Dev `/dev/pro` のみ** — `PredictionTimelinePanel` 各行（選択中 run 含む）に `snapshot_at` / `data_version`                        |
| 週次サマリの対象週       | **2026年 第17週**（必要なら `(5/25〜5/31)` 併記） | 週ラベル変換ヘルパ（実装で追加）                                                                                                    |

- **タイムゾーン**: ユーザー向け表示は **Asia/Tokyo（JST）** を正とする（Docker / ログが UTC でも UI は JST）。
- **秒・マイクロ秒**: 通常 UI では省略。監査・デバッグ専用パネル（将来）のみ秒まで可。
- **相対時刻**（「3 分前」）: 補助表示として可。単独表示の場合も絶対日時をツールチップ等で併記すること。

#### 9.9.4 適用範囲と例外

| 対象                                        | 適用                                                     |
| ------------------------------------------- | -------------------------------------------------------- |
| `/v2/*`（PRO / PLAY 全画面）                | ✅                                                       |
| Stage 4 以降の `/pro/*`・`/play/*` 本番 UI  | ✅                                                       |
| `/monitoring` legacy                        | 凍結（v3 PRO ダッシュボード移行時に §9.9 準拠）          |
| API エラーレスポンスの `code` フィールド    | ユーザー向けメッセージに翻訳。`code` 単体表示禁止        |
| URL クエリ（`date`, `course`, `pv`, `jid`） | 機械可読用途のため可。**画面ラベルにクエリ名を出さない** |
| 設定・影響プレビュー（§9.4）                | プレビュー段階の**円・%** は許可。内部キー名は禁止       |

#### 9.9.5 §9.1–§9.8 との関係

| 層          | 本節との関係                                                          |
| ----------- | --------------------------------------------------------------------- |
| §9.3        | 内部数値非表示・理由ラベル必須 — **本節は用語・日時の具体化**         |
| §9.8        | ビジュアル・レイアウト — 本節は**文言・フォーマット**（見た目と独立） |
| §3.4 / §5.2 | legacy 見送り表示規約 — v3 では本節 §9.9 が正本                       |

**Stage 2 既知ギャップ**（follow-up で解消）: PRO ダッシュボードの `n_bets` 生表示、ジョブ通知内 `job_id` 露出等。Stage 3 試用チェックリストに §9.9 準拠確認を含めること。

#### 9.9.6 推奨馬券（PAT 買い方）の表示形式

Status: **Frozen supplement**（2026-05-26 — legacy `PatInstructionPanel` と v3 共通）。

v3（`/v2/*`）および legacy の**推奨馬券・参考候補**は、場外 PAT 入力用の **compact 表記**で表示する。馬名・枠色・人気等は**出さない**。

| 項目               | 規範                                                                                                                                                                                                                   |
| ------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 正本コンポーネント | `PatInstructionPanel`（`frontend/src/components/pat-instruction-panel.tsx`）                                                                                                                                           |
| 行生成ロジック     | `buildPatInstructionLines`（`frontend/src/lib/pat-instruction-lines.ts`）                                                                                                                                              |
| compact 表記       | `formatPatInstruction().compact` — 例: `3 - 7`、`1 > 3,5`、`1,3,5`                                                                                                                                                     |
| 軸馬グルーピング   | ワイド/馬連: 軸流し、馬単: 1着/2着流し、三連: 1-2着固定で3着流し、単勝/複勝: 馬番まとめ                                                                                                                                |
| 禁止               | `formatTicketSelectionCompact`（馬名付き）による 1 点 1 行リストを推奨馬券の主表示に使うこと                                                                                                                           |
| 見出し             | 1 レース画面（`race` あり）: **推奨馬券** / 見送り参考: **参考候補**（補助「購入非推奨」）。`race` なし: **PAT買い方指示** / **PAT買い方（参考・購入非推奨）**。レース名・日付行は sticky ヘッダと重複するため出さない |
| 合計               | 各行の推奨投資額合計を **合計購入金額（推奨投資の合計）** として表示                                                                                                                                                   |
| 禁止               | 「場外 PAT でそのまま入力」等の運用メモをユーザー画面に載せること。`formatTicketSelectionCompact`（馬名付き）を推奨馬券の主表示に使うこと                                                                              |

legacy `PredictionResultCard` と v3 `V2PredictionResult` は同一 `PatInstructionPanel` を共有すること。

#### 9.9.6.1 掛け金設計 — PAT 表示の読み方（Vol.III §08 · v2.8 同期）

Status: **Frozen supplement**（2026-06-01 — Plan §5.1.5 / R#21 転記）。

Operator が PAT パネルから読み取るべき関係は次のとおりである。

| 表示要素                            | 意味                                                                | 正本データ源                                                                |
| ----------------------------------- | ------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| 手順行ごとの 1 点金額（100 円単位） | その組合せへの **1 点あたり** 推奨投資額                            | `prediction.tickets[].amount_jpy` / MILP 後 stake + BetTypeSpec（§9.9.6.2） |
| 行数（手順数）                      | **点数**（券種内の買い目数）                                        | PAT 行生成ロジック                                                          |
| **合計購入金額（推奨投資の合計）**  | **配分総額 ≈ 点数 × 1 点あたり**（端数は 100 円丸め）               | 各行 amount の合計                                                          |
| 券種間の 1 点差                     | 複勝/ワイドは厚め、三連系は薄めの**傾向**（§08 · v1 multiplier 表） | `bet_type_spec`（`VANGUARD_BET_TYPE_SPEC=1` 時）+ Kelly + 戦術束            |

**規律**:

- UI は §08 の典型点数（例: 馬連 5〜15 点）を**定数表示しない** — 実際の点数は MILP 出力が正本である。
- 「回収密度」（的中時 1 点 × 倍率 ≧ 投資総額）は Kelly が自動化する。Operator は合計と 1 点金額の整合のみ確認する。
- 戦術プリセット切替は **セッション開始時／週の区切りを推奨**（レース毎変更は許容 — Plan C#21 中間案）。
- BetTypeSpec **OFF**（既定）時は券種間 1 点差は Kelly + 戦術束 + MILP の間接表現のみ — UI に multiplier 表は出さない。

詳細: [`optimization-design.md`](optimization-design.md) §10.8。

#### 9.9.6.2 BetTypeSpec — 券種別 1 点あたり相対比（C#25 · v2.8.1）

Status: **Frozen supplement**（2026-06-02 — v1.1 案 B 可決 · **実装済** · 層 B v1/v1.1 とも **FAIL** · OFF 維持）。

**正本**: [`optimization-design.md`](optimization-design.md) §10.8.2 · Plan §5.1.6 · [minutes](../analysis/evidence/doctrine_integration_s10_25_bet_type_spec_council_minutes_20260601.md)

| 項目           | 内容                                                                                          |
| -------------- | --------------------------------------------------------------------------------------------- |
| モジュール     | `src/vanguard/analysis/bet_type_spec.py`                                                      |
| 有効化         | `VANGUARD_BET_TYPE_SPEC=1`（**既定 OFF** · 層 B PASS 後 staging）                             |
| UI 影響        | PAT `amount_jpy` が券種別 multiplier 反映（フラグ ON 時のみ）                                 |
| 表示義務       | **multiplier 数値の UI 開示は不要** — Operator は 1 点金額・合計の整合のみ確認                |
| 戦術プリセット | multiplier は **券種不変** — 保守/積極差は `TacticProfile`（`w_*` / `ticket_slot_jpy`）が担う |

**v1.1 multiplier 正本**（2026-06-02 合議 · 参考 — Operator 教育用。本番 UI 定数表示はしない）:

| 券種   | `bet_type`       | multiplier |
| ------ | ---------------- | ---------- |
| 単勝   | `win`            | 1.5        |
| 複勝   | `show`           | 1.75       |
| 枠連   | `frame_quinella` | 1.25       |
| 馬連   | `quinella`       | 1.25       |
| ワイド | `wide`           | 1.75       |
| 馬単   | `exacta`         | 1.5        |
| 三連複 | `trio`           | 1.0        |
| 三連単 | `trifecta`       | 1.0        |

**禁止**: §08 典型点数帯を UI ラベルやツールチップで**固定値**として表示すること（MILP 出力点数が正本）。

#### 9.9.7 Badge 内の括弧（半角）

**Status**: **Implemented**（2026-05-28）

shadcn の `<Badge>` および `ReasonLabelBadge` · `RaceNumberBadge` · `ShrinkPhaseIndicator` · `V2HeaderModeBadge` 等、**ピル型の短いラベル**に載せる文字列の規範である。

##### 括弧

- Badge 内の括弧は **半角 `()` のみ** とする（全角 `（）` 禁止）
- 略語付き指標も半角: **回収率(ROI)** · **見送り(警告)** · **下落が大きい(注意)**

##### 本文との使い分け

| 表示場所                                     | 括弧                                                                           |
| -------------------------------------------- | ------------------------------------------------------------------------------ |
| `<Badge>` 内                                 | 半角 `()`                                                                      |
| タブ名・カード見出し・説明文・テーブルヘッダ | 全角 `（）` 可（補足・句読点）。略語は §9.12.9 の **日本語(略語)**（半角括弧） |

同一ラベルを Badge と本文の両方で使う場合は、定数キーを分ける（例: `statusLabel` と `statusBadgeLabel`）。

##### 実装・AI

- 正本: `frontend/src/constants/*-labels.ts`（Badge に渡すエントリ）
- コード編集時: [`.cursor/rules/badge-ui-copy.mdc`](../../.cursor/rules/badge-ui-copy.mdc)
- ダッシュボードの平易文言全般は §9.12.9 · `dashboard-ui-copy.mdc`

#### 9.10 予測履歴（Prediction Timeline）— PRO / PLAY 同等 UX

Status: **Frozen supplement**（2026-05-26）。

PRO と PLAY の 1 レース画面（`/v2/pro/race/*`・`/v2/play/race/*`）は **同一の予測履歴 UX** を用いる。

| 項目                   | 規範                                                                                                                                                                                                                                                                                              |
| ---------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 正本コンポーネント     | `PredictionTimelinePanel`（`frontend/src/components/v2/prediction-timeline-panel.tsx`）                                                                                                                                                                                                           |
| データ取得             | `useV2RacePredict({ vessel, playSessionId, ... })` + `createPredictionSnapshotClient`                                                                                                                                                                                                             |
| 一覧 API               | PRO: `GET .../prediction/snapshots`（各行 `is_adopted`） / PLAY: `GET .../play/sessions/{sid}/races/{id}/prediction/snapshots`                                                                                                                                                                    |
| 本文 API               | PRO: `latest` または `{version}` / PLAY: セッションスコープの `latest` または `{version}`                                                                                                                                                                                                         |
| URL 正本               | `?pv=` = 選択中 run（`prediction_version`）。`?jid=` = 実行中ジョブ（履歴 UI とは独立）                                                                                                                                                                                                           |
| 既定表示               | `pv` 省略時: **PRO** は **採用 run**（`adopted.json`）のみ自動表示。未採用時は **出馬表のみ**（最新 DB・予測オーバーレイなし）を既定とし、履歴プルダウン先頭の **「出馬表のみ」** を選択状態とする。予測実行成功直後のみ例外で **新規 run** を `?pv=` に載せて表示する。 **PLAY** は **最新 run** |
| 採用予測（PRO）        | `var/predictions/{race_id}/adopted.json`。BET 完了時 **自動採用**。手動: `PUT .../prediction/adopted` + 履歴 UI「この run を採用」                                                                                                                                                                |
| フォールバック         | 指定 `pv` が一覧に無い → **残存 run の先頭**を取得（削除済み版への GET を避ける）。legacy `/race/[id]` は latest 表示 + 警告のまま                                                                                                                                                                |
| 削除                   | 1 件: `DELETE .../{version}` または `POST .../{version}/delete`。全件: `DELETE .../snapshots` または `POST .../snapshots/delete`。Next.js プロキシは `POST` フォールバックを正とする（`api-client.ts`）                                                                                           |
| 削除 UX                | 確認ダイアログ後も**スクロール位置を維持**（`preserve-scroll-position.ts`）。表示中 run 削除時はカードを一時維持し `opacity` で再取得待ち。全削除後は結果を即クリア                                                                                                                               |
| 削除後 fetch           | `useV2RacePredict` は削除直後に **楽観的に一覧から除去**し、`recentlyDeletedVersionsRef` で削除済み `prediction_version` への GET を抑止する（404 をコンソールに出さない）                                                                                                                        |
| 404 扱い               | 版指定 404 は UI エラーにしない（正常系）。**PRO** は履歴 **0 件でも** `PredictionTimelinePanel` を表示し、プルダウン先頭 **「出馬表のみ」** のみ選択可能とする。**PLAY** は履歴 0 件時はパネル非表示（従来どおり）                                                                               |
| 永続化                 | Docker 再起動後も `./var/predictions/`（PRO）・`./var/play_mode/`（PLAY）から復元                                                                                                                                                                                                                 |
| モバイル               | **カスタムプルダウン**（Popover — 2 件以上時）。**トリガー・メニュー項目とも 2 行固定**（1 行目: 日時·戦術·購入推奨/見送り / 2 行目: 点数·金額 等）                                                                                                                                               |
| PC                     | **カスタムプルダウン**（同一 Popover — モバイル/PC 共通・2 行表示）                                                                                                                                                                                                                               |
| ラベル                 | §9.9 — `formatJstTimestamp` + 予測種別（戦術なしは「標準」）+ **購入推奨/見送り**（`prediction-timeline-labels.ts`）。例: `2026-05-26 15:35:19 · 標準 · 見送り`                                                                                                                                   |
| 点数・金額（履歴行）   | BET 時のみ `tickets` の点数・合計金額。NO_BET 時は **0 点・0 円**（`reference_tickets` は結果パネルの参考表示のみ）。PRO 採用 run は補助行に **採用** を付与                                                                                                                                      |
| PLAY 追加表示          | 当該 run がセッション確定対象のとき `purchase_status` を **購入待ち / 購入確定 / 見送り確定** と表示                                                                                                                                                                                              |
| PRO 評価               | `POST .../prediction/evaluate` は PRO のみ。表示中 run と URL `pv` 一致時のみ実行（legacy 同等）                                                                                                                                                                                                  |
| 配置順（予測パネル内） | **ステータス**（`PredictionSourceAudit`）→ **予測履歴**（`PredictionTimelinePanel`）→ 予測結果詳細（`V2PredictionResult` / PAT）→ 予測実行 UI → PLAY 購入パネルまたは PRO 評価                                                                                                                    |

**vessel 分離（不変）**: PLAY 予測 JSON を PRO 用 `var/predictions/` に二重保存しない。読取 API のみ PRO/PLAY 対称とする。

#### 9.10.1 レース一覧ステータス記号

Status: **Frozen supplement**（2026-05-26）。

PRO / PLAY レース一覧（`/v2/pro/races`・`/v2/play/races`）の各行右端に **1 レース 1 記号** を表示する。詳細は Tooltip。

| 記号 | 意味                                  | 優先度 |
| ---- | ------------------------------------- | ------ |
| ◎    | 的中（評価済み）                      | 最高   |
| ×    | 外れ（評価済み）                      | 最高   |
| 購   | PLAY 購入確定                         | 高     |
| 待   | PLAY 購入待ち                         | 高     |
| 見   | PLAY 見送り確定                       | 高     |
| 予   | 予測済み（スナップショット 1 件以上） | 低     |

- API: `GET /api/races/operational-status?date=&session_mode=&play_session_id=`
- PRO の評価対象: **採用版**（`adopted.json`）。PLAY の評価対象: **購入確定版**（`race_decisions`）

#### 9.10.2 出馬表「予想」列 — 予算後印（legacy・フォールバック）

Status: **Frozen supplement**（2026-05-26 UX follow-up）。**正本は §9.10.3**（EV 印・実装済）。本節は API に `entry_marks` が無い旧スナップショット向けフォールバックロジック（`buildLegacyVanguardPredictionMarksByHorse`）の記録である。

v3 PRO / PLAY 1 レース画面の `RaceCardTable` に、**表示中の予測 run** があるときのみ **「予想」列** を挿入する（馬名ブロックとオッズの間）。netkeiba の予想印・ML 勝率・confidence / ERI 数値は **表示しない**（§9.3 内部数値非表示と整合）。印は **Vanguard 独自体系**であり netkeiba 予想印ではない。

| 印  | 意味         | 導出（`mark_basis=budget_tickets`・`race-prediction-marks.ts`）                     |
| --- | ------------ | ----------------------------------------------------------------------------------- |
| ◎   | 本推奨の軸   | 本推奨チケット（`decision=BET` の `tickets`）の `horse_number` うち、推奨額合計最大 |
| ○   | 本推奨の相手 | 本推奨チケットに含まれるが ◎ 以外の馬                                               |
| △   | 参考         | 見送り（`decision≠BET`）時の `reference_tickets` のみに含まれる馬                   |
| ―   | 推奨なし     | 上記いずれにも該当しない馬（セルは em dash）                                        |

| 項目           | 規範                                                                                                           |
| -------------- | -------------------------------------------------------------------------------------------------------------- |
| データソース   | `prediction.tickets`（MILP・予算上限後の採用券）および NO_BET 時の `reference_tickets`                         |
| 表示条件       | `prediction` prop が非 null（予測 run 読込済）。未実行時は列自体を出さない                                     |
| フォールバック | API に `entry_marks` が無い旧スナップショットでは本節ロジック（`buildVanguardPredictionMarksByHorse`）を用いる |
| 金額           | **非表示**（印のみ）                                                                                           |
| タイポ         | **Geist Mono**（`font-mono tabular-nums`）。列ヘッダ「予想」も同様                                             |
| a11y           | `vanguardPredictionMarkAriaLabel()` — ◎=本推奨の軸 / ○=本推奨の相手 / △=参考 / ―=推奨なし                      |
| 配線           | `/v2/pro/race/[raceId]`・`/v2/play/race/[raceId]` から `LatestPredictionResponse` を `RaceCardTable` に渡す    |
| 一覧記号との差 | §9.10.1 の ◎×購待見予 は**レース単位の運用状態**。本節の ◎○△ は**馬単位の推奨印**であり別体系である            |

#### 9.10.3 出馬表「予想」列 — 予算執行前 EV 印（正本・実装済）

Status: **実装済**（2026-05-27）。新規予測 run は API 正本 `entry_marks` を優先表示。旧スナップショットは §9.10.2 にフォールバック。

##### 目的と役割分担（案 A）

| UI 領域                         | 表示内容                       | データソース                                    |
| ------------------------------- | ------------------------------ | ----------------------------------------------- |
| 出馬表「予想」列                | **誰が EV 的に強いか**（◎○△―） | 予算執行前 `executable_candidates` の単勝 EV 印 |
| 予測結果パネル / PAT 買い方表示 | **実際にいくら買うか**         | 予算・MILP 後の `prediction.tickets`（採用券）  |

戦術プリセットや買い方（`play_race_stance` 等）の変更だけでは印は変わらない。**再予測**が必要である。複式券（馬連・三連複等）は印導出に使わず、**単勝（`bet_type=win`）の `expected_return_index`（ERI）のみ**を正とする。

##### 印定義（`mark_basis: pre_budget_ev_win`）

サーバーが予測パイプライン内で導出し、API 正本フィールド `entry_marks` として返す。

1. `candidate_tickets` を EV 閾値（`min_expected_return_index` 等）でフィルタ → **`executable_candidates`**
2. **`bet_type=win` のみ**対象。同一馬番に複数 win 候補がある場合は **`max(expected_return_index)`** をその馬の代表 ERI とする
3. 代表 ERI **降順**でランク付け:
   - **1 位 = ◎**（`honmei`）
   - **2 位以降で閾値通過 = ○**（`aite`）。暫定ルール: **閾値通過した全 `win` 候補のうち ◎ 以外は ○**（実装時に上位 N 頭 cap を設ける場合は本節を改定する）
   - **△**（`sankou`）: **`reference_candidates`**（閾値未満）にのみ含まれ、`executable_candidates` の win 候補に**含まれない**馬
   - **―**: 上記いずれにも該当しない馬（`entry_marks` にキーなし → フロントは em dash 表示）

**◎ の tie-break**: 同一 ERI の場合は **`horse_number` 昇順**で 1 頭のみ ◎ とする（deterministic）。

##### API フィールド

`PredictionResultPayload` および `LatestPredictionResponse` に以下を返す。

```python
entry_marks: dict[int, Literal["honmei", "aite", "sankou"]] | None = None
mark_basis: Literal["pre_budget_ev_win", "budget_tickets"] | None = None
```

| フィールド    | 意味                                                                                            |
| ------------- | ----------------------------------------------------------------------------------------------- |
| `entry_marks` | 馬番 → 印種別。`honmei`=◎ / `aite`=○ / `sankou`=△。― の馬はキーを持たない                       |
| `mark_basis`  | 印の導出根拠。新規予測は `pre_budget_ev_win`。旧スナップショットは `budget_tickets` または null |

OpenAPI エクスポート・`types:generate:api` は API 実装と同一バッチで実施済である。

##### フロント表示

| 優先順位 | 条件                                         | 表示ロジック                                                   |
| -------- | -------------------------------------------- | -------------------------------------------------------------- |
| 1        | `entry_marks` が非 null                      | API 正本を ◎○△ にマッピングして表示                            |
| 2        | `entry_marks` が無い（旧スナップショット等） | §9.10.2 `buildVanguardPredictionMarksByHorse` にフォールバック |

##### 共通 UI 規範（§9.10.2 と共有）

| 項目           | 規範                                                                                                        |
| -------------- | ----------------------------------------------------------------------------------------------------------- |
| 表示条件       | `prediction` prop が非 null。未実行時は列自体を出さない                                                     |
| 数値非表示     | ERI / confidence / 推奨額は **印のみ**表示（§9.3）                                                          |
| タイポ         | **Geist Mono**（`font-mono tabular-nums`）。列ヘッダ「予想」も同様                                          |
| a11y           | `vanguardPredictionMarkAriaLabel()` — ◎=本推奨の軸 / ○=本推奨の相手 / △=参考 / ―=推奨なし                   |
| 配線           | `/v2/pro/race/[raceId]`・`/v2/play/race/[raceId]` から `LatestPredictionResponse` を `RaceCardTable` に渡す |
| 一覧記号との差 | §9.10.1 のレース単位記号と本節の馬単位印は別体系                                                            |

実装 evidence: [`doctrine_integration_P17_stage3b_frontend_20260526.md`](../analysis/evidence/doctrine_integration_P17_stage3b_frontend_20260526.md) §7。

#### 9.10.4 出馬表と予測履歴の時点整合（実装済）

Status: **実装済**（2026-05-29）。`entry_snapshot` 保存・履歴連動表示（`useRaceEntryDisplay`）・旧 JSON 向け `GET .../snapshot-odds-by-minute` オッズ再構成 + `RaceEntryFallbackBanner` を実装した。

**2026-05-31 合議・2026-06-01 実装反映**: 本番は **Phase C（観測契約統一）→ Phase D（τ 市場レイヤ）** まで完了（[`odds-time-pipeline-design.md`](odds-time-pipeline-design.md) §2.1・§7）。出馬表 `entry_snapshot` のオッズ列・`PredictionSourceAudit` の参照オッズ・EV 計算は **同一 `OddsObservation`** を参照する。`applied_minutes_before` は採用オッズの τ、`computed_minutes_before` は押下瞬間の残り分（混同禁止）。旧 JSON で `applied_minutes_before < 0` の run は「発走前（時点不明）」表示にフォールバックする（`formatAppliedOddsRelativeLabel`）。§7.1 既知の残差は [`otp_d3_tau_phase_d_20260601.md`](../analysis/evidence/otp_d3_tau_phase_d_20260601.md) を参照する。

##### 原則

予測履歴（`?pv=` / `PredictionTimelinePanel`）の切替は、**表示中の予測 run と同一時点の出馬表**に UI を揃えることを正本とする。運用者が「あのとき何を見て判断したか」を再現できることが目的である（§3.2.1 の参照時点表示と整合）。

| レイヤ                                                       | 正本                                                                                                                                              |
| ------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| 予測結果（`decision` / `tickets` / PAT / 見送り理由）        | 当該 run の `LatestPredictionResponse`（既存）                                                                                                    |
| 出馬表「予想」列                                             | 当該 run の `entry_marks`（§9.10.3・既存）                                                                                                        |
| **出馬表行データ**（枠・馬名・オッズ・人気・馬体重・着順等） | **当該 run の `entry_snapshot`**（本節・API §4.7.1）                                                                                              |
| **出馬表見出し括弧書き**                                     | **当該 run の `snapshot_at`（JST）**。補助として `applied_minutes_before` があれば予測パネル側（`PredictionSourceAudit`）と重複しない範囲で併記可 |

**禁止**: 履歴で古い run を選んだまま、出馬表だけ最新 DB（確定着順・更新後オッズ等）を表示し続けること。レース後に DB が進んでも、選択中 run の再現性を損なわない。

##### 実装マッピング（2026-05-29）

| 項目                         | 実装                                                                                                          |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------- |
| `RaceCardTable` の `entries` | `useRaceEntryDisplay` → `entry_snapshot` 優先、旧 JSON は `resolveRaceEntryDisplayState` フォールバック       |
| 見出し `（最終更新: …）`     | 予測表示中は `formatRaceEntryTableAsOfParenthetical`、未実行は `formatRaceEntryTableDbFreshnessParenthetical` |
| 予測 JSON 保存               | `capture_entry_snapshot` で推論後 `entries` を `entry_snapshot` として同梱                                    |
| サーバー推論                 | `_apply_runtime_snapshot_odds` 適用後の行をスナップショットに永続化                                           |

##### データ正本 — `entry_snapshot`

API 契約の型定義は `api-and-data-contract.md` §4.7.1 を正本とする。概要のみ記す。

- **保存タイミング**: 予測パイプラインが `RaceDetail` を確定した直後（オッズ分前スナップショット適用後を含む）。`write_prediction_snapshot` と同一 JSON に書く。
- **内容**: `RaceEntry` と同型の `entries[]`（推論に露出した列を漏れなく）。最低限 **馬番・枠・馬名・斤量・騎手・調教師・単勝オッズ・人気・馬体重・増減**。着順は run 時点で未取得なら `null`（レース後に DB だけ確定着順が載る矛盾を防ぐ）。
- **メタ**: 行データと併せ、既存の `snapshot_at` / `data_version` / `computed_minutes_before` / `applied_minutes_before` を正とする（重複定義しない）。

##### UI 挙動

| 状態                                            | 出馬表データ源                  | 見出し括弧書き                                              |
| ----------------------------------------------- | ------------------------------- | ----------------------------------------------------------- |
| 予測未実行（履歴 0 件）                         | `RaceDetail.entries`（DB 最新） | `RaceDetail` の DB 最終更新、または括弧なし                 |
| 予測 run 表示中（`?pv=` あり / 既定採用・最新） | `prediction.entry_snapshot`     | `最終更新: {snapshot_at}`（`formatJstTimestamp`）           |
| 旧 JSON に `entry_snapshot` 無し                | フォールバック（下記）          | `snapshot_at` は run から表示。行はフォールバック結果に従う |

**フォールバック（旧スナップショット）**:

1. `applied_minutes_before` と `odds_anomaly` からオッズ列のみ再構成できる場合 → オッズ列に **「参照オッズ: 発走 N 分前」** と整合する値を当て、他列は **最新 DB** とし、表上部に **注意 Banner**（「当時の出馬表の一部のみ復元。オッズ以外は最新データです」）を 1 行表示する。
2. 再構成不可 → **最新 DB** を表示し、同 Banner で **「当時の出馬表は復元できません」** と明示する。見出しの `snapshot_at` は run の実行時刻として残す（「いつ予測したか」は分かるが「当時の表」は不可）。

**予測未選択時と DB 鮮度**: レース一覧・レースヘッダで「DB がいつ更新されたか」を示す用途があれば `RaceDetail.db_data_timestamp_*` を別ラベル（例: **データ更新**）に分離し、出馬表見出しの **最終更新** と混同しない（§9.9.3 表を参照）。

##### Frontend 実装指針

| 項目                   | 規範                                                                                                                                            |
| ---------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| 表示用 rows の組み立て | `useRaceEntryDisplay(race, prediction)` → `V2RaceDetailLayout` 経由で `RaceCardTable` に `entries` を渡す                                       |
| 見出し                 | `formatRaceEntryTableAsOfParenthetical(prediction)` — `snapshot_at` 正本。DB 用は `formatRaceEntryTableDbFreshnessParenthetical(race)` 等に分離 |
| `?pv=` 変更            | `prediction` 差し替えに連動して `displayEntries` と見出しを同一 tick で更新（出馬表のみ遅延しない）                                             |
| §3.2.1                 | `PredictionSourceAudit` の参照オッズ表示は維持。出馬表オッズ列と矛盾する場合は §9.10.4 優先（表は `entry_snapshot`）                            |

##### 実装フェーズ（推奨）

| フェーズ          | 内容                                                                                                                 | 完了条件                                                           |
| ----------------- | -------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------ |
| P1 API            | `PredictionResultPayload` / `LatestPredictionResponse` に `entry_snapshot` 追加。予測保存時に推論後 `entries` を同梱 | OpenAPI 同期・単体テストで round-trip                              |
| P2 UI             | 履歴切替で `RaceCardTable` + 見出しを run 時点に連動                                                                 | PRO/PLAY 1 レースで手動確認: 履歴切替後オッズ・見出しが run と一致 |
| P3 フォールバック | 旧 JSON のオッズ再構成 + Banner                                                                                      | 既存 `var/predictions/` の版を 1 件選び Banner/再構成を確認        |

##### 関連

- §3.2.1 予測種別・参照時点（`applied_minutes_before`）
- §9.8.6 1 レース 2 カラム（出馬表ブロック）
- §9.10 予測履歴 UX
- `api-and-data-contract.md` §4.7.1・§4.3（`RaceDetail` は **ライブ参照用** と明記）
- サーバー: `prediction_service._apply_runtime_snapshot_odds` · `prediction_snapshot_store.write_prediction_snapshot`

### 9.11 Dev UI — 閲覧専用デバッグ UI

Status: **Implemented**（Dev-0〜Dev-4 完了）。

#### 9.11.1 目的と位置づけ

本節は **`/dev` 配下**に置く、**開発・障害調査・内部検証用**の Web UI 規範である。日常運用の正本は引き続き **`/pro`・`/play`**（§9.1）とする。

| 観点               | Dev UI                                        | `/pro`・`/play`（Operator UX）      |
| ------------------ | --------------------------------------------- | ----------------------------------- |
| 利用者             | 開発者・運用責任者（同一 LAN / デスクトップ） | 運用者                              |
| データ正本         | **常に PRO 経路**（`session_mode=pro`）       | vessel ごとに pro / play            |
| Vol.VI vessel      | **該当しない**（第 3 vessel ではない）        | PRO / PLAY 2 vessel                 |
| 統計・`mvp_weekly` | **書込み禁止**（閲覧のみ）                    | PRO のみ本格統計に計上              |
| 内部数値           | **開示可**（§9.11.5）                         | §9.3 に従い非表示（理由ラベルのみ） |
| モバイル           | **不可**（§9.11.4）                           | モバイルファースト（§9.8.2）        |
| `/pro` からの導線  | **禁止**（§9.11.4）                           | —                                   |

legacy UI（`/legacy/*`）削除後も内部数値を確認できる **後継デバッグ面** として位置づける。Operator UX Doctrine（§9.3）の規律は **Dev UI では緩和**するが、**`/pro` 画面には影響しない**（別ルート・別レイアウト）。

#### 9.11.2 ビジュアル（§9.8.7 との関係）

Dev UI は **ダークモードではない**。§9.8.7 の **ライト配色固定** を維持し、本文（カード・出馬表・予測パネル等）は `/pro` と同型の **ライトパレット** を用いる。

PRO/PLAY と同様、**ヘッダー帯・フッター帯のみ** vessel 色でモード差を表す。

| 部位              | Dev UI 規範                                                                                                             |
| ----------------- | ----------------------------------------------------------------------------------------------------------------------- |
| ヘッダー/フッター | **黒**（例: `#171717` / Tailwind `neutral-900`）+ **白文字**。常時 **「DEVモード（開発者モード）」** ラベルを帯内に表示 |
| 本文              | `bg-background` 等、既存 v3 ライトトークン（§9.8.8）を流用                                                              |
| `.dark` クラス    | **付与しない**。`prefers-color-scheme` 連動も **しない**（§9.8.7 準拠）                                                 |

§9.8.8 の PRO=`#1e3a8a` / PLAY=`#f97316` に加え、Dev 帯色は **`#171717`（暫定）** を正本とする。HEX 確定時は §9.8.8.1 に追記する。

#### 9.11.3 ルートと PRO 閲覧の対応

Dev UI のルートは **`/pro/*` と対称** とし、実装は **PRO ページコンポーネントの共有** を正本とする（コピペによる `/pro` との乖離を禁止）。

| Dev ルート               | 対応する PRO 正本  | 備考                                                                                                                  |
| ------------------------ | ------------------ | --------------------------------------------------------------------------------------------------------------------- |
| `/dev/pro`               | `/pro`             | ダッシュボード + **週次運用監視**（CG-1 KPI/詳細・推奨 5 週・traceability 等）+ **思想整合**（`#doctrine-alignment`） |
| `/dev/pro/performance`   | `/dev/pro`         | **301 互換**（§9.12 タブ統合済）                                                                                      |
| `/dev/pro/races`         | `/pro/races`       | レース一覧                                                                                                            |
| `/dev/pro/race/[raceId]` | `/pro/race/[id]`   | 1 レース + 内部数値パネル                                                                                             |
| `/dev/pro/settings`      | `/pro/settings`    | preview GET のみ（commit 不可）                                                                                       |
| `/dev/pro/predictions`   | `/pro/predictions` | 予測履歴                                                                                                              |

**P13 思想整合（2026-05-28 統合）**: 専用ルートは廃止。`V2DoctrineAlignmentPanel`（`v2-doctrine-alignment.ts`）を **`/pro` 本文**および Dev **`/dev/pro` の「今週の状況」タブ**に配置する。表示項目: Zone 配分・signed KL 6 マス・school 分類・週次損失 4 区分・戦術切替（週内）等。監視専用（Plan §5.13.2）。Pro では auto-halt / 的中率 verdict は既存カードと重複しないよう `embedded` モードで戦術切替のみ別カード化。

**API 契約**:

- すべての fetch / predict 系リクエストは **`session_mode: "pro"`** を固定する（`session_mode=dev` は **定義しない**）。
- 予測スナップショットは `PredictionVessel = "pro"`（`prediction-snapshot-client.ts` の PRO 分岐）を使用する。
- PLAY セッション（`sessionStorage` の `vessel=play`）中でも **`/dev` では PLAY へリダイレクトしない**（Dev 専用 route guard）。

**フロント実装指針**:

- route group: `frontend/src/app/(dev)/dev/...`
- レイアウト: `DevLayoutShell`（黒ヘッダー/フッター）。`(operator)/` の `V2LayoutShell` とは分離
- ページ: `uiMode: "operator" | "dev"` または `readOnly: true` を共有 PRO コンポーネントへ渡す
- `V2Vessel` 型（`pro` \| `play`）は **拡張しない**

#### 9.11.4 アクセス制御

| 制御              | 規範                                                                                                                                                                            |
| ----------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 有効化            | 環境変数 **`VANGUARD_DEV_UI_ENABLED=1`**（**frontend / api** 両コンテナ。本番 Docker では **既定 off**）。`0` / 未設定時は `/dev/*` を **404**、API は `dev_debug` を付与しない |
| モバイル          | **アクセス不可**。Next.js **middleware** で User-Agent / viewport 判定に加え、**サーバー側で拒否**（UI のみの `hidden md:` では不十分）                                         |
| `/pro` からの導線 | ナビ・フッター・sitemap・運用画面から **リンク禁止**（§9.9.1 の内部キー非表示と同趣旨）                                                                                         |
| PLAY リダイレクト | `syncProSessionForRoute` 等の PLAY 退避を **`/dev` では適用しない**                                                                                                             |
| sessionStorage    | Dev 中は **`declareProSession` / PLAY 宣言を必須としない**（統計 vessel を汚さない。API は pro 固定で足りる）                                                                   |

#### 9.11.5 閲覧専用（mutation 禁止）

Dev UI は **read-only** である。次の操作 UI は **非表示または無効化** する。

| 禁止操作       | PRO 画面での例                            |
| -------------- | ----------------------------------------- |
| 予測実行       | `onPredict`                               |
| 予測履歴削除   | `deleteSelectedSnapshot` / `deleteAll`    |
| 採用版更新     | `adoptPredictionVersion`                  |
| 設定コミット   | `POST .../mutation/commit`                |
| 遊びモード開始 | `PlayModeStartDialog`                     |
| PLAY 購入確定  | `V2PlayPurchaseActions`（Dev スコープ外） |

**許可する read 操作**: レース詳細 GET、予測スナップショット GET、監視 JSON GET、`GET /api/portfolio/budget`、影響プレビュー **preview POST**（副作用は preview ファイルのみ・§9.4.4 `var/` 配下）。

**Dev-4（実装済）**: Dev 有効時かつリクエストヘッダー **`X-Vanguard-Dev-Debug: 1`** 付きの GET のみ、API が **`dev_debug`** フィールドを付与する（二重ゲート）。対象: 予測 latest / by-version、予算 GET。フロントは `/dev/*` からの fetch でヘッダーを自動付与し、`DevInternalMetricsPanel` で JSON 開示する。スナップショット保存時は `dev_debug` を含めない。

**第 1 弾（Dev-1）**: 既存 API レスポンス内の非表示項目を Dev パネルで開示。Dev-4 はサーバー側で追加内部数値を組み立てる。

#### 9.11.6 Dev で追加開示する内部数値（代表）

§9.3・§9.9 で `/pro` から隠している項目のうち、Dev で開示する代表例:

| カテゴリ | 開示例（Dev のみ）                                                    |
| -------- | --------------------------------------------------------------------- |
| 予測     | `decision_score`、券種別 EV / ERI、MILP 目的スコア、生 `BET`/`NO_BET` |
| NO_BET   | 閾値数値、`no_bet_reason_code`、券種別生理由                          |
| shrink   | `bet_size_scale` 乗数、`recommended_action` 生値                      |
| 予算     | Kelly 比率、ガードレール乗数、runtime override の effective 内訳      |
| 監視     | `roi_proxy` / `max_drawdown` 等の生 metric（ラベル翻訳は任意）        |
| 診断     | `realtime_ml_diagnostics` 全文（成功時も可）、raw JSON 折りたたみ     |

Dev パネル内では **生 JSON・内部キー表示を許可** する（§9.9.1 の禁止は **`/pro`・`/play` に限定**）。

#### 9.11.7 §9.3 / §9.8 / legacy との関係

- **§9.3 Operator UX**: `/pro`・`/play` では不変。Dev は別ルートの例外。
- **§9.8.7 カラーモード**: Dev の黒ヘッダーは **vessel アクセント** であり、ダークモード follow-up ではない（§9.8.7「将来」非搭載決定と矛盾しない）。
- **`/legacy/monitoring`**: **2026-05-28** に CG-1 詳細・推奨アクション 5 週表を Dev `/dev/pro` 週次タブへ統合済み（§9.12.8）。`/legacy/monitoring` は共有コンポーネントの参照用。legacy ルート群のコード削除は Stage 5 観察後に別 PR（§1.1.4）。

#### 9.11.8 実装フェーズ（目安）

| 段階  | 内容                                                                                | 判定                         |
| ----- | ----------------------------------------------------------------------------------- | ---------------------------- |
| Dev-0 | `VANGUARD_DEV_UI_ENABLED` + middleware + `DevLayoutShell` + 404 骨格                | env off で `/dev` 不可       |
| Dev-1 | `/dev/pro/race/[id]` + 共有 PRO 1 レース + `readOnly` + 内部数値パネル              | PRO 閲覧と同一データ         |
| Dev-2 | `/dev/pro` ダッシュボード・`/dev/pro/races`                                         | 監視 GET 整合                |
| Dev-3 | settings preview / predictions（思想整合は `/dev/pro` 週次タブに統合）              | mutation UI なし             |
| Dev-4 | API `dev_debug` フィールド（`VANGUARD_DEV_UI_ENABLED` + `X-Vanguard-Dev-Debug: 1`） | ✅ 二重ゲート・予測/予算 GET |

着手タイミング: P17 Stage 5 観察中〜 legacy 削除前後（checklist §5.14 Dev UI 行を参照）。

### 9.12 性能ダッシュボード（Performance Dashboard）

Status: **Implemented（Perf-1〜4）**（2026-05-28）。Perf-5（競馬場×距離・4プリセット BT）は次四半期候補。

#### 9.12.1 目的と正本

競馬予測の **モデル性能・馬券運用性能・戦術プリセット性能** を分離して可視化し、「どの条件で・どのプリセットで使うべきか」の判断を支援する画面である。

| 正本                                                                                                    | 内容                                                         |
| ------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------ |
| [`performance-dashboard-design.md`](performance-dashboard-design.md)                                    | 画面構成・指標・MVP 範囲・3 レイヤー分離の詳細設計           |
| `artifacts/monitoring/preset_backtest_milp.json`                                                        | 戦術プリセット OOF BT（v2 per-tactic selector · 2026-05-30） |
| [`tactic_preset_redesign_oof_20260530.md`](../analysis/evidence/tactic_preset_redesign_oof_20260530.md) | Gate 2 条件付き GO 証跡                                      |
| 本節 §9.12                                                                                              | WebUI への載せ方・ルート・Dev/Pro 開示差・データ契約の要約   |
| §9.12.9 · `frontend/src/constants/dashboard-ui-labels.ts`                                               | ダッシュボードの**ユーザー向け文言**（平易日本語・略語括弧） |
| [`.cursor/rules/dashboard-ui-copy.mdc`](../../.cursor/rules/dashboard-ui-copy.mdc)                      | 上記文言規約の AI 実装ルール（コード編集時）                 |
| [`.cursor/rules/badge-ui-copy.mdc`](../../.cursor/rules/badge-ui-copy.mdc)                              | Badge 内括弧は半角（§9.9.7）                                 |

§9.1 の **PRO ホーム**（`/pro`）は引き続き **週次運用監視**（CG-1・shrink・auto-halt・理由ラベル）を正本とする。性能ダッシュボードは **別機能** として追加する。PRO ホームを設計書のフル UI で置き換えることはしない。

#### 9.12.2 Dev フル / Pro 要約

| 観点                              | Dev UI（§9.11）                  | `/pro`（Operator UX §9.3）                                     |
| --------------------------------- | -------------------------------- | -------------------------------------------------------------- |
| 位置づけ                          | **フル実装**（設計正本 §1〜§17） | **運用者向け要約**（ラベル・判定・推奨コメント）               |
| 回収率・的中率                    | 生値・券種別表を **開示可**      | **生値非表示**。verdict ラベル（Plan §5.13.4）等に抽象化       |
| AUC・Log Loss・キャリブレーション | **開示可**（モデル性能タブ）     | **原則非表示**                                                 |
| プリセット 4 種比較               | 表・詳細                         | **推奨コメント 1 行** 程度（将来）                             |
| バックテスト監査情報              | JSON / 表で **開示可**           | 監査メタは **非表示**（運用判断に不要な識別子を出さない §9.9） |
| `/pro` からの導線                 | **禁止**（§9.11.4）              | —                                                              |

Dev は PRO コンポーネント共有 + `showInternalMetrics` / `mode: "dev" | "pro"` で切り分ける（§9.11.3 と同趣旨）。

#### 9.12.3 ルート（計画）

| ルート                 | 対応 PRO 正本 | 備考                                                                                    |
| ---------------------- | ------------- | --------------------------------------------------------------------------------------- |
| `/dev/pro`             | `/pro`        | Dev **フル** 性能ダッシュボード（タブ構成は設計正本 §12）。**P13** は「今週の状況」タブ |
| `/dev/pro/performance` | `/dev/pro`    | **301** → `/dev/pro`（`?section=` 引き継ぎ）                                            |
| `/pro`                 | `/pro`        | 週次運用監視 + **思想整合** + **性能要約カード**（Perf-3）                              |

Dev の性能 UI は **`/dev/pro` に統合**済み。`/dev/pro/performance` は旧ブックマーク互換のみ。

#### 9.12.4 データ源（計画）

| 段階    | データ源                                                               | API                                                                                                            |
| ------- | ---------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| Phase 1 | 既存 `artifacts/monitoring/mvp_weekly/`                                | 既存 `GET /api/monitoring/weekly/*`（券種別・ローリング等）                                                    |
| Phase 2 | オフライン生成 `performance_dashboard.json`（バックテスト + 週次集約） | 新規 `GET /api/monitoring/performance`（契約は [`api-and-data-contract.md`](api-and-data-contract.md) に追記） |
| Phase 3 | 条件別・順位別・ベースライン比較の拡張 JSON                            | 同上または query パラメータ                                                                                    |

バックテスト結果と本番運用（`mvp_weekly`）は UI 上 **明示的に区別** する（設計正本 §14.5）。

#### 9.12.5 実装フェーズ（目安）

| 段階   | 内容                                                                                  | 判定                                                                                                        |
| ------ | ------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| Perf-0 | 設計正本 `performance-dashboard-design.md` + 本節 §9.12 起票                          | ✅                                                                                                          |
| Perf-1 | Dev `/dev/pro` 週次タブ — CG-1 詳細・推奨 5 週・券種別・ローリング 8 週・traceability | ✅ 既存 weekly API · §9.12.8                                                                                |
| Perf-2 | `performance_dashboard.json` 生成スクリプト + API + Dev タブ UI（MVP §15.1）          | ✅ Forward Ops 集計                                                                                         |
| Perf-3 | Pro ホーム要約カード（verdict・推奨判定のみ）                                         | ✅ §9.3 準拠 · [impl](../analysis/evidence/doctrine_integration_P17_performance_dashboard_impl_20260528.md) |
| Perf-4 | 条件別分析・グラフ・解釈・モデル性能（§15.2）                                         | ✅ [impl](../analysis/evidence/doctrine_integration_Perf4_impl_20260528.md)（2026-05-28 合議可決）          |
| Perf-5 | 競馬場×距離多軸・4 プリセット BT 比較                                                 | 次四半期候補                                                                                                |
| P13-UI | P13 思想整合パネルのダッシュボード統合（専用ルート廃止）                              | ✅ §9.12.7                                                                                                  |

着手タイミング: Doctrine 層 A forward と **並走可**。ただし `mvp_weekly` の n_bets 不足週では Dev 表示が空になりうるため、Phase 1 はバックテスト artifacts の併記を Dev のみ許容する。

#### 9.12.7 P13 思想整合（doctrine_alignment）の載せ方

**Status**: **Implemented**（2026-05-28）

Plan §5.13（P13 週次レポート）の `doctrine_alignment` ブロックを、運用者が週次運用と同一画面で確認できるよう **専用ルートからダッシュボードへ統合**した。

| 観点           | `/pro`（Operator）                                                             | `/dev/pro`（Dev）                                                     |
| -------------- | ------------------------------------------------------------------------------ | --------------------------------------------------------------------- |
| コンポーネント | `V2DoctrineAlignmentPanel`（`embedded`）                                       | 同上（`showExpandedMetrics` 時は規律カードもフル）                    |
| アンカー       | `#doctrine-alignment`                                                          | 同上（`?section=weekly` 推奨）                                        |
| 開示           | **Zone 配分・signed KL 6 マス**・school・損失 4 区分・的中率・α 等（監視専用） | 同上 + `DevInternalMetricsPanel`（週次タブ末尾）                      |
| データ源       | `GET /api/monitoring/weekly/latest` の `doctrine_alignment`                    | 同上                                                                  |
| 廃止ルート     | `/pro/doctrine`（→ `/pro#doctrine-alignment`）                                 | `/dev/pro/doctrine`（→ `/dev/pro?section=weekly#doctrine-alignment`） |

**§9.3 との関係**: 性能タブ（運用成績・モデル等）の回収率生値非表示は不変。思想整合は **週次監視**（CG-1・auto-halt と同列）であり、Plan §5.13.2 の「可視化のみ・自動配分変更なし」を継承する。的中率の verdict ラベルは `V2HitRateContextCard` が担い、思想整合パネルとの重複は `embedded` で抑える。

**実装**: `frontend/src/components/v2/v2-doctrine-alignment-panel.tsx` · `v2-pro-dashboard-view.tsx` · `v2-pro-performance-dashboard-view.tsx` · 文言 `dashboard-ui-labels.ts`（`doctrineAlignmentTitle` 等）。**証跡**: [`doctrine_integration_P13_dashboard_integration_20260528.md`](../analysis/evidence/doctrine_integration_P13_dashboard_integration_20260528.md)

#### 9.12.6 §9.3 / §9.11 との関係

- **§9.3 Operator UX**: `/pro`・`/play` では変更しない。性能数値の生開示は Dev のみ。
- **§9.11 Dev UI**: 性能ダッシュボードの **フル表示面**。mutation 禁止・`session_mode=pro` 固定は維持。
- **`/legacy/monitoring`**: **2026-05-28** 時点で週次監視の**実装正本は Dev `/dev/pro` 週次タブ**（§9.12.8）。legacy ページは同一カードの参照用。legacy ルート削除後も Dev が後継。

#### 9.12.8 旧週次モニタリング（`/legacy/monitoring`）の Dev 統合

**Status**: **Implemented**（2026-05-28）

旧 UI の週次運用状況画面（`frontend/src/app/legacy/monitoring/page.tsx`）が担っていた **運用監視の必須要素**を、Dev 性能ダッシュボードの **「今週の状況」タブ**（`V2ProPerformanceDashboardView` · `showDevOpsPanels=true`）へ統合した。`/pro` ホームは §9.1 のとおり **簡易 KPI + 思想整合 + 性能要約**のままとし、5 週テーブル等の詳細は Dev のみとする。

| 旧 `/legacy/monitoring`                     | Dev 週次タブでの配置           | コンポーネント                                                           |
| ------------------------------------------- | ------------------------------ | ------------------------------------------------------------------------ |
| CG-1 累積 + **今週増分**（加算対象/対象外） | 週次タブ先頭（KPI 3 枚の直下） | `V2Cg1ProgressDetailCard`（`latest` の `n_bets` / `cg1_count_eligible`） |
| 推奨アクション推移（**直近 5 週**）         | 同上                           | `V2WeeklyRecentActionsCard`（`GET .../recent-actions` の `rows` 全件）   |
| ローリング 8 週安定性                       | 週次タブ後段（既存）           | `V2RollingStabilityCard`                                                 |
| 券種別指標                                  | 週次タブ（既存・拡張列）       | `V2BetTypeMetricsCard`                                                   |

**Dev 週次タブの追加ブロック**（旧 monitoring に無かったが同一タブに集約）: `V2WeeklyTraceabilityCard` · `V2HitRateContextCard` · `V2AutoHaltCard` · `V2DoctrineAlignmentPanel`（§9.12.7）· `DevInternalMetricsPanel`（`dev_debug`）。

**API**: `GET /api/monitoring/weekly/progress` · `latest` · `recent-actions` · `rolling-history`（データ源 `artifacts/monitoring/mvp_weekly/`）。契約は [`api-and-data-contract.md`](api-and-data-contract.md) §4.12。

**実装**: `v2-dev-dashboard-ops-section.tsx` · `v2-weekly-monitoring-display.ts` · `dashboard-ui-labels.ts`（`cg1DetailTitle` / `recentActionsTitle` 等）。**証跡**: [`doctrine_integration_P17_legacy_monitoring_dev_integration_20260528.md`](../analysis/evidence/doctrine_integration_P17_legacy_monitoring_dev_integration_20260528.md)

#### 9.12.9 ダッシュボード UI 文言（平易日本語・略語括弧）

**Status**: **Implemented**（2026-05-28）

`/pro` ホームおよび `/dev/pro` 性能ダッシュボード（全タブ）に表示する**ユーザー向けテキスト**の規範である。投資・ギャンブル・ML・システムのいずれにも不慣れな運用者が読めることを目的とする。

##### 読者・文体

- **平易で丁寧な日本語**（である調の説明文・ラベル）。1文は短く、何の数字・判定かが分かること
- **敬体（です・ます）は使わない**（§1 一般ルールと同じ）
- Plan 節番号・ファイルパス・内部実装名（`ShrinkPhaseIndicator` 等）を**画面に出さない**

##### 専門用語の書き方

- 指標・概念は **日本語名(略語)** とする（括弧内は一般的な大文字略語）
- 英語のみ・API 生キー・`snake_case` をラベルに**そのまま出さない**

| 推奨（UI 表示）                    | 禁止（例）                   |
| ---------------------------------- | ---------------------------- |
| 回収率(ROI)                        | `roi` / ROI のみ             |
| 判別性能(AUC) / 1着を当てる力(AUC) | `win_auc` / AUC のみ         |
| 最大下落幅(Max DD)                 | `max_drawdown` / drawdown    |
| 安定性(Sharpe)                     | Sharpe のみ                  |
| 損益比率(Profit Factor)            | PF                           |
| 安全装置(ガードレール)             | `guardrail_reasons` 生文字列 |
| 対数損失(Log Loss)                 | `log_loss`                   |
| 実際の購入成績                     | 実運用（略語なしの英語混在） |

「縮退」「shrink」は画面に出さず、**慎重運用** · **慎重モード（購入金額を減らす）** · **いまの運用の状態**（`ShrinkPhaseIndicator` の表示・`aria-label`）に置き換える。

##### Badge 内の括弧

- `<Badge>` に載せる判定・状態・理由の短いラベルは **§9.9.7** に従い、括弧は半角 `()` のみとする（例: `下落が大きい(注意)`、`見送り(警告)`）
- タブ `購入成績（全体）` のように Badge でない見出しは全角 `（）` 可

##### 実装正本（単一ソース）

| 種別                         | パス                                                                                                               |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| 主文案                       | `frontend/src/constants/dashboard-ui-labels.ts` — `DASHBOARD_COPY` · `PRODUCTION_OPS_LABEL` · `DASHBOARD_SECTIONS` |
| 性能要約判定                 | `frontend/src/constants/performance-summary-labels.ts`                                                             |
| 的中率判定                   | `frontend/src/constants/hit-rate-context-labels.ts`                                                                |
| 停止シグナル(監視)           | `frontend/src/constants/auto-halt-labels.ts`                                                                       |
| 週次 rollback / ガードレール | `frontend/src/constants/no-bet-labels.ts`（`ROLLBACK_REASON_LABELS` 等）                                           |
| 運用の状態                   | `frontend/src/lib/v2-shrink.ts` · `frontend/src/lib/v2-weekly-monitoring-display.ts`                               |

**新規文言はコンポーネントに直書きしない**。`DASHBOARD_COPY` にキーを追加し、`V2*` カードから参照する。

##### API 値の日本語化

週次監視 API の生値は表示前に必ずラベル変換する。

| フィールド（例）                            | 変換                                                  |
| ------------------------------------------- | ----------------------------------------------------- |
| `latest_rollback_status`                    | `resolveRollbackStatusLabel`                          |
| `rollback_reason` / `recent-actions.reason` | `resolveRollbackReasonLabel`                          |
| `guardrail_reasons`                         | `resolveGuardrailReasonLabels`                        |
| `recommended_action`                        | `formatRecommendedAction` / `resolveShrinkPhaseLabel` |

変換不能な値は生キーを出さず、「—」または「状態を判定できない」等とする。

##### Operator（`/pro`）と Dev（`/dev/pro`）の差

| 観点                      | `/pro`                 | `/dev/pro`                                                       |
| ------------------------- | ---------------------- | ---------------------------------------------------------------- |
| 回収率(ROI)・的中率の生値 | **原則非表示**（§9.3） | `showExpandedMetrics` 時は表・数値を開示可                       |
| 文言セット                | 同上 `DASHBOARD_COPY`  | 同上（タブ名・カード説明は共通）                                 |
| JSON 生キー               | 非表示                 | `DevInternalMetricsPanel` のみ（内部確認用・本節の表向け対象外） |

**実際の購入成績**（`PRODUCTION_OPS_LABEL`）と **過去データでの検証**（`oof_backtest` 等）は、タブ名・`data_kind` ラベル・カード説明で**必ず区別**する（設計正本 §14.5 と同趣旨）。

##### AI・レビュー時

コード編集時は [`.cursor/rules/dashboard-ui-copy.mdc`](../../.cursor/rules/dashboard-ui-copy.mdc) を参照する。Badge の括弧は [`.cursor/rules/badge-ui-copy.mdc`](../../.cursor/rules/badge-ui-copy.mdc) · §9.9.7。本節 §9.12.9 が仕様上の正本である。

変更後は `uv run task quality:frontend` を実行する。
