# Vanguard Review Package Inventory

レビュー対象: `vanguard-review-code-8557b64-20260611.zip`（モード=read-only、本書はインベントリのみで深いレビューは未実施）

## 1. パッケージ概要

- git_ref: `8557b64`（full: `8557b646937c017cb43fcf6d1deac323da0a4bc4`）
- profile: `code`（説明: 「実装・API・テストレビュー」、目的: 「Python / Frontend 実装と API 契約のレビュー」、対応プロンプト: `docs/prompts/llm-comprehensive-review-prompts.md` の §4.2 または §5 api,security）
- path_count: 1352（展開後の実ファイル数 1353 ≒ `REVIEW_PACKAGE.json` 自身を加えた数。大きな欠落はない）
- generated_at: `2026-06-11T08:24:58.644567+00:00`（`created_at` キーは存在せず。`generated_at` が生成時刻に相当）
- limitations（`REVIEW_PACKAGE.json` 原文）: 「Git 追跡ファイルのスナップショットのみ。未コミット変更・.env・巨大 artifact CSV/DB は含まれない。本番 DB 再現・大規模バックテスト再実行は不可。」

### 含まれる主要ディレクトリ

| ディレクトリ                                                         | 内容                                                                    | 規模                         |
| -------------------------------------------------------------------- | ----------------------------------------------------------------------- | ---------------------------- |
| `.cursor/rules/` + `.cursorrules`                                    | Cursor ルール 13 ファイル + ルート規約                                  | 14                           |
| `src/vanguard/`                                                      | バックエンド本体（analysis 245 / それ以外 107 の .py）                  | 352                          |
| `tests/`                                                             | unit / integration / fixtures                                           | 319 .py + fixture 1 (csv.gz) |
| `frontend/`                                                          | Next.js（app router、operator/dev/admin 画面、v2 コンポーネント 67）    | 208                          |
| `configs/`                                                           | backtest 404 / portfolio 18 / layer1_pure 2 / runtime_correction 5 ほか | 429                          |
| `docs/`                                                              | spec 12 + guide 1 + prompts 1                                           | 14                           |
| `.github/workflows/`                                                 | `ci.yml` / `cd.yml`                                                     | 2                            |
| `docker/` `docker-compose.yml` `alembic_app/` `models/` `artifacts/` | 実行基盤・マイグレーション・`openapi.json`                              | 少数                         |

### 含まれないもの（profile=code の除外 + limitations 由来）

- `scripts/` ディレクトリ本体（後述 §3。`pyproject.toml` の taskipy 定義は `scripts/*.py` を多数参照するが、profile.code の include_prefixes に `scripts/` が無く、ZIP に存在しない）
- `docs/guide/`（`docs-sync.md` 以外）、`docs/overview/`、`docs/history/`、`docs/analysis/evidence/`、`docs/doctrine/` — README が正本として参照する `execution-backlog.md`、`operations-guide.md`、`system-design` 以外の運用文書群は本 profile に含まれない
- `artifacts/` 配下のバックテスト結果・evidence（`openapi/openapi.json` のみ同梱）。CSV / parquet / pkl / db / log は exclude_globs で除外
- `.env`（実機密）、未コミット変更、Git 履歴、学習済みモデルバイナリ
- 本番 DB（JV-Data PostgreSQL / app DB）への接続。大規模バックテスト・再学習は再現不可

## 2. 主要ファイル一覧

### 2.1 Cursor rules（`.cursor/rules/*.mdc` + `.cursorrules`）

