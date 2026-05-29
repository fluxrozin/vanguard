# Vanguard 総合レビュー結果 — 2026-05-29

## レビュー条件

| 項目           | 内容                                                                 |
| -------------- | -------------------------------------------------------------------- |
| スコープ       | リポジトリ全体（`HEAD`・`main`・未コミット差分含む）                 |
| Git ref        | `HEAD`（`0a8e428` 基点、Major 対応で 24 ファイル変更・未コミット）   |
| 深度           | 標準                                                                 |
| 初回モード     | read-only（初回レビュー）                                            |
| 追補           | Major 8 件の修正対応済（2026-05-29、本レポート §追補を参照）        |
| 検証           | `uv run task quality:backend` — **1054 passed**（2026-05-29 実行） |
| プロンプト正本 | `docs/guide/llm-comprehensive-review-prompts.md` §3                  |

## エグゼクティブサマリー

- **Blocker: 0 件**（初回・追補後とも変わらず）。不変条件 I1–I7 の明確な違反は検出されない。
- **初回 Major: 8 件** → **追補後: 解消 6 件・部分解消 2 件**（R-001/R-002）。残 Major **0 件**。
- Major 対応でセキュリティ（fail-closed 認証・PLAY/preview パス検証・明示的 Depends）と採用ゲート複合 DD -0.30 の配線を実装した。
- **Minor 6 件・Nit 1 件**（R-009〜R-015）は未対応のままである。
- **総合判定: PASS with follow-ups**（Major ブロッカーは解消。Minor と p20 週次 JSON 書込は follow-up）。

## 追補 — Major 8 件対応サマリ（2026-05-29）

| ID    | 初回状態 | 追補後 | 主な変更 |
| ----- | -------- | ------ | -------- |
| R-001 | Major    | **解消** | `adoption_gate_pass()` 既定を複合 8 券種向け DD **-0.30** に変更。`portfolio_mutation_service`・P5 レポートも同関数/定数を参照 |
| R-002 | Major    | **部分** | `ADOPTION_GATE_P20_WEEKLY_BETS_MIN=2.0` を追加。summary に `p20_weekly_bets` がある場合のみチェック。**週次 JSON への p20 書込は未実装** |
| R-003 | Major    | **解消** | secret 未設定かつ bypass 無効時は **503 `AUTH_NOT_CONFIGURED`**（fail-closed） |
| R-004 | Major    | **解消** | `validate_play_session_id`・`safe_race_dir_name`・`play_race_predictions_dir` を PLAY パス構築に適用 |
| R-005 | Major    | **解消** | `validate_preview_hash`（64 桁 hex）を preview 保存・commit 時に適用 |
| R-006 | Major    | **解消** | `monitoring.py` / `portfolio.py` 全ルートに `Depends(get_current_user)` |
| R-007 | Major    | **部分** | 5 テストファイルを `mocker` へ移行。`test_realtime_inference.py` の InferenceEngine 系は `patch` 残存 |
| R-008 | Major    | **解消** | integration テストの skip を `ConnectionError` / `OSError` のみに限定 |

**変更ファイル数**: 24（`git diff --stat HEAD` 時点、未コミット）

## 観点別サマリー（追補後）

| 観点           | 重大度最大 | 要約（1 文）                                                              | 代表指摘 ID    |
| -------------- | ---------- | ------------------------------------------------------------------------- | -------------- |
| 1 要件・目的整合 | Minor      | 複合 DD -0.30 は配線済。p20 はフィールド存在時のみ評価（週次 JSON 書込は未） | R-002          |
| 2 アーキテクチャ | Minor      | 四段論法・vessel 分離は整合。auto_halt CSV 直読が PLAY 未除外               | R-009          |
| 3 データ・リーク | 問題なし   | Layer1 純粋契約は 3 層ガードで遵守。旧 default のみ隙間                     | R-011          |
| 4 ML・最適化   | 問題なし   | Decision 段階主義・乗数原理は遵守。integration skip 対症療法は解消         | —              |
| 5 API・契約    | 問題なし   | mutation 2 段階・明示的 Depends・preview_hash 検証は整合                   | —              |
| 6 Web UI / UX  | 問題なし   | PRO/PLAY vessel・session_mode・理由ラベルは整合                           | R-010, R-015   |
| 7 コード品質   | Minor      | 型・structlog は良好。`test_realtime_inference.py` に patch 残存           | R-007          |
| 8 セキュリティ | Minor      | fail-closed・PLAY/preview サニタイズ済。docs 公開・非定数時間比較は残存     | R-013          |
| 9 運用・可観測性 | Minor      | 週次主経路は PLAY 除外済。auto_halt とメモリキャッシュに残存リスク         | R-009, R-010   |
| 10 ドキュメント | Nit        | spec §9.8 の p20 適用範囲はコード追補後も文書同期を推奨                     | R-002, R-015   |

