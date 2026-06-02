# Vanguard 総合レビュー結果 — 2026-06-02

## レビュー条件

| 項目           | 内容                                                                                        |
| -------------- | ------------------------------------------------------------------------------------------- |
| スコープ       | リポジトリ全体（`HEAD`）                                                                    |
| Git ref        | `5f39121ea09fef57d816ad24cab391a842a3423e`（作業ツリー clean）                              |
| 深度           | 深掘り                                                                                      |
| モード         | read-only（コード・設定・コミット変更なし）                                                 |
| 検証           | `uv run task quality` — **2026-06-02 実行**（`httpx2` 追加・BetTypeSpec テスト隔離後 PASS） |
| プロンプト正本 | `docs/guide/llm-comprehensive-review-prompts.md` §3                                         |

## A. エグゼクティブサマリー（5 行以内）

- **スコープ**: リポジトリ全体（`HEAD` = `5f39121`、作業ツリー clean）
- **深度**: 深掘り（正本 1–11-S・12-P 複数、観点 4・5・11 の実装入口追跡）
- **Blocker**: **0 件**（I1–I7 の本番経路における明確な違反なし）
- **Major**: **0 件** / **Minor**: **5 件** / **Nit**: **1 件**
- **総合判定**: **`PASS with follow-ups`**（C#25 forward 監視・Layer1 純粋レーン移行・doc 追随が未完了）

前回 [`comprehensive_review_repo_head_20260529.md`](../../docs/analysis/evidence/comprehensive_review_repo_head_20260529.md)（PASS・Major/Minor 0）以降、**C#25 BetTypeSpec NAS 本番 GO**（§6.28）と **2026w22 P0-A shrink** が確定した。性能ゲート・TOML・週次 JSON の整合は取れているが、w23 forward と spec の一部追随遅れが残る。

## B. 観点別サマリー

| 観点              | 重大度最大 | 要約（1 文）                                                                                                 | 代表指摘 ID     |
| ----------------- | ---------- | ------------------------------------------------------------------------------------------------------------ | --------------- |
| 1 要件・目的整合  | Minor      | 北極星・採用ゲート・C#25 GO は backlog/evidence と一致；BetTypeSpec の spec 記述が GO 後も「実装待ち」のまま | R-repo_head-004 |
| 2 アーキテクチャ  | Minor      | 四段論法・PRO/PLAY 分離・`var/` 書込は docker-compose と整合；ライブ推論に auto_halt 未配線                  | R-repo_head-003 |
| 3 データ・リーク  | Minor      | `layer1_pure` 三層ガードは配線済；本番デプロイ Stage1 は市場列を含む既知レーン（spec §2 別枠）               | R-repo_head-001 |
| 4 勝馬予測        | Minor      | c02 本番鎖は `include_odds=true`・推論はアーティファクト信頼；`inference_engine` は I1 再検証なし            | R-repo_head-001 |
| 5 馬券購入戦略    | Minor      | Kelly ⅛・MILP・`preview_hash`・I7（threshold=0）は整合；BetTypeSpec は env ON + 層 B PASS 根拠               | R-repo_head-003 |
| 6 API・契約       | 問題なし   | OpenAPI 型・PRO/PLAY 分離・410 廃止・mutation 422 は tests/API と一致                                        | —               |
| 7 Web UI / UX     | 問題なし   | `/pro`/`/play` vessel・mutation preview→commit・`preview_hash` 必須は `v2-portfolio-settings.tsx` で実装     | —               |
| 8 コード品質      | 問題なし   | structlog・型ヒント・`@override` 規約に概ね準拠；`print()` / SQL f-string 連結は未検出                       | —               |
| 9 セキュリティ    | 問題なし   | Dev API は `dev_ui_enabled` + ヘッダー二重ゲート；認証・PLAY パスサニタイズは 2026-05-29 追補済              | —               |
| 10 運用・可観測性 | Minor      | 2026w22 shrink 証跡は `mvp_weekly/2026w22.json` と一致；w23 は DB 未到達で placeholder                       | —               |
| 11 性能評価       | 問題なし   | PERF-1〜8 は既存 evidence/artifact で PASS；C25 forward は w23 待ちで運用フォロー                            | —               |
| 12 ドキュメント   | Minor      | §6.28・evidence は最新；`system-design.md` L168 の BetTypeSpec 記述が未同期                                  | R-repo_head-004 |