| ファイル                                      | 適用                   | 概要（frontmatter より）                                     |
| --------------------------------------------- | ---------------------- | ------------------------------------------------------------ |
| `general.mdc`                                 | alwaysApply            | 言語・文体・技術スタック・コード規約                         |
| `security.mdc`                                | alwaysApply            | 機密情報・依存パッケージ・入力検証                           |
| `quality-cycle.mdc`                           | alwaysApply            | Lint/Format/Type/Test の自動実行サイクル                     |
| `plain-language-responses.mdc`                | alwaysApply            | AI 回答は平易な日本語である調（最優先と明記）                |
| `error-handling.mdc`                          | `src/**/*.py`          | 例外設計の規約                                               |
| `docstring.mdc`                               | `**/*.py`              | Google スタイル・日本語・mkdocstrings                        |
| `test-writing.mdc`                            | `tests/**/*.py`        | pytest-mock / dirty-equals / polyfactory                     |
| `test-fixture.mdc`                            | `tests/**/*.py`        | conftest / fixture 設計                                      |
| `docs-sync.mdc`                               | `docs/**`, `README.md` | トリガー別の必須更新先（guide/spec/history/evidence）        |
| `plain-language-docs.mdc`                     | `**/*.md`, `**/*.mdc`  | ドキュメントの平易化                                         |
| `overview-docs.mdc`                           | `docs/overview/**`     | 入門カタログ規約（対象ディレクトリは本 ZIP に不在）          |
| `badge-ui-copy.mdc` / `dashboard-ui-copy.mdc` | frontend 特定ファイル  | UI 文言規約                                                  |
| `.cursorrules`（ルート）                      | —                      | プロジェクト規約（`uv run` 必須等、README と整合確認が必要） |

### 2.2 仕様・設計 docs（`docs/spec/` ほか）

| ファイル                                         | 行数     | レビュー上の位置づけ                                            |
| ------------------------------------------------ | -------- | --------------------------------------------------------------- |
| `docs/spec/system-design.md`                     | 608      | 全体アーキテクチャの正本                                        |
| `docs/spec/api-and-data-contract.md`             | 908      | API 契約の正本。`artifacts/openapi/openapi.json` と突合する基準 |
| `docs/spec/optimization-design.md`               | 726      | 購入戦略・MILP / Kelly 最適化設計                               |
| `docs/spec/layer1-decision-layer-spec.md`        | 194      | Layer1（純予測層）仕様。リーク禁止境界の定義元                  |
| `docs/spec/methodology-and-metrics.md`           | 259      | 評価方法論・指標（観点 11 の基準）                              |
| `docs/spec/feature-selection-protocol.md`        | 505      | 特徴量選定手順                                                  |
| `docs/spec/odds-time-pipeline-design.md`         | 435      | オッズ時系列パイプライン（時点整合性の正本）                    |
| `docs/spec/portfolio-budget.md`                  | 70       | 予算プロファイル仕様                                            |
| `docs/spec/performance-dashboard-design.md`      | 801      | ダッシュボード設計                                              |
| `docs/spec/webui-guide.md`                       | 1921     | Web UI 仕様（frontend 突合用）                                  |
| `docs/spec/glossary.md` / `future-work-track.md` | 67 / 478 | 用語・将来課題                                                  |
| `docs/guide/docs-sync.md`                        | 103      | ドキュメント同期規約                                            |

### 2.3 backend（`src/vanguard/`、主要ファイルのみ）