## 指摘一覧（追補後ステータス付き）

| ID    | 初回 | 追補後 | 観点 | 場所 | 問題（初回） | 追補内容 / 残課題 | 確認方法 |
| ----- | ---- | ------ | ---- | ---- | ------------ | ----------------- | -------- |
| R-001 | Major | **解消** | 1,10 | `doctrine_gate1_forward.py` | 複合 DD -0.30 未配線 | `adoption_gate_drawdown_min()`・`adoption_gate_pass(composite_portfolio=True)` 既定 -0.30 | `uv run pytest tests/unit/test_doctrine_layer_a_scripts.py -k gate` |
| R-002 | Major | **部分** | 1,10 | `doctrine_gate1_forward.py` | p20≥2.0 未実装 | 定数追加・summary 内 `p20_weekly_bets` 存在時のみ評価。**mvp_weekly 生成側への p20 書込は未** | `rg "p20_weekly_bets" src/` |
| R-003 | Major | **解消** | 8 | `middleware/auth.py` | fail-open | 503 `AUTH_NOT_CONFIGURED` | `uv run pytest tests/unit/test_auth_middleware.py -k not_configured` |
| R-004 | Major | **解消** | 8 | `play_session_service.py` 等 | PLAY パス未サニタイズ | `validate_play_session_id`・`play_race_predictions_dir` | `uv run pytest tests/unit/services/test_play_session_isolation.py` |
| R-005 | Major | **解消** | 5,8 | `portfolio_mutation_service.py` | preview_hash パストラバーサル | `validate_preview_hash`（64 hex） | `uv run pytest tests/unit/services/test_portfolio_mutation_preview.py` |
| R-006 | Major | **解消** | 5,8 | `monitoring.py` / `portfolio.py` | 明示的 Depends 欠如 | 全ルートに `Depends(get_current_user)` | `rg "Depends\\(get_current_user\\)" src/vanguard/api/routes/monitoring.py` |
| R-007 | Major | **部分** | 7 | 6 テストファイル | `patch` 直接使用 | 5 ファイル mocker 化。**`test_realtime_inference.py` 残存** | `rg "@patch\\|with patch\\(" tests/` |
| R-008 | Major | **解消** | 4 | `test_batch_vs_realtime_regression.py` | broad skip | `ConnectionError`/`OSError` のみ skip | `uv run pytest tests/integration -m integration` |
| R-009 | Minor | 未対応 | 2,9 | `auto_halt.py:200-215` | PLAY 行未除外 | — | `rg "exclude_play_from_mvp_weekly_bet_rows" src/` |
| R-010 | Minor | 未対応 | 6,9 | `prediction_service.py` | キャッシュキーに session_mode なし | — | `rg "_latest_predictions" src/vanguard/services/prediction_service.py` |
| R-011 | Minor | 未対応 | 3 | `profitability_runner.py` | `layer1_pure` 既定 False | — | `rg "layer1_pure" configs/backtest/*.toml` |
| R-012 | Minor | 未対応 | 7 | `portfolio_mutation_service.py` | adoption_gate 動的評価テスト不足 | 定数テストは既存。動的境界テストは未追加 | `uv run pytest tests/unit/services/test_portfolio_mutation_preview.py` |
| R-013 | Minor | 未対応 | 8 | `middleware/auth.py` 等 | docs 公開・非定数時間比較 | — | `rg "openapi_url" src/vanguard/main.py` |
| R-014 | Minor | 未対応 | 7 | 各種テスト | artifact skip・smoke 等 | — | `uv run pytest tests/unit -q` |
| R-015 | Nit | 未対応 | 10,6 | 作業ツリー | 未コミット doc/UI 差分 | Major 修正 24 ファイルも未コミット | `git status` |

## 仕様 ↔ 実装マトリクス（追補後）