## C. 指摘一覧（Blocker → Major → Minor → Nit）

| ID              | 重大度 | 観点   | 場所（path:line または spec §）                                     | 問題                                                                                                                                                                              | 推奨対応                                                                                                  | 確認方法                                                               |
| --------------- | ------ | ------ | ------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------- |
| R-repo_head-001 | Minor  | 3, 4   | `artifacts/models/stage1_feature_columns.json:50-53` · c02 TOML L30 | デプロイ済み Stage1 に `log_odds`/`implied_prob` 等の市場列が含まれる（`layer1-decision-layer-spec.md` §2 は「別枠」と明記済みだが、主軸 `layer1_pure` レーンとのギャップが残る） | 新規 WF は `layer1_pure=true` 既定化を検討；本番鎖の移行計画を backlog に明示                             | `uv run pytest -k layer1_pure` · banned JSON と feature columns の突合 |
| R-repo_head-002 | Minor  | 3, 4   | `profitability_runner.py` · `ModelConfig.layer1_pure` 既定 False    | `layer1_pure` 省略 + `include_odds=true` の新規 TOML で I1 ガードが効かない footgun                                                                                               | TOML テンプレート/doc に `layer1_pure=true` を必須化するか、walk-forward 入口で warn                      | 新規 TOML 生成スクリプトの grep                                        |
| R-repo_head-003 | Minor  | 5, 10  | `prediction_service.py`（auto_halt 未参照）                         | auto_halt は週次 `run_weekly_pipeline.py` のみ配線；ライブ PRO 推論では staking halt 乗数が適用されない                                                                           | 意図的なら operations-guide に明記；意図でなければ live 経路へ `resolve_staking_mode_with_auto_halt` 配線 | `rg auto_halt src/vanguard/services/`                                  |
| R-repo_head-004 | Minor  | 1, 12  | `docs/spec/system-design.md:168`                                    | C#25 GO（2026-06-02）後も BetTypeSpec を「**実装待ち**」と記載                                                                                                                    | `docs-sync.md` T3-5 に従い §10.8.2 参照へ更新                                                             | `uv run task docs:lint`                                                |
| R-repo_head-005 | Minor  | 10, 11 | C25-GO-2 · `p0a_w23_prep_20260602.md`                               | BetTypeSpec NAS 本番 ON 済みだが w23 forward 監視（bets CSV 目視）は DB 未到達で未実施                                                                                            | w23 到達後 P0-A → `mvp_weekly/2026w23.json` → C25-GO-2 チェックリスト                                     | backlog P0-B.2 表                                                      |
| R-repo_head-006 | Nit    | 8      | `config.py:290-293`                                                 | `tactic_profile_v2` 既定 `True` は I6 字面では例外だが Gate 2 条件付き GO（2026-05-30 OOF）後の意図的 ON                                                                          | config docstring に Gate 2 evidence リンクを追記                                                          | `tactic_preset_redesign_oof_20260530.md` 参照                          |

## D. 仕様 ↔ 実装マトリクス（I1–I7 関連）

| 仕様（文書・節）                     | 実装の所在                                                                        | 状態                                                                           |
| ------------------------------------ | --------------------------------------------------------------------------------- | ------------------------------------------------------------------------------ |
| **I1** Layer1 純粋契約               | `layer1_pure_guard.py` · `model.py` L1741+ · `features.py` L611+                  | **部分** — ガード経路は一致；本番 `artifacts/models` は c02 別枠（市場列あり） |
| **I2** 採用ゲート三値                | `doctrine_gate1_forward.adoption_gate_pass` · `doctrine_layer_a_config.py` L24–28 | **一致**                                                                       |
| **I3** ガードレール乗数のみ          | `auto_halt.py` L230–238（`staking_mode=halt`）                                    | **部分** — 週次のみ；ライブ未配線                                              |
| **I4** 比喩定数禁止                  | `DOCTRINE_BOUNDS` 等名前付き定数                                                  | **一致**（grep 範囲）                                                          |
| **I5** preview_hash 二段階           | `portfolio_mutation_service.py` L283–448                                          | **一致**                                                                       |
| **I6** 新機能 `*_enabled=False` 既定 | `config.py`（`bet_type_spec=False` 等）                                           | **部分** — `tactic_profile_v2=True` は Gate 2 後の意図的例外                   |
| **I7** 本番 threshold=0              | `budget_profile_5000_180000.toml`（キーなし）                                     | **一致**                                                                       |
| Decision Shadow §8.6                 | `portfolio_prod_decision_overlay.toml`（未マージ）                                | **一致**                                                                       |
| C#25 BetTypeSpec env ON              | `VANGUARD_BET_TYPE_SPEC=1` · `bet_type_spec.py`                                   | **一致**（TOML 非変更・env 制御）                                              |
| PRO/PLAY 統計分離                    | `auto_halt.py` L211–214 · `prediction_service` cache key                          | **一致**                                                                       |