- **エントリ・設定**: `main.py`、`config.py`、`exceptions.py`
- **API routes**: `api/routes/predictions.py`、`races.py`、`portfolio.py`、`dashboard_v2.py`、`monitoring.py`、`admin_users.py`、`admin_prediction_history.py`、`internal_auth.py`、`me.py`、`dev.py`、`release_b_experimental.py`、`api/deprecation.py`、schemas 4 ファイル
- **認証・ミドルウェア**: `auth/hmac.py`、`auth/jti_store.py`、`auth/deps.py`、`auth/context.py`、`middleware/auth.py`、`middleware/request_logging.py`
- **services（運用安全性の中核）**: `circuit_breaker_runtime.py`（47KB・最大級）、`circuit_breaker_state_service.py`、`auto_halt_monitoring_service.py`、`discretionary_budget_service.py`、`user_budget_service.py`、`tactical_policy.py`、`tactic_profile.py`、`inference_engine.py`、`meta_inference_engine.py`、`prediction_service.py`、`prediction_race_inference.py`、`realtime_features.py`、`auto_predict_service.py`、`portfolio_mutation_service.py`
- **release_b（限定本番実験レーン）**: `runtime_guard.py`、`dry_run_activation.py`、`live_micro_activation.py`、`access.py`、`contract.py`、`logging_store.py`、`runtime_state.py`
- **analysis（予測・戦略・評価、245 ファイル）**: 中核は `model.py`、`features.py`、`data_loader.py`、`backtest.py`、`portfolio_optimizer.py`、`portfolio_simulator.py`、`milp_selector.py`、`ev_strategy.py`、`tactic_stake_policy.py`、`tactic_race_selector.py`、`auto_halt.py`、`bankroll_update.py`、`ruin_probability.py`、`layer1_pure_guard.py`、`text_leak_auditor.py`、`oof_odds_contract.py`。FPA001 関連: `five_presets_performance_audit.py`（52KB）。Phase T/U 関連: `phase_t_u_production_promotion.py`、`phase_t_u4_circuit_breaker_*.py`（design / simulation*engine / audit_patch）、`phase_t_u4_mid_range*_.py`、`phase*t_u1/u2*\_\_preset_\*.py`
- **DB**: `db/connection.py`（JV-Data 側）、`app_db/`（users / migrate / inference_cache / user_daily_spend 等）、`repositories/`、`alembic_app/versions/001_initial_schema.py`
- **models（ドメインモデル）**: `circuit_breaker_state.py`、`portfolio_mutation.py`、`portfolio_no_bet_reason.py`、`prediction.py`、`race.py`、`odds_observation.py`、`release_b_experimental.py` 等

### 2.4 frontend（`frontend/src/`）

- **ルーティング**: `(operator)/` 配下に `/`、`/races`、`/race/[raceId]`、`/doctrine`、`/settings`、`/admin/users`。`(dev)/dev/` 配下に dev ダッシュボード・`performance`・`release-b-experimental` 等。`app/api/[[...path]]/route.ts`（API プロキシ）、`app/api/auth/[...nextauth]/route.ts` + `src/auth.ts`（Google OAuth / NextAuth）
- **API クライアント**: `lib/api-client.ts`、`lib/dev-api-client.ts`、`lib/me-api.ts`、`lib/admin-users-api.ts`、`lib/api-read-cache.ts`
- **ドメイン表示**: `lib/bet-types.ts`、`lib/prediction-result-mapper.ts`、`constants/no-bet-reason-ui.ts`、`constants/circuit-breaker-labels.ts`、`constants/auto-halt-labels.ts`、`components/v2/`（67 ファイル）、`components/release-b/ReleaseBExperimentalBanner.tsx`

### 2.5 tests（319 .py）

- `tests/conftest.py`、`tests/fixtures/t2_8_l2a/`（csv.gz 1 件のみ）
- `tests/integration/test_batch_vs_realtime_regression.py`（バッチ/リアルタイム予測一致の回帰。学習/推論一致レビューの起点）
- `tests/unit/`（API: `test_prediction_api.py`、`test_auth_hmac*.py`、`test_auth_middleware.py`、`test_internal_auth_api.py`、`test_circuit_breaker_state_api.py` 等。リーク系: `test_meta_model_odds_leak_filter.py`、`test_layer1_pure_guard.py`、`test_model_oof_inner_splits.py`。パッケージ整合: `test_package_external_review.py`）
- `tests/unit/analysis/`（`test_auto_halt*.py`、`test_bankroll_update.py`、`test_kelly_bankroll_weekly_update.py`、`test_bet_type_budget_caps.py`、`test_five_presets_performance_audit_lineage.py`、layer1_t6 系列多数）
- `tests/unit/services/`（`test_tactical_policy.py`、`test_live_portfolio_gates_integration.py`、`test_prediction_service*.py` 等）、`tests/unit/release_b/`（`test_runtime_guard*.py` 等）

### 2.6 evidence / artifacts / reports

