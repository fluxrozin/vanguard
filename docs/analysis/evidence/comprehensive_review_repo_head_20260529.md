# Vanguard 総合レビュー結果 — 2026-05-29

## レビュー条件

| 項目           | 内容                                                               |
| -------------- | ------------------------------------------------------------------ |
| スコープ       | リポジトリ全体（`HEAD`・`main`・未コミット差分含む）               |
| Git ref        | `HEAD`（Major / Minor 追補対応済）                                 |
| 深度           | 標準                                                               |
| 初回モード     | read-only（初回レビュー）                                          |
| 追補           | Major 8 件 + Minor 6 件対応済（2026-05-29）                        |
| 検証           | `uv run task quality:backend` — **1062 passed**（2026-05-29 実行） |
| プロンプト正本 | `docs/guide/llm-comprehensive-review-prompts.md` §3                |

## エグゼクティブサマリー

- **Blocker: 0 件**（初回・追補後とも変わらず）。不変条件 I1–I7 の明確な違反は検出されない。
- **初回 Major: 8 件** → **追補後: 解消 8 件**。残 Major **0 件**。
- **Minor 6 件** → **追補後: 解消 6 件**。残 Minor **0 件**。
- **Nit 1 件**（R-015 未コミット差分）→ **次アクション追補で解消**。
- **総合判定: PASS**（Major / Minor / 次アクション follow-up は解消済）。

## 追補 — Major 8 件対応サマリ（2026-05-29）

| ID    | 初回状態 | 追補後   | 主な変更                                                                                                      |
| ----- | -------- | -------- | ------------------------------------------------------------------------------------------------------------- |
| R-001 | Major    | **解消** | `adoption_gate_pass()` 既定を複合 8 券種向け DD **-0.30** に変更                                              |
| R-002 | Major    | **解消** | `ADOPTION_GATE_P20_WEEKLY_BETS_MIN=2.0`・summary 評価 + **`mvp_weekly_summary.py` へ `p20_weekly_bets` 書込** |
| R-003 | Major    | **解消** | secret 未設定かつ bypass 無効時は **503 `AUTH_NOT_CONFIGURED`**                                               |
| R-004 | Major    | **解消** | PLAY パスサニタイズ（`validate_play_session_id` 等）                                                          |
| R-005 | Major    | **解消** | `validate_preview_hash`（64 桁 hex）                                                                          |
| R-006 | Major    | **解消** | monitoring / portfolio 全ルートに `Depends(get_current_user)`                                                 |
| R-007 | Major    | **解消** | 6 テストファイル + `test_realtime_inference.py` を mocker 化                                                  |
| R-008 | Major    | **解消** | integration skip を `ConnectionError` / `OSError` のみに限定                                                  |

## 追補 — Minor 6 件対応サマリ（2026-05-29）

| ID    | 初回  | 追補後   | 主な変更                                                                                   |
| ----- | ----- | -------- | ------------------------------------------------------------------------------------------ |
| R-009 | Minor | **解消** | `load_auto_halt_history_from_mvp_weekly` に `exclude_play_from_mvp_weekly_bet_rows` を配線 |
| R-010 | Minor | **解消** | `_prediction_cache_key` に `session_mode` / `play_session_id` を含める                     |
| R-011 | Minor | **解消** | `ModelConfig.layer1_pure` に I1 説明を追加 + `layer1_pure*.toml` 網羅テスト                |
| R-012 | Minor | **解消** | `_build_adoption_gate_relation` の動的境界テスト 3 件追加                                  |
| R-013 | Minor | **解消** | `VANGUARD_API_DOCS_ENABLED`・本番 docs 無効化、`hmac.compare_digest`                       |
| R-014 | Minor | **解消** | `test_smoke.py` を意味のある import 検証に変更（artifact skip / conftest 分割は対象外）    |

## 観点別サマリー（Minor 追補後）