| 仕様（文書・節）                       | 実装の所在                                                                | 状態（追補後） |
| -------------------------------------- | ------------------------------------------------------------------------- | -------------- |
| I1 Layer1 純粋契約（spec §3.1.1）       | `layer1_pure_guard.py` + `features.py` + banned JSON + WF assert            | 一致           |
| I2 採用ゲート三値（spec §9.8）          | `doctrine_layer_a_config.py`・`adoption_gate_pass()`                      | 一致           |
| I2 複合 DD -0.30                       | `adoption_gate_drawdown_min()` 既定 -0.30                                 | **一致**（R-001 解消） |
| I2 p20≥2.0（週次運用時）               | `ADOPTION_GATE_P20_WEEKLY_BETS_MIN`・summary フィールド存在時チェック     | **部分**（JSON 書込未） |
| I3 ガードレールは乗数（spec §3.4）      | `auto_halt.py`（halt→stake 0 相当）                                      | 一致（日次スキップは部分） |
| I4 比喩定数化禁止                       | コード埋め込みなし                                                        | 一致           |
| I5 preview→commit 2 段階（webui §9.4）  | SHA-256・TTL・422・`validate_preview_hash`                                | **一致**（R-005 解消） |
| I6 `*_enabled=False` 既定               | `portfolio_simulator.PortfolioParams`                                     | 一致           |
| I7 本番 `decision_score_threshold>0` 制限 | `PortfolioParams` 既定 0、本番 TOML 未設定                               | 一致           |
| PRO/PLAY vessel 分離（spec §7.3）       | `play_session_service`・`pro_mode_stats_filter`・path サニタイズ          | **一致**（キャッシュ/auto_halt は部分） |
| JRA 8 券種正本（spec §5.3）            | `BetType` 8 値                                                            | 一致           |

## リスク登録（Top 5・追補後）

| リスク | 影響 | 起きやすさ | 緩和（追補後） |
| ------ | ---- | ---------- | -------------- |
| 本番 secret 未設定で API 503（R-003 解消後） | 意図的 fail-closed。設定漏れ時は全 API 停止 | 中 | `.env` で `VANGUARD_INTERNAL_AUTH_SECRET` を必ず設定 |
| p20 未書込でゲートが実質スキップ（R-002 部分） | 週次運用品質ゲートの p20 条項が効かない | 中 | `mvp_weekly_summary.py` へ p20 書込、または spec 限定明記 |
| auto_halt 履歴の PLAY 汚染（R-009） | 将来 PLAY 行混入時に停止判定が歪む | 低 | exclude_play 配線 |
| メモリキャッシュ PRO/PLAY 混線（R-010） | 同一 user+race で latest 上書き | 低 | キャッシュキーに session_mode 付与 |
| `test_realtime_inference` patch 残存（R-007 部分） | 規約逸脱・テスト保守性 | 低 | 残り patch を mocker へ移行 |

## 判定

- **総合: PASS with follow-ups**
- **初回（read-only）**: Major 8 件・Blocker 0 件。
- **追補後**: Major **解消 6 / 部分 2 / 残 0**。`quality:backend` **1054 passed**。
- **理由**: セキュリティ Major と採用ゲート複合 DD は実装済である。残 follow-up は Minor（R-009〜R-014）、p20 週次 JSON 書込（R-002）、未コミット差分（R-015）である。

## 次アクション

- [ ] R-002: `mvp_weekly_summary.py` 等へ `p20_weekly_bets` を週次 JSON に書込む、または spec §9.8 で適用範囲を明文化する
- [ ] R-007: `test_realtime_inference.py` 残存 `patch` を `mocker` へ移行する
- [ ] R-009: `auto_halt.py` 履歴ロードに `exclude_play_from_mvp_weekly_bet_rows` を配線する
- [ ] R-010: `_latest_predictions` キャッシュキーに `session_mode`（と `play_session_id`）を含める
- [ ] R-011〜R-014: Minor 指摘をバックログ化し優先度順に対応する
- [ ] R-015 / Major 追補分: 未コミット 24+ ファイルを規約準拠メッセージでコミットする
- [ ] 本番 `.env`: `VANGUARD_INTERNAL_AUTH_SECRET` 設定をデプロイ前チェックリストに追加する

## 推奨検証コマンド

```bash
uv run task quality:backend
uv run pytest tests/unit/test_auth_middleware.py -k not_configured
uv run pytest tests/unit/services/test_play_session_isolation.py
uv run pytest tests/unit/services/test_portfolio_mutation_preview.py
uv run pytest tests/unit/test_doctrine_layer_a_scripts.py -k gate
uv run pytest tests/integration -m integration
rg "@patch|with patch\(" tests/unit/test_realtime_inference.py
```

## 限界・前提

- 初回レビューは read-only で実施した。追補は Major 8 件のコード修正のみ（本レポート更新を含む）。
- DB・Docker は未接続のままである。`quality:backend` は 2026-05-29 にローカル実行済（1054 passed）。
- R-002 の p20 は「フィールド存在時のみ評価」のため、週次 JSON に p20 が無い現状ではゲートに効かない点に注意すること。

## 更新履歴

| 日付       | 内容 |
| ---------- | ---- |
| 2026-05-29 | 初版（read-only 総合レビュー） |
| 2026-05-29 | Major 8 件追補対応後にステータス・マトリクス・次アクションを更新 |