- 同梱は **`artifacts/openapi/openapi.json` のみ**。バックテスト結果 CSV、evidence md（`docs/analysis/evidence/`）、`docs/history/`、HTML レポート類は profile=code では除外されている（`configs/review_package_profiles.toml` の profile.code に evidence/history の include なし）
- 評価結果の「証跡」そのものは本パッケージでは検証不能。性能評価レビュー（観点 11）はコード・テスト・spec の設計妥当性確認に限定される

### 2.7 CI/CD・設定

| ファイル                                          | 内容                                                                                                                     |
| ------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| `.github/workflows/ci.yml`                        | backend-quality（uv + `task quality:backend`、ダミー DB 環境変数）、strategy-gate-check ジョブ等                         |
| `.github/workflows/cd.yml`                        | main push で NAS へ SSH デプロイ（secrets 検証つき）                                                                     |
| `pyproject.toml`（76KB）                          | 依存、taskipy タスク定義（`scripts/*.py` 多数参照）、ruff per-file ignore                                                |
| `docker-compose.yml` / `docker/`                  | API + frontend + app-db init.sql + vector（ログ収集）                                                                    |
| `.env.example`                                    | DB / 認証（`VANGUARD_INTERNAL_AUTH_SECRET`、Google OAuth、`AUTH_SECRET`）/ 自動予測 / ユーザー予算デフォルト等のキー一覧 |
| `configs/portfolio/*.toml`                        | 予算プロファイル（`budget_profile_5000_180000*` 系、Kelly 変種、shadow 系）、prod overlay 2 件                           |
| `configs/backtest/`（404 件）                     | layer1_pure / gate_a_lane / diverse_ensemble 等の実験 TOML                                                               |
| `configs/runtime_correction/*.toml`               | baseline / conservative / balanced（+t30）補正プロファイル                                                               |
| `configs/layer1_pure/banned_feature_columns.json` | リーク防止の禁止特徴量リスト（layer1_pure_guard と対）                                                                   |
| `configs/review_package_profiles.toml`            | 本 ZIP の生成定義（機械可読正本）                                                                                        |

## 3. レビュー上の制約

1. **evidence 不在**: バックテスト結果・採用判定 evidence・`docs/history` が同梱されないため、「評価結果の数値そのもの」は検証不能。レビューは評価**設計**（OOF 分割、リーク防止、ゲート条件のコード化）の妥当性確認に限定される。
2. **`scripts/` 不在**: `pyproject.toml` の taskipy タスクと CI が `scripts/*.py` を参照する一方、ZIP に `scripts/` が存在しない（profile.code の include_prefixes に含まれず。profile.standard には含まれる）。週次パイプライン・運用 CLI の実体はレビュー不能。
3. **運用ドキュメント不在**: `operations-guide.md`、`execution-backlog.md`、`external-review-package-guide.md`、`docs/overview/`、`docs/doctrine/` が無く、README からのリンク切れ状態。運用手順と実装の突合（観点 12 相当）は部分的にしかできない。
4. **DB・実行環境なし**: 本番 DB 再現、バックテスト再実行、Optuna 探索、学習は不可（limitations 明記 + 本レビューの read-only 制約）。
5. **モデルバイナリ不在**: `models/` には `wide_cooccurrence.json` のみ。学習済みモデルの実体・キャリブレータは検証不能。
6. **Git 履歴なし**: スナップショットのみ。コミット単位の変更経緯・差分レビューは不可。
7. **テスト fixture の縮退**: `tests/fixtures/` は csv.gz 1 件のみ同梱。一部テストはデータ依存で再実行できない可能性（未確認）。

## 4. フェーズ別に読むべきファイル候補