| 観点             | 重大度最大 | 要約（1 文）                                                      | 代表指摘 ID  |
| ---------------- | ---------- | ----------------------------------------------------------------- | ------------ |
| 1 要件・目的整合 | 問題なし   | 複合 DD -0.30・p20 週次 JSON 書込は配線済                         | —            |
| 2 アーキテクチャ | 問題なし   | auto_halt 履歴ロードも PLAY 除外済                                | R-009        |
| 3 データ・リーク | 問題なし   | Layer1 純粋契約は TOML 網羅テスト + 3 層ガードで担保              | R-011        |
| 4 ML・最適化     | 問題なし   | integration skip 対症療法は解消                                   | —            |
| 5 API・契約      | 問題なし   | mutation 2 段階・明示的 Depends・preview_hash 検証は整合          | —            |
| 6 Web UI / UX    | 問題なし   | PRO/PLAY メモリキャッシュ分離済                                   | R-010        |
| 7 コード品質     | 問題なし   | テスト mock は mocker へ統一済                                    | —            |
| 8 セキュリティ   | 問題なし   | fail-closed・PLAY/preview サニタイズ・docs 無効化・定数時間比較済 | R-013        |
| 9 運用・可観測性 | 問題なし   | 週次主経路・auto_halt・キャッシュとも PLAY 除外/分離済            | R-009, R-010 |
| 10 ドキュメント  | Nit        | `.env.example` に `VANGUARD_API_DOCS_ENABLED` を追記済            | R-013        |

## 指摘一覧（Minor 追補後ステータス付き）

| ID    | 初回  | 追補後   | 観点 | 場所                        | 追補内容 / 残課題                        | 確認方法                                                                                |
| ----- | ----- | -------- | ---- | --------------------------- | ---------------------------------------- | --------------------------------------------------------------------------------------- |
| R-001 | Major | **解消** | 1,10 | `doctrine_gate1_forward.py` | 複合 DD -0.30 配線                       | `uv run pytest tests/unit/test_doctrine_layer_a_scripts.py -k gate`                     |
| R-002 | Major | **解消** | 1,10 | `mvp_weekly_summary.py` 等  | p20 評価 + 週次 JSON 書込                | `rg "p20_weekly_bets" scripts/mvp_weekly_summary.py`                                    |
| R-003 | Major | **解消** | 8    | `middleware/auth.py`        | fail-closed 503                          | `uv run pytest tests/unit/test_auth_middleware.py -k not_configured`                    |
| R-004 | Major | **解消** | 8    | PLAY パス                   | サニタイズ                               | `uv run pytest tests/unit/services/test_play_session_isolation.py`                      |
| R-005 | Major | **解消** | 5,8  | mutation                    | preview_hash 検証                        | `uv run pytest tests/unit/services/test_portfolio_mutation_preview.py`                  |
| R-006 | Major | **解消** | 5,8  | monitoring / portfolio      | 明示的 Depends                           | `rg "Depends\\(get_current_user\\)" src/vanguard/api/routes/`                           |
| R-007 | Major | **解消** | 7    | テスト                      | 全 InferenceEngine テストを mocker 化    | `uv run pytest tests/unit/test_realtime_inference.py`                                   |
| R-008 | Major | **解消** | 4    | integration                 | skip 条件分離                            | `uv run pytest tests/integration -m integration`                                        |
| R-009 | Minor | **解消** | 2,9  | `auto_halt.py`              | PLAY 行除外                              | `uv run pytest tests/unit/analysis/test_auto_halt.py -k play`                           |
| R-010 | Minor | **解消** | 6,9  | `prediction_service.py`     | キャッシュキー拡張                       | `uv run pytest tests/unit/services/test_prediction_cache_session_mode.py`               |
| R-011 | Minor | **解消** | 3    | `profitability_runner.py`   | Field 説明 + TOML 網羅テスト             | `uv run pytest tests/unit/test_profitability_model_config_layer1_pure.py`               |
| R-012 | Minor | **解消** | 7    | mutation preview            | 動的 adoption_gate テスト                | `uv run pytest tests/unit/services/test_portfolio_mutation_preview.py -k adoption_gate` |
| R-013 | Minor | **解消** | 8    | auth / main                 | docs 無効化 + compare_digest             | `uv run pytest tests/unit/test_internal_auth_api.py`                                    |
| R-014 | Minor | **解消** | 7    | `test_smoke.py`             | assert True を package import 検証に変更 | `uv run pytest tests/unit/test_smoke.py`                                                |
| R-015 | Nit   | **解消** | 10   | 作業ツリー                  | Minor 追補 + 次アクション分をコミット    | `git log -1`                                                                            |