## E. リスク登録（Top 5）

| リスク                                     | 影響                                         | 起きやすさ           | 緩和                                        |
| ------------------------------------------ | -------------------------------------------- | -------------------- | ------------------------------------------- |
| 本番 Stage1 が市場列学習のまま運用継続     | Meta/Portfolio 解釈の混線・I1 主軸レーン未達 | 中（移行計画未固定） | `layer1_pure` 鎖への段階切替・evidence 固定 |
| C#25 forward 未監視のまま BetTypeSpec 稼働 | 本番挙動と層 B 乖離に気付く遅れ              | 中（w23 DB 待ち）    | C25-GO-2 チェックリスト・週次 CSV 目視      |
| ライブ推論で auto_halt 未適用              | 週次 shrink 判定と当日 staking の不整合      | 低〜中               | 設計意図の doc 化または live 配線           |
| `layer1_pure` 省略 WF の誤実行             | 新モデルが市場列混入で学習                   | 低（人的ミス）       | TOML テンプレート・CI 警告                  |
| spec 追随遅れ（BetTypeSpec 等）            | レビュー/合議の判断基準が古い                | 中                   | `docs-sync.md` T3-5 同期                    |

## F. 総合判定と次アクション

- **判定**: **`PASS with follow-ups`**
- **根拠**: Blocker/Major 0。I2 採用ゲート実装・I7 本番 threshold=0・C#25 層 B PASS→GO の evidence 鎖は整合。Minor は移行負債・運用フォロー・doc 追随に限定。
- **§3.9 H 連動**: 性能総合 **PASS**（w23 forward は運用フォローとして R-repo_head-005 に分離）
- **マージ意見**（HEAD 全体）: **`Comment`**

**人間がやること**（優先度順）

- [ ] w23 DB 到達後 `WEEK_LABEL=2026w23 TEST_END=2026-06-07 bash scripts/ops/p0a_w21_full_chain.sh` を実行
- [ ] C25-GO-2: `artifacts/monitoring/mvp_weekly/2026w23.json` + bets CSV で BetTypeSpec forward 目視
- [x] `system-design.md` L168 の BetTypeSpec 記述を C#25 GO 状態へ同期 — **2026-06-02 確認済**（実装済・Prod GO）
- [x] Layer1 純粋レーン移行計画を backlog に追記 — **`execution-backlog` L1-0〜L1-3**（2026-06-02）
- [x] ライブ auto_halt — **意図的ライブ非配線**を `operations-guide` §4.2.2 に明記（2026-06-02）
- [x] `uv run task quality` をローカル実行 — **2026-06-02 PASS**（`httpx2` · テスト隔離）
- [ ] 別ホスト本番で `artifacts/models` 同期 — **WSL SSH 不可** · 手順 [`p0a_w22_nas_models_sync_attempt_20260602.md`](./p0a_w22_nas_models_sync_attempt_20260602.md)

## G. 推奨検証コマンド

**2026-06-02 follow-up バッチで実行済**（w23 到達待ち項目を除く）:

```bash
# 品質ゲート（全体）
uv run task quality

# Backend のみ（Python 変更なしでも HEAD 確認用）
uv run task quality:backend

# I1 / 採用ゲート関連
uv run pytest -k "layer1_pure or adoption_gate" -q

# PLAY 分離
uv run pytest tests/unit/test_play_sessions_api.py tests/unit/test_weekly_scripts.py -q

# PRO mutation
uv run pytest -k preview_hash -q

# Docs（R-repo_head-004 修正後）
uv run task docs:lint && uv run task docs:format:check

# Frontend build（CI 相当）
uv run task web:build

# API schema 同期（API 変更時）
uv run task api:export-openapi
```