| フェーズ                                                       | 読むべきファイル                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | 理由                                                                                                             |
| -------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| Phase 1: 正本・不変条件の把握                                  | `docs/prompts/llm-comprehensive-review-prompts.md`（§3.3 / §3.6 全文）、`.cursorrules`、`.cursor/rules/general.mdc`・`security.mdc`・`quality-cycle.mdc`、`docs/spec/system-design.md`、`glossary.md`                                                                                                                                                                                                                                                                                        | 緩めない不変条件・12 観点・重大度定義を確定し、以後の判定基準を固定するため                                      |
| Phase 2: データリーク・評価設計（L3）                          | `analysis/data_loader.py`、`features.py`、`model.py`、`build_training_dataset.py`、`layer1_pure_guard.py`、`configs/layer1_pure/banned_feature_columns.json`、`oof_odds_contract.py`、`text_leak_auditor.py`、`odds_trajectory_features.py`、`pre_off_features.py`、`docs/spec/layer1-decision-layer-spec.md`、`odds-time-pipeline-design.md`、`methodology-and-metrics.md`、`tests/unit/test_meta_model_odds_leak_filter.py`、`test_layer1_pure_guard.py`、`test_model_oof_inner_splits.py` | 時点整合性・OOF 設計・禁止特徴量ガードが spec とコードで一致しているかが本番昇格可否の最上位条件のため           |
| Phase 3: 購入戦略・資金管理（L2/観点 5）                       | `analysis/portfolio_optimizer.py`、`portfolio_simulator.py`、`milp_selector.py`、`ev_strategy.py`、`tactic_stake_policy.py`、`tactic_race_selector.py`、`bankroll_update.py`、`ruin_probability.py`、`bet_type_budget_caps.py`、`discretionary_budget.py`、`configs/portfolio/*.toml`、`docs/spec/optimization-design.md`、`portfolio-budget.md`、対応テスト（`test_kelly_bankroll_weekly_update.py`、`test_bet_type_budget_caps.py` 等）                                                    | Kelly / MILP / 予算上限の実装が設計（資金毀損防止）と一致するか。予測ロジックとの責務分離の確認                  |
| Phase 4: 運用安全性（circuit breaker / auto-halt / Release B） | `services/circuit_breaker_runtime.py`、`circuit_breaker_state_service.py`、`auto_halt_monitoring_service.py`、`analysis/auto_halt.py`、`analysis/phase_t_u4_circuit_breaker_*.py`、`release_b/runtime_guard.py`・`live_micro_activation.py`・`access.py`、`models/circuit_breaker_state.py`、対応テスト（`test_circuit_breaker_runtime.py`、`test_auto_halt_ruin_trigger.py`、`test_runtime_guard*.py`）                                                                                     | 本番での停止・縮退ロジックの正しさは Blocker 直結。U4 で設計中の circuit breaker と既存 runtime の整合確認       |
| Phase 5: API 契約・認証・セキュリティ（L4）                    | `api/routes/*.py`、`api/schemas/*.py`、`auth/hmac.py`・`jti_store.py`、`middleware/auth.py`、`config.py`、`artifacts/openapi/openapi.json`、`docs/spec/api-and-data-contract.md`、`.env.example`、`docker-compose.yml`、`alembic_app/versions/001_initial_schema.py`、`tests/unit/test_auth_*.py`、`test_prediction_api.py`                                                                                                                                                                  | profile=code の指定スコープ（§4.2 / §5 api,security）。契約正本 ↔ openapi.json ↔ 実装の三者突合                  |
| Phase 6: frontend / UX                                         | `frontend/src/lib/api-client.ts`、`app/api/[[...path]]/route.ts`、`src/auth.ts`、`(operator)/` 主要 page、`constants/no-bet-reason-ui.ts`・`circuit-breaker-labels.ts`、`docs/spec/webui-guide.md`、`.cursor/rules/badge-ui-copy.mdc`・`dashboard-ui-copy.mdc`                                                                                                                                                                                                                               | API 契約のフロント側消費と、no-bet 理由・遮断状態などリスク情報のユーザー提示が正しいか                          |
| Phase 7: テスト・CI・パッケージ整合                            | `tests/conftest.py`、`tests/integration/test_batch_vs_realtime_regression.py`、`test_package_external_review.py`、`.github/workflows/ci.yml`・`cd.yml`、`pyproject.toml`（taskipy / quality 定義）、`configs/review_package_profiles.toml`                                                                                                                                                                                                                                                   | 「テストが通る」と「仕様として正しい」の乖離点の特定。CI が strategy-gate-check で何を保証しているかの確認       |
| Phase 8: FPA001 / Phase T-U 昇格判定整合                       | `analysis/five_presets_performance_audit.py`、`phase_t_u_production_promotion.py`、`phase_t_u1/u2/u3/u4_*.py`、`tactic_preset_v3_*.py`、`v31_production_pipeline.py`・`v31_production_preset.py`、`test_five_presets_performance_audit_lineage.py`                                                                                                                                                                                                                                           | 進行中の 5 プリセット→3 タクティクス統合と本番昇格の判定ロジックが、評価設計・ゲート仕様と矛盾しないかの最終確認 |