## 仕様 ↔ 実装マトリクス（Minor 追補後）

| 仕様（文書・節）                   | 実装の所在                                                                 | 状態 |
| ---------------------------------- | -------------------------------------------------------------------------- | ---- |
| I1 Layer1 純粋契約（spec §3.1.1）  | `layer1_pure_guard.py` + banned JSON + TOML 網羅テスト                     | 一致 |
| I2 採用ゲート三値 + 複合 DD + p20  | `doctrine_layer_a_config.py`・`adoption_gate_pass()`・`mvp_weekly_summary` | 一致 |
| I3 ガードレールは乗数（spec §3.4） | `auto_halt.py`（PLAY 除外込）                                              | 一致 |
| I5 preview→commit 2 段階           | `validate_preview_hash` + mutation service                                 | 一致 |
| PRO/PLAY vessel 分離（spec §7.3）  | path サニタイズ + キャッシュキー + auto_halt 除外                          | 一致 |

## リスク登録（Top 5・Minor 追補後）

| リスク                          | 影響               | 起きやすさ | 緩和（追補後）                                   |
| ------------------------------- | ------------------ | ---------- | ------------------------------------------------ |
| 本番 secret 未設定で API 503    | 意図的 fail-closed | 中         | `.env` で `VANGUARD_INTERNAL_AUTH_SECRET` を設定 |
| 本番 docs 公開                  | OpenAPI 露出       | 低         | 本番 `VANGUARD_API_DOCS_ENABLED=0`               |
| LightGBM テスト並列タイムアウト | CI フレーク        | 低         | 再実行で通過（1062 passed 確認済）               |

## 判定

- **総合: PASS**
- **Major**: 解消 8 / 部分 0 / 残 0
- **Minor**: 解消 6 / 残 0
- **理由**: 総合レビュー指摘と次アクション 3 件はすべて解消済である。

## 次アクション

- [x] R-007: `test_realtime_inference.py` 残存 `patch` を `mocker` へ移行する
- [x] R-015: Minor 追補分を規約準拠メッセージでコミットする
- [x] 本番 `.env`: `VANGUARD_INTERNAL_AUTH_SECRET` と `VANGUARD_API_DOCS_ENABLED=0` をデプロイ前チェックリストに追加する（`operations-guide.md` §5.0.0.3）

## 推奨検証コマンド

```bash
uv run task quality:backend
uv run pytest tests/unit/analysis/test_auto_halt.py -k play
uv run pytest tests/unit/services/test_prediction_cache_session_mode.py
uv run pytest tests/unit/services/test_portfolio_mutation_preview.py -k adoption_gate
uv run pytest tests/unit/test_profitability_model_config_layer1_pure.py
uv run pytest tests/unit/test_internal_auth_api.py
```

## 更新履歴

| 日付       | 内容                                                                              |
| ---------- | --------------------------------------------------------------------------------- |
| 2026-05-29 | 初版（read-only 総合レビュー）                                                    |
| 2026-05-29 | Major 8 件追補対応後にステータス更新                                              |
| 2026-05-29 | Minor 6 件追補対応後にステータス更新（1062 passed）                               |
| 2026-05-29 | 次アクション 3 件（R-007・R-015・デプロイ前チェックリスト）対応                   |
| 2026-06-02 | 正本パスを `docs/analysis/evidence/` へ移行（`work/review/` はリダイレクト stub） |