## H. 性能評価サマリー

### PERF-1〜8

| ID     | 判定     | 根拠（要約）                                                                                                                               |
| ------ | -------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| PERF-1 | **PASS** | `adoption_gate_pass` = roi≥1.00, DD≥-0.20（複合 -0.30）, n_bets≥150 — `doctrine_layer_a_config.py` と `methodology-and-metrics.md` §3 一致 |
| PERF-2 | **PASS** | 本番 `budget_profile_5000_180000.toml` / `best_portfolio_config.toml` 非変更；BetTypeSpec は env のみ — C#25 evidence と一致               |
| PERF-3 | **PASS** | w22 Run ID・層 B コマンドは `p0a_w22_prep_20260601.md` / `doctrine_integration_bet_type_spec_layer_b_option_c_20260602.md` に記載          |
| PERF-4 | **PASS** | 2026w22: §6.26 · evidence · `2026w22.json` で n_bets=2, roi=0.0, max_drawdown≈-0.001 一致                                                  |
| PERF-5 | **PASS** | 層 B は w10–w13 の 4 週；層 B+ は「Gate 非カウント」と明記                                                                                 |
| PERF-6 | **PASS** | 層 B+ / dry-run が §6 正式 Gate としてカウントされていない                                                                                 |
| PERF-7 | **PASS** | 本番 TOML に `decision_score_threshold` なし（≡ 0）；overlay 0.05 は未反映                                                                 |
| PERF-8 | **PASS** | backlog w22 完走 · `2026w22.json` 存在；w23 は placeholder（DB 0 行）                                                                      |

### 数値表

| 対象                                        | roi_proxy_corrected      | max_drawdown | n_bets     | 採用ゲート                                   | 根拠                                                              |
| ------------------------------------------- | ------------------------ | ------------ | ---------- | -------------------------------------------- | ----------------------------------------------------------------- |
| P0-A **2026w22**（週次運用）                | 0.0                      | ≈ -0.001     | 2          | **FAIL**（shrink 運用・I2 未達は想定内）     | `artifacts/monitoring/mvp_weekly/2026w22.json` · §6.26            |
| BetTypeSpec **層 B 案 C**（w10–w13 pooled） | 0.776（+0.3% vs OFF）    | mean -0.271  | total 同一 | **PASS**（4/4 週）                           | `doctrine_integration_bet_type_spec_layer_b_option_c_20260602.md` |
| **C#25 Prod GO**（NAS env）                 | —                        | —            | —          | 層 B PASS → **GO 可決** / forward **未検証** | §6.28 · `doctrine_integration_bet_type_spec_prod_go_20260602.md`  |
| 層 B+ w22 Shadow（P1 差分）                 | prod 0.0 vs shadow 0.551 | —            | 2 vs 47    | **非カウント**                               | `doctrine_integration_layer_b_plus_w22_shadow_prep_20260602.md`   |

- **性能総合**: **`PASS`**
- **再現ギャップ**（許可時のみ）:
  1. `WEEK_LABEL=2026w23 TEST_END=2026-06-07 bash scripts/ops/p0a_w21_full_chain.sh`
  2. `bash scripts/run_doctrine_layer_a_weekly.sh 2026w23`（`w1_ready=true` 後）
  3. C25-GO-2 forward 目視（`mvp_weekly/2026w23.json`）
  4. `uv run task analysis:bet-type-spec-layer-b -- --budget-neutral`（WSL 再現）
  5. `uv run pytest -k adoption_gate -q`

## 補足（深掘り所見）

**観点 4（予測）と 5（戦略）の分離**: Meta 出力 → Portfolio 入力の依存は D 表および H 表で分離した。BetTypeSpec は戦略側（券種 cap / 相対掛け金）のみ本番 ON であり、Stage1 学習列とは無関係である。

**2026-05-29 レビューからの差分**: R-001〜R-008 は解消済み。今回新規は Layer1 デュアルレーン（R-repo_head-001/002）、live auto_halt（R-repo_head-003）、doc 追随（R-repo_head-004）、C25 forward 待ち（R-repo_head-005）である。

## 判定

- **総合**: PASS with follow-ups
- **Phase GO**: N/A（全体レビュー）
- **次 Phase / マージ**: Comment — follow-up 5 件を backlog へ