## 5. 初期リスク仮説

この段階では深いコードリーディングを行っていないため、以下はすべて**今後のフェーズで検証すべき仮説**である（断定ではない）。

- **[仮説] evidence 不在による昇格判定の検証不能リスク**: 本パッケージでは性能 evidence が一切確認できないため、Phase T/U 昇格判定の根拠数値はレビュー対象外。コード上のゲート条件（`phase_t_u_production_promotion.py` 等）が spec と一致していても、「証跡と運用手順の一致」（レビュー階層 L5）は本 ZIP 単独では判定不能の可能性が高い。根拠: §2.6・§3-1。
- **[仮説] `scripts/` 欠落と CI / taskipy の不整合**: `pyproject.toml` の taskipy タスク（例: 行 212–214 の `analysis:*` 系）と ruff per-file-ignores（行 104–105）が `scripts/*.py` を参照するが ZIP に不在。profile.code の include 設計の意図的除外か、運用上の盲点（週次パイプラインがレビュー対象から恒常的に漏れる）かは未確認。
- **[仮説] オッズ時系列特徴のリーク境界**: `odds_trajectory_*`、`pre_off_features.py`、`realtime_features.py` と `oof_odds_contract.py` の存在から、確定オッズ/締切後情報の混入が過去に論点だったと推測される。`banned_feature_columns.json` のガードが学習・推論・バックテスト全経路で強制されているかは未確認（`layer1_pure_guard.py` の適用範囲を要確認）。
- **[仮説] 巨大ファイルの責務集中**: `circuit_breaker_runtime.py`（約 48KB）と `five_presets_performance_audit.py`(約 53KB) は単一ファイルに状態遷移・判定が集中している可能性があり、仕様逸脱が紛れ込みやすい。U4 の circuit breaker 再設計ファイル群との二重実装・齟齬の有無も要確認。
- **[仮説] 本番系とシャドー/実験系の境界**: `configs/portfolio/` に prod overlay と shadow 系 TOML が並存し、`release_b` の live_micro（実資金少額）レーンも存在する。プリセット選択・config 解決の誤りが「シャドー設定で実購入」につながらないかは資金毀損リスクとして優先確認。
- **[仮説] 学習(バッチ)/推論(リアルタイム)の特徴量不一致**: integration テストが `test_batch_vs_realtime_regression.py` の 1 本のみであり、カバレッジが新しい特徴量（odds trajectory / prev_loss 系）に追随しているかは未確認。
- **[仮説] API 契約三者不整合**: `api-and-data-contract.md`（908 行）・`openapi.json`・実装 routes の三者が、deprecation（`api/deprecation.py` の存在から API 改廃が進行中と推測）の過渡期でずれている可能性。
- **[仮説] phase_t_u4 系の「design/patch」ファイルの正本性**: `*_design.py`・`*_spec_patch.py`・`*_audit_patch.py` という命名は、仕様正本が docs ではなく分析スクリプト側に分散している兆候の可能性があり、docs-sync ルールとの整合（仕様正本破綻 = Blocker 候補)を要確認。

以上。次フェーズは本表 Phase 1（正本・不変条件の確定）から開始することを推奨する。
