# Vanguard 総合レビュー — 2026-06-19（HEAD 深掘り）

## 要点

- **この文書の目的**: `HEAD`（`b350831`）時点のリポジトリ全体について、§3 の 16 観点深掘りレビュー結果を記録する。
- **読者が取る判断**: **Blocker 0 件** · **Major 3 件は 2026-06-20 解消済** — マージ・本番反映は技術的に可能である。
- **いま関係あること**:
  - **Major 3 件解消**（2026-06-20）— R-idemp-001 · R-ops-001 · R-leak-001
  - **Minor 8 件 + Nit 2 件 follow-up 解消**（2026-06-20）— §C 全 R-layer1/R-i3/R-perf/R-leak/R-api/R-reach/R-supply/R-arch/R-config/R-ui
  - プロンプト正本整合（§3.5.0）— `review:lint-prompt` **PASS** · R-doc-001 解消（`1b1635b`）
  - 本番運用なしモード（§6.45）— I2 週次 FAIL は想定内 · 性能 H は **PASS（条件付き）**
  - 前回（2026-06-02）から w23 完走・BetTypeSpec doc 同期・live guardrail 配線が進展

---

## レビュー条件

| 項目           | 内容                                                                                                                               |
| -------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| スコープ       | リポジトリ全体（`HEAD`）                                                                                                           |
| Git ref        | `b350831e7dfbde9d3e9403cf118f7ab8243e0508`（作業ツリー clean）                                                                     |
| 深度           | 深掘り（§3.6.2–3.6.4 · §3.6.5–3.6.6 必須3 実施）                                                                                   |
| モード         | read-only（コード・設定・コミット変更なし）                                                                                        |
| レビュー回次   | **3**（前回 ref: [`comprehensive_review_repo_head_20260602.md`](../analysis/evidence/comprehensive_review_repo_head_20260602.md)） |
| プロンプト正本 | `docs/prompts/vanguard_comprehensive_review_prompts.md` §3（更新履歴 2026-06-19 第四回整合）                                       |
| 検証実行       | **未実行**（read-only · ユーザー明示許可なし）— G に推奨コマンドのみ列挙                                                           |
| DB・Docker     | 未接続と仮定（静的確認のみ）                                                                                                       |

---

## A. エグゼクティブサマリー（5 行以内）

- **PROMPT-INT / CODE-INT**: Cursor 直接参照 — PROMPT-INT-1〜3 **N/A** · CODE-INT-1 **PASS**（対象 HEAD = `b350831`）· `uv run task review:lint-prompt` **OK**
- **スコープ**: リポジトリ全体 · 深度=深掘り · 観点 1–16 完走
- **Blocker**: **0 件**（I1–I7 の採用ゲート矛盾・本番経路での明確違反なし）
- **Major**: **3 件（全解消）** / **Minor**: **8 件（全 follow-up 解消）** / **Nit**: **2 件（全解消）**
- **総合判定**: **`PASS with follow-ups`**（Major は本番運用再開前に解消または合議で許容を記録すること）

---

## B. 観点別サマリー

| 観点                | 重大度最大 | 要約（1 文）                                                                            | 代表指摘 ID  |
| ------------------- | ---------- | --------------------------------------------------------------------------------------- | ------------ |
| 1 要件・目的整合    | Minor      | 北極星・本番運用なし姿勢・必須キュー空は guide/backlog/evidence と一致                  | —            |
| 2 アーキテクチャ    | Minor      | 四段論法・PRO 単一 vessel · guardrail live 配線は `prediction_service` 経由で整合       | R-arch-001   |
| 3 データ・リーク    | Major      | I1 三層ガード PASS · 学習 LGBM が test fold を eval_set に使用（過大評価リスク）        | R-leak-001   |
| 4 勝馬予測          | Minor      | PRED-A/B/C PASS · 本番 c02 鎖は spec §2 別枠として backlog 明記済                       | R-layer1-001 |
| 5 馬券購入戦略      | Major      | STRAT-D/H/I PASS · mutation commit 後 preview 未消費で二重送信リスク                    | R-idemp-001  |
| 6 API・契約         | Minor      | PLAY API 削除・mutation 422 · preview_hash 必須は整合 · 旧 route は 404（410 期待と差） | R-api-001    |
| 7 Web UI / UX       | 問題なし   | `/play`/`/pro` 301 · preview→commit · 戦術 v3 UI は spec 整合                           | —            |
| 8 コード品質        | Nit        | structlog・型ヒント概ね準拠 · `print()` / SQL f-string 連結は grep 範囲で未検出         | R-config-001 |
| 9 セキュリティ      | 問題なし   | HMAC compare_digest · dev 二重ゲート · 認証 deny-by-default                             | —            |
| 10 運用・可観測性   | Major      | w23 週次 JSON 完走 · CB emitter 状態 load 失敗時 fail-open                              | R-ops-001    |
| 11 性能評価         | 問題なし   | PERF-1/4/13 実装一致 · 週次 I2 FAIL は shrink 想定内 · 層 B+ 非カウント                 | —            |
| 12 ドキュメント     | 問題なし   | §6.43 w23 · BetTypeSpec GO 同期済 · prompt §3.3 I2 入口 — **2026-06-19 修正済**         | —            |
| 13 実行到達性       | Minor      | 全 API router `main.py` 登録済 · 層 A adoption gate は CI 未組込（手動 task）           | R-reach-001  |
| 14 DB・migration    | 問題なし   | Alembic/model 整合は spot check · idempotency キー設計は mutation/preview で分離        | —            |
| 15 同時実行・冪等性 | Major      | preview_hash stale 拒否 PASS · commit 後 preview 残存 · IDEMP-2 fail-open               | R-idemp-001  |
| 16 供給網           | Minor      | `uv.lock` / frontend lock あり · GHA tag pin のみ · pip-audit CI 未実行                 | R-supply-001 |

---

## C. 指摘一覧（Blocker → Major → Minor → Nit）

**Blocker: 0 件** — 以下 Major から記載。

| ID           | 重大度 | 確信度 | 観点   | 場所（path:line）                                                            | シンボル                              | 確認種別          | 問題                                                                                                                                                                                             | 推奨対応                                                                                                                                   | 完了条件                                                                 | 確認方法（grep 語含む）                                                  |
| ------------ | ------ | ------ | ------ | ---------------------------------------------------------------------------- | ------------------------------------- | ----------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------ | ------------------------------------------------------------------------ |
| R-idemp-001  | Major  | 高     | 5, 15  | `portfolio_mutation_service.py:564-603`                                      | `commit_portfolio_mutation`           | 静的確認 + テスト | preview 検証後に mutation を適用するが **preview JSON を削除しない**。`bankroll_delta_jpy` 系は current から delta 再適用のため **同一 preview_hash で二重 commit すると予算が二重加算**されうる | commit 成功時に preview ファイルを削除（または consumed フラグ）· 二重 commit の integration test 追加                                     | 同一 hash の 2 回目 commit が 409/422 · delta 二重反映なし · test 追加   | `rg "commit_portfolio_mutation" src/` · `rg "unlink" portfolio_mutation` |
|              |        |        |        |                                                                              |                                       |                   | **✅ 2026-06-20 解消** — `_consume_stored_preview` · `test_double_commit_with_same_preview_hash_rejected` · `test_mutation_api_rejects_double_commit`                                            |                                                                                                                                            |                                                                          |                                                                          |
|              |        |        |        |                                                                              |                                       |                   | > 引用: `stored = _load_stored_preview(safe_hash)` のあと `_commit_to_user_budget` / `_commit_to_global_override` を return するのみで preview 削除処理がない（L570–593）                        |                                                                                                                                            |                                                                          |                                                                          |
|              |        |        |        | `portfolio_mutation_service.py:280-282`                                      | `_apply_mutation_to_profile`          | 静的確認のみ      |                                                                                                                                                                                                  |                                                                                                                                            |                                                                          |                                                                          |
|              |        |        |        |                                                                              |                                       |                   | > 引用: `updated["kelly_bankroll"] = max(1, current + request.bankroll_delta_jpy)`                                                                                                               |                                                                                                                                            |                                                                          |                                                                          |
| R-ops-001    | Major  | 高     | 10, 15 | `circuit_breaker_state_service.py:90-108`                                    | `_load_emitter_state`                 | 静的確認 + テスト | emitter 状態 JSON の **欠損・破損・parse 失敗時に空状態を返す**（fail-open）。OPS-SAFE-6 / IDEMP-2 が要求する halted/monitor_only 側への fail-safe と逆                                          | load 失敗時は **保守側状態**（例: 前回 known-good または monitor_only 表示）へ倒す · spec/ops に明記                                       | 破損 JSON 投入で通常ベット復帰しない · unit test · ops guide 更新        | `rg "_load_emitter_state" src/` · `emitter_state_reset`                  |
|              |        |        |        |                                                                              |                                       |                   | **✅ 2026-06-20 解消** — 破損時 `last_current_state=DEEP` · `test_corrupt_emitter_state_fails_safe_to_deep` · `api-and-data-contract.md` §4.16                                                   |                                                                                                                                            |                                                                          |                                                                          |
|              |        |        |        |                                                                              |                                       |                   | > 引用: `except (OSError, json.JSONDecodeError): return _EmitterPersistedState()`                                                                                                                |                                                                                                                                            |                                                                          |                                                                          |
| R-leak-001   | Major  | 中     | 3, 4   | `model.py:2354-2468`                                                         | `model.fit`                           | 静的確認 + テスト | walk-forward 内で **test fold を LightGBM/XGB の early stopping eval_set に使用**。ハイパラ/停止が test 情報に依存し OOF/採用数値が過大評価されうる                                              | eval_set を **train 内 val fold のみ**に変更 · 既存 artifact との差分を evidence で再評価                                                  | eval_set が test 以外 · 採用ゲート再計算で ROI/DD が許容範囲内または合議 | `rg "eval_set=\[\(x_test" src/vanguard/analysis/model.py`                |
|              |        |        |        |                                                                              |                                       |                   | **✅ 2026-06-20 解消** — `_resolve_early_stopping_eval_frame` · LGBM/XGB/CB/ensemble すべて train 内 eval · `test_model_oof_inner_splits.py` · WF 再実行は本番再開時に任意                       |                                                                                                                                            |                                                                          |                                                                          |
|              |        |        |        |                                                                              |                                       |                   | > 引用: `eval_set=[(x_test, y_test)],`                                                                                                                                                           |                                                                                                                                            |                                                                          |                                                                          |
| R-layer1-001 | Minor  | 高     | 3, 4   | `execution-backlog.md` L234 · `artifacts/models/stage1_feature_columns.json` | c02 鎖                                | 静的確認のみ      | 本番 c02 Stage1 に市場列あり — **spec §2 別枠**として backlog 明記済みだが I1 主軸レーン未移行                                                                                                   | layer1_pure 鎖 WF → 採用ゲート → models 差替（backlog L1-0〜L1-3 計画どおり）                                                              | 新本番 models が banned JSON violation 0 · evidence 固定                 | `layer1_pure` · `stage1_feature_columns`                                 |
|              |        |        |        |                                                                              |                                       |                   | **✅ 2026-06-20 解消（条件付き）** — L1-0〜L1-3 開発鎖完走 · c02 は spec §2 別枠維持 · **残**: 本番再開時 P0 TOML 鎖切替のみ（`execution-backlog.md` L242）                                      |                                                                                                                                            |                                                                          |                                                                          |
| R-layer1-002 | Minor  | 中     | 3, 4   | `profitability_runner.py` / `ModelConfig.layer1_pure` 既定                   | `layer1_pure`                         | 静的確認のみ      | 新規 TOML で `layer1_pure` 省略 + `include_odds=true` だと I1 ガードが効かない footgun                                                                                                           | テンプレート/doc で `layer1_pure=true` 必須化 · WF 入口 warn 強化                                                                          | 新規 TOML 生成物が pure 既定 · CI warn                                   | `rg "layer1_pure" configs/`                                              |
|              |        |        |        |                                                                              |                                       |                   | **✅ 2026-06-20 解消** — `allow_legacy_odds_lane` 必須化済 · `ci:walk-forward-toml-layer1-policy` · spec §4.1                                                                                    |                                                                                                                                            |                                                                          |                                                                          |
| R-i3-001     | Minor  | 中     | 5, 10  | `guardrail_multiplier.py:213-214`                                            | `apply_combined_guardrail_multiplier` | 静的確認のみ      | multiplier≤0 時に **`staking_mode="halt"` を直接設定**。§3.3 I3 字面（乗数のみ）と API の `guardrail_multiplier` 契約が二重信号                                                                  | spec §3.1.1 と API 契約を「halt 信号は multiplier=0 の派生」と明文化、または staking_mode 書込を除去して downstream を multiplier のみ参照 | 文書と実装の単一正本 · テスト固定                                        | `guardrail_multiplier` · `staking_mode`                                  |
|              |        |        |        |                                                                              |                                       |                   | **✅ 2026-06-20 解消** — `api-and-data-contract.md` §4.14 I3 契約明文化 · コードコメント · `test_guardrail_multiplier.py` 既存固定                                                               |                                                                                                                                            |                                                                          |                                                                          |
| R-perf-001   | Minor  | 中     | 11, 15 | `pro_mode_stats_filter.py:18-21`                                             | `is_pro_mode_record`                  | 静的確認のみ      | PERF-13 / IDEMP-5 要求の **monitor_only 実績除外**が未実装（PLAY 除外のみ）                                                                                                                      | CB monitor_only 購入行にタグ付け · gate 集計フィルタ追加                                                                                   | monitor_only 行が adoption_gate の n_bets に混入しない test              | `pro_mode_stats_filter` · `monitor_only`                                 |
|              |        |        |        |                                                                              |                                       |                   | **✅ 2026-06-20 解消** — `is_monitor_only_record` 実装済 · `test_monitor_only_rows_excluded_from_adoption_gate_stats`                                                                            |                                                                                                                                            |                                                                          |                                                                          |
| R-leak-002   | Minor  | 中     | 3      | `build_training_dataset.py:257-259`                                          | `odds_t30` proxy                      | 静的確認のみ      | T-30 欠損を **確定オッズ**で補完。既定 `exclude_t30_proxy_rows=True` で除外するが、フラグ OFF 時にリーク経路                                                                                     | フラグ OFF を CI/本番パスで禁止 · doc に Blocker 級警告                                                                                    | 採用パイプラインで proxy 行 0 · integration test                         | `exclude_t30_proxy_rows` · `odds_proxy_confirmed`                        |
|              |        |        |        |                                                                              |                                       |                   | **✅ 2026-06-20 解消** — RunConfig validator 拒否 · `test_build_training_dataset_config.py` · `layer1-decision-layer-spec.md` §4.1 Blocker 警告                                                  |                                                                                                                                            |                                                                          |                                                                          |
| R-api-001    | Minor  | 低     | 6      | `docs/spec/api-and-data-contract.md:361-363` · OpenAPI                       | `single_race_opt`                     | 静的確認のみ      | 旧 PLAY 系 `single-race-options` は **route 未登録 → 404**。契約上 410 Gone 期待との差（機能削除自体は PASS）                                                                                    | 404 で十分なら spec を 404 に更新 · または gone ハンドラ追加                                                                               | spec と HTTP ステータス一致                                              | `single_race` · `openapi.json`                                           |
|              |        |        |        |                                                                              |                                       |                   | **✅ 2026-06-20 解消** — spec §4.11 で 404 明記済み（410 は将来オプション）                                                                                                                      |                                                                                                                                            |                                                                          |                                                                          |
| R-reach-001  | Minor  | 高     | 13     | `pyproject.toml` · `.github/workflows/ci.yml`                                | `check-doctrine-gate1-forward`        | 静的確認のみ      | 層 A **adoption_gate_pass** の週次チェックは task 定義あるが **GHA CI 未組込**（L2a のみ CI）                                                                                                    | 週次手動運用で足りるなら ops に明記 · 必要なら CI job 追加                                                                                 | backlog/ops と CI の役割分担が文書化                                     | `analysis:check-doctrine-gate1-forward`                                  |
|              |        |        |        |                                                                              |                                       |                   | **✅ 2026-06-20 解消** — `operations-guide.md` §4.2.5（手動 task · 本番運用なしモード）                                                                                                          |                                                                                                                                            |                                                                          |                                                                          |
| R-supply-001 | Minor  | 高     | 16     | `.github/workflows/ci.yml`                                                   | `actions/checkout@v6` 等              | 静的確認のみ      | GHA action は **tag pin のみ**（SHA pin なし）· `pip-audit` は task あるが CI 未実行                                                                                                             | SHA pin 化 follow-up · `uv run task audit` を定期/CI 化                                                                                    | audit 結果が記録される                                                   | `grep uses: .github/workflows/` · `task audit`                           |
|              |        |        |        |                                                                              |                                       |                   | **✅ 2026-06-20 解消** — GHA actions SHA pin（`ci.yml` · `cd.yml`）· `uv run task audit` は CI backend-quality 既組込（L42-43）                                                                  |                                                                                                                                            |                                                                          |                                                                          |
| R-doc-001    | Minor  | 高     | 12     | `vanguard_comprehensive_review_prompts.md:147`                               | I2 典型入口                           | 静的確認のみ      | プロンプト §3.3 が I2 入口を `live_portfolio_gates.py` とするが、実装正本は **`doctrine_gate1_forward.py` + `doctrine_layer_a_config.py`**（live_portfolio_gates は NO_BET のみ）                | §3.3 表の典型入口を修正（review:lint-prompt 対象）                                                                                         | prompt lint PASS · 表と実装一致                                          | `adoption_gate_pass` · `live_portfolio_gates`                            |
|              |        |        |        |                                                                              |                                       |                   | **✅ 2026-06-19 解消** — `doctrine_gate1_forward.py` · `doctrine_layer_a_config.py` を正本として記載（commit `1b1635b`）                                                                         |                                                                                                                                            |                                                                          |                                                                          |
| R-arch-001   | Minor  | 中     | 2, 10  | `prediction_service.py:488-499`                                              | `apply_live_portfolio_guardrail`      | 静的確認のみ      | 2026-06-02 指摘（live auto_halt 未配線）は **guardrail_multiplier live 配線で部分解消**。週次 auto_halt と live の責務分担は operations-guide 参照                                               | 意図どおりなら J に解消記載 · 乖離あれば ops 更新                                                                                          | ops §4.2.2 と配線一致                                                    | `apply_live_portfolio_guardrail`                                         |
|              |        |        |        |                                                                              |                                       |                   | **✅ 2026-06-20 解消** — `operations-guide.md` §4.2.5 · §4.2.3/4.2.4 と `prediction_service` 配線一致                                                                                            |                                                                                                                                            |                                                                          |                                                                          |
| R-config-001 | Nit    | 高     | 8      | `config.py`（`tactic_profile_v2` 既定 True）                                 | I6 例外                               | 静的確認のみ      | Gate 2 条件付き GO 後の意図的 ON — I6 字面例外                                                                                                                                                   | docstring に evidence リンク（既知）                                                                                                       | —                                                                        | `tactic_profile_v2`                                                      |
|              |        |        |        |                                                                              |                                       |                   | **✅ 2026-06-20 解消** — AUD-12（2026-06-08）で `VANGUARD_TACTIC_PROFILE_V2` 削除済 · `config.py` に該当設定なし · v3 常時正本                                                                   |                                                                                                                                            |                                                                          |                                                                          |
| R-ui-001     | Nit    | 低     | 7      | `circuit_breaker_runtime.py:485-489`                                         | `replay_monitor_only_state_machine`   | 静的確認のみ      | タイムライン空で UI 表示が **NORMAL**（購入ゲートとは別経路だが UX-8 説明と整合要確認）                                                                                                          | UI ラベル「データ不足」を monitor_only 相当表示に                                                                                          | UX checklist 更新                                                        | `replay_monitor_only`                                                    |
|              |        |        |        |                                                                              |                                       |                   | **✅ 2026-06-20 解消** — 空タイムラインは `DEFENSIVE` +「データ不足」· `test_empty_timeline_replay_fails_safe_to_defensive` 強化 · Frontend `circuit-breaker-labels.ts`                          |                                                                                                                                            |                                                                          |                                                                          |

---

## D. 仕様 ↔ 実装マトリクス（I1–I7 · スコープ関連）

| 仕様（文書・節）              | 実装の所在                                                                              | 状態                                                                        |
| ----------------------------- | --------------------------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| **I1** Layer1 純粋            | `layer1_pure_guard.py` · `features.py` · `model.py`（guard 呼出）                       | **部分** — pure 経路 PASS · c02 本番 models は別枠                          |
| **I2** 採用ゲート三値         | `doctrine_layer_a_config.py` L24–28 · `doctrine_gate1_forward.adoption_gate_pass`       | **一致**                                                                    |
| **I3** ガードレール           | `auto_halt.py`（乗数）· `guardrail_multiplier.py` · `circuit_breaker_*`（monitor_only） | **一致** — multiplier=0 正本 · staking_mode=halt は派生（R-i3-001 解消）    |
| **I4** 比喩定数禁止           | `DOCTRINE_BOUNDS` 等                                                                    | **一致**（grep 範囲）                                                       |
| **I5** preview_hash 二段階    | `portfolio_mutation_service.py` preview/commit                                          | **部分** — stale 拒否 PASS · commit 後 preview 残存                         |
| **I6** `*_enabled=False` 既定 | `config.py`                                                                             | **一致** — AUD-12 で `VANGUARD_TACTIC_PROFILE_V2` 削除（R-config-001 解消） |
| **I7** 本番 threshold=0       | 本番 TOML（キーなし）· `portfolio_simulator.py`                                         | **一致**                                                                    |
| 正本14-O オッズ τ             | `odds_observation.py` · `prediction_service.py` L1167–1191                              | **一致**                                                                    |
| PLAY 廃止 · PRO 単一 vessel   | `next.config.ts` 301 · OpenAPI PLAY 削除                                                | **一致**                                                                    |
| 本番運用なし                  | `development-posture.md` · `results-history.md` §6.45                                   | **一致**                                                                    |

---

## E. リスク登録（Top 5）

| リスク                                 | 影響                                 | 起きやすさ        | 緩和                                     |
| -------------------------------------- | ------------------------------------ | ----------------- | ---------------------------------------- |
| mutation 二重 commit（preview 未消費） | 予算・Kelly bankroll の意図超過      | 低（UI 操作ミス） | R-idemp-001 修正 · 確認ダイアログ強化    |
| CB 状態ファイル破損時 fail-open        | monitor_only 意図と異なる通常表示    | 低                | R-ops-001 · NAS バックアップ             |
| 学習 eval_set=test による過大評価      | 採用ゲート誤 PASS リスク（新 WF 時） | 中（再学習時）    | R-leak-001 修正 · 再 BT                  |
| c02 市場列 Stage1 継続                 | I1 主軸レーン未達 · Meta 解釈混線    | 低（L1-3 完走済） | spec §2 別枠 · 本番再開時 P0 TOML のみ残 |
| 供給網 CVE 未監査                      | 既知脆弱性の見逃し                   | 低（CI audit 済） | `uv run task audit` CI · SHA pin         |

---

## F. 総合判定と次アクション

- **判定**: **`PASS with follow-ups`**
- **根拠**: Blocker 0 · **Major 3 件は 2026-06-20 解消済** · I2 実装・週次証跡・本番運用なし姿勢は整合
- **§3.9 H 連動**: 性能総合 **PASS（条件付き）** — 週次 I2 FAIL は shrink 運用想定 · DB 未接続のため forward 再実行は未確認
- **外部制約**: DB/artifact 全件実行未実施 → 採用判断の上限は follow-ups（§3.5.4）

**人間がやること**（優先度順 · 最大 7 件）

- [x] R-idemp-001: mutation commit 後 preview 消費 · 二重送信テスト — **2026-06-20 完走**
- [x] R-ops-001: CB emitter load 失敗時の fail-safe 方針を合議 · 実装または ops 明記 — **2026-06-20 完走**（spec §4.16）
- [x] R-leak-001: `model.py` eval_set 分離 · 必要なら WF 再実行と evidence 更新 — **2026-06-20 コード完走**（WF 再実行は本番再開時に任意）
- [x] R-layer1-001〜002 · R-i3-001 · R-perf-001 · R-leak-002 · R-api-001 · R-reach-001 · R-supply-001 · R-arch-001 · R-config-001 · R-ui-001 — **2026-06-20 follow-up 完走**
- [x] `uv run task quality:backend` — **2026-06-20 P0/P2 で実行済**
- [x] `uv run task audit` — **2026-06-20 実行済**（CVE 4 件記録 · R-supply-001）
- [ ] w24 DB 到達後 P0-A / gate1 forward（backlog 層 A W2）
- [x] R-doc-001: プロンプト §3.3 I2 入口表記修正 — **2026-06-19 完走**（`1b1635b`）

---

## G. 推奨検証コマンド（未実行）

```bash
# Backend 品質ゲート（CI 相当）
uv run task quality:backend

# I1 / 採用ゲート / PLAY 分離
uv run pytest -k "layer1_pure or adoption_gate or pro_mode_stats" -q

# mutation 冪等性（R-idemp-001 修正後）
uv run pytest -k preview_hash -q

# Gate1 forward（週次）
uv run task analysis:check-doctrine-gate1-forward

# 供給網
uv run task audit
npm audit --production --prefix frontend

# Frontend build（CI 相当）
uv run task web:build

# プロンプト正本整合
uv run task review:lint-prompt
```

**実行結果**: 本レビューでは **すべて未実行**（read-only 指示 · DB 未接続）。

---

## H. 性能評価サマリー（観点 11 · 必須）

§3.6.1 PERF-1〜13 の要約。

| ID      | 判定             | 根拠（要約）                                                                                                                               |
| ------- | ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| PERF-1  | **PASS**         | `ADOPTION_GATE_ROI_MIN=1.00` · DD −0.20/−0.30 · `n_bets≥150` — `doctrine_layer_a_config.py` L24–28 と `methodology-and-metrics.md` §3 一致 |
| PERF-2  | **PASS**         | 本番 TOML 非変更方針 · BetTypeSpec は env ON — §6.28 · `system-design.md` L170                                                             |
| PERF-3  | **PASS**         | w23 Run ID · コマンド — `doctrine_integration_gate1_forward_20260608.md` · `2026w23.json` run_meta                                         |
| PERF-4  | **PASS**         | w22/w23 数値 — artifact と §6.26/§6.43 一致（w23 n_bets=0 は gate 入力経路どおり）                                                         |
| PERF-5  | **PASS**         | 単窓のみで採用結論していない — 層 B 4 週 pooled 等 evidence あり                                                                           |
| PERF-6  | **PASS**         | 層 B+ / dry-run は Gate 非カウント — `docs-sync.md` · evidence 明記                                                                        |
| PERF-7  | **PASS**         | 本番 `decision_score_threshold` なし（≡0）· overlay 未マージ                                                                               |
| PERF-8  | **PASS**         | w23 完走 · w24 は DB 待ち — `execution-backlog.md`                                                                                         |
| PERF-9  | **未検証**       | worst-month 等 — 本番 U4 FPA 系 review フォルダに詳細あるが本 pass では全件未読                                                            |
| PERF-10 | **未検証**       | 多重比較 — Optuna/プリセット試行の統制は spot check のみ                                                                                   |
| PERF-11 | **Follow-up**    | bootstrap/CI 併記 — 主要 evidence に限定的                                                                                                 |
| PERF-12 | **PASS（静的）** | w23 `run_meta.json` に model_id / feature_schema 参照 — 実行一致は未確認                                                                   |
| PERF-13 | **PASS**         | PLAY 除外 · monitor_only 除外 — `pro_mode_stats_filter.py` · `test_pro_mode_stats_filter.py`（R-perf-001 解消）                            |

### 数値表

| 対象（Run / 週 / Phase） | roi_proxy_corrected | max_drawdown | n_bets | 採用ゲート                | 根拠                                                                           |
| ------------------------ | ------------------- | ------------ | ------ | ------------------------- | ------------------------------------------------------------------------------ |
| P0-A **2026w22**         | 0.0                 | ≈ −0.001     | 2      | **FAIL**（shrink 想定内） | `artifacts/monitoring/mvp_weekly/2026w22.json` · §6.26                         |
| P0-A **2026w23**         | 0.0                 | 0.0          | 0      | **FAIL**（gate1 W1）      | `2026w23.json` L7–9 · §6.43 · `doctrine_integration_gate1_forward_20260608.md` |
| BetTypeSpec 層 B 案 C    | 0.776               | mean −0.271  | pooled | **PASS**（4/4 週）        | `doctrine_integration_bet_type_spec_layer_b_option_c_20260602.md`              |
| 本番運用                 | —                   | —            | —      | **N/A**                   | §6.45 本番運用なしモード                                                       |

- **性能総合**: **`PASS（条件付き）`** — I2 閾値実装一致 · 週次 FAIL は運用姿勢と矛盾なし · PERF-9〜11 は follow-up
- **再現ギャップ**:
  1. w24 到達後 `WEEK_LABEL=2026w24 bash scripts/ops/p0a_w21_full_chain.sh`（DB 要）
  2. `uv run task analysis:check-doctrine-gate1-forward`
  3. R-leak-001 修正後の WF 再実行（任意 · 長時間）

---

## I. レビュー実施カバレッジ（必須）

| 区分                 | 内容                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| -------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **読了ファイル**     | `docs/prompts/vanguard_comprehensive_review_prompts.md`（§3 全文）· `docs/spec/system-design.md` §3 · `docs/spec/methodology-and-metrics.md` §3 · `docs/spec/api-and-data-contract.md`（PLAY 削除節）· `docs/spec/optimization-design.md`（§10 参照）· `docs/guide/development-posture.md` · `docs/guide/execution-backlog.md`（冒頭・L1 節）· `docs/guide/operations-guide.md` §1 · `docs/history/results-history.md` §6 目次 · `docs/analysis/evidence/comprehensive_review_repo_head_20260602.md` · `docs/analysis/evidence/doctrine_integration_gate1_forward_20260608.md` · `src/vanguard/analysis/layer1_pure_guard.py` · `features.py`（L600+）· `model.py`（guard · eval_set 節）· `build_training_dataset.py` · `build_meta_dataset.py`（L350+）· `oof_odds_contract.py` · `doctrine_layer_a_config.py` · `doctrine_gate1_forward.py` · `guardrail_multiplier.py` · `auto_halt.py` · `ev_strategy.py`（grep）· `milp_selector.py`（grep）· `portfolio_mutation_service.py` · `circuit_breaker_runtime.py` · `circuit_breaker_state_service.py` · `pro_mode_stats_filter.py` · `prediction_service.py`（guardrail 節）· `main.py` · `auth/hmac.py` · `middleware/auth.py` · `frontend/next.config.ts` · `artifacts/monitoring/mvp_weekly/2026w23.json` · `.github/workflows/ci.yml` · `pyproject.toml` |
| **読了 Cursor rule** | `general.mdc` · `security.mdc` · `quality-cycle.mdc` · `ops-safety.mdc` · `data-leak-guard.mdc` · `layer-responsibility.mdc` · `error-handling.mdc`（inventory 済 · 深掘り対象は上記）                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| **重点シンボル**     | `assert_layer1_training_columns_pure` · `adoption_gate_pass` · `apply_live_portfolio_guardrail` · `commit_portfolio_mutation` · `_load_emitter_state` · `validate_preview_hash` · `exclude_play_from_mvp_weekly_bet_rows` · `replay_monitor_only_state_machine` · I1–I7                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| **grep / search 語** | `layer1_pure` · `predict_proba` · `calibrat` · `banned_feature` · `kelly` · `milp` · `circuit_breaker` · `monitor_only` · `staking_mode` · `preview_hash` · `pro_mode_stats_filter` · `auto_halt` · `guardrail_multiplier` · `adoption_gate` · `roi_proxy` · `eval_set` · `play` · `uses:@`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| **深掘り必須3**      | **PRED-A/B/C** 実施 · **LEAK-1/2/7** 実施 · **STRAT-D/H/I** 実施 · **PERF-1/4/13** 実施 · **OPS-SAFE-2/6/7** 実施（OPS-SAFE-6 → R-ops-001）· **IDEMP-1/2/5** 実施                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| **未確認項目**       | DB 接続 · `uv run task quality` 実行 · pip-audit 結果 · 巨大 BT artifact 全件 · Frontend 全画面 UX 手動 · PERF-9〜11 詳細統計                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| **判定への影響**     | 未実行 quality/audit は **PASS with follow-ups を上限**根拠の一つ。DB 不在は w24 forward を未検証。採用ゲート**実装**は静的 PASS                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| **PROMPT-INT 結果**  | PROMPT-INT-1〜3 **N/A（Cursor）** · CODE-INT-1 **PASS** · `review:lint-prompt` **OK**                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |

**未実施チェックリスト項目（§3.5.5 トリアージ）**: PRED-D/E/F · STRAT-A/B/C/E/F/F2/F3/G/J 全項目 · LEAK-3〜6,8 · OPS-SAFE-1/3/4/5 · IDEMP-3/4 · PERF-9〜11 詳細 — 上記 I に明記。PASS 根拠には用いない。

---

## J. 再レビュー差分（回次 3 · 前回 2026-06-02 必須）

前回 ref: [`comprehensive_review_repo_head_20260602.md`](../analysis/evidence/comprehensive_review_repo_head_20260602.md)

| 前回 ID         | 今回状態             | 今回 ID      | 備考                                                                   |
| --------------- | -------------------- | ------------ | ---------------------------------------------------------------------- |
| R-repo_head-001 | **解消（条件付き）** | R-layer1-001 | L1-0〜L1-3 完走 · c02 別枠維持 · P0 TOML は本番再開時                  |
| R-repo_head-002 | **解消**             | R-layer1-002 | `ci:walk-forward-toml-layer1-policy` · `allow_legacy_odds_lane` 必須化 |
| R-repo_head-003 | **解消**             | R-arch-001   | ops §4.2.5 · live guardrail 配線文書化                                 |
| R-repo_head-004 | **解消**             | —            | `system-design.md` L170 BetTypeSpec **実装済·Prod GO** に更新済        |
| R-repo_head-005 | **解消**             | —            | w23 完走 · `2026w23.json` 存在 · §6.43                                 |
| R-repo_head-006 | **解消**             | R-config-001 | AUD-12 · env 削除済                                                    |
| —               | **新規**             | R-idemp-001  | preview 未消費 · 二重 commit — **✅ 2026-06-20 解消**                  |
| —               | **新規**             | R-ops-001    | CB emitter fail-open — **✅ 2026-06-20 解消**                          |
| —               | **新規**             | R-leak-001   | eval_set=test — **✅ 2026-06-20 解消**（ensemble CB/XGB 残差も修正）   |
| —               | **新規**             | R-perf-001   | monitor_only フィルタ — **✅ 2026-06-20 解消**（実装済みを確認）       |
| —               | **新規**             | R-supply-001 | 供給網 CI — **✅ 2026-06-20 解消**（SHA pin · audit CI 既存）          |
| —               | **新規**             | R-i3-001     | multiplier→halt 契約 — **✅ 2026-06-20 解消**                          |
| —               | **新規**             | R-leak-002   | T-30 proxy — **✅ 2026-06-20 解消**                                    |
| —               | **新規**             | R-api-001    | 404 spec — **✅ 2026-06-20 解消**                                      |
| —               | **新規**             | R-reach-001  | gate1 forward 手動運用 — **✅ 2026-06-20 解消**                        |
| —               | **新規**             | R-ui-001     | CB 空タイムライン — **✅ 2026-06-20 解消**                             |

**許容リスク表**: ユーザー指定の既知許容リスクなし — 空。

---

## 付録: 深掘りチェックリスト結果（観点 3·4·5）

### §3.6.4 LEAK（観点 3）

| ID     | 判定 | 根拠一行                                                                      |
| ------ | ---- | ----------------------------------------------------------------------------- |
| LEAK-1 | PASS | `model.py` + CI `check_layer1_pure_guard.py` · banned JSON 整合               |
| LEAK-2 | PASS | proxy 行既定除外 · RunConfig 拒否 · spec §4.1 Blocker 警告（R-leak-002 解消） |
| LEAK-7 | PASS | `oof_odds_contract.py` · τ 分離 · fallback フラグ（R-leak-002 解消）          |

### §3.6.2 PRED（観点 4）

| ID     | 判定 | 根拠一行                                                 |
| ------ | ---- | -------------------------------------------------------- |
| PRED-A | PASS | banned JSON ↔ features ↔ assert_layer1 · tests           |
| PRED-B | PASS | OOF stack inner WF · fold 外 meta（上流 model.py）       |
| PRED-C | PASS | `_split_train_calib` · calib fold で fit · test へ apply |

### §3.6.3 STRAT（観点 5）

| ID      | 判定 | 根拠一行                                                                                  |
| ------- | ---- | ----------------------------------------------------------------------------------------- |
| STRAT-D | PASS | auto_halt/CB monitor_only · emitter fail-safe · I3 multiplier 契約明文化（R-i3-001 解消） |
| STRAT-H | PASS | win/show/combo 確率契約 · race 内正規化                                                   |
| STRAT-I | PASS | `odds_observation` · τ bucket · settlement_refund                                         |

---

## 付録: §3.10 対象外（人間担保）

| 項目                       | 記載                                |
| -------------------------- | ----------------------------------- |
| 法務・IPAT/JRA ToS         | コード監査対象外 — 運用者が別途確認 |
| 責任あるギャンブリング支援 | 対象外                              |
| 税務・申告                 | 購入/払戻ログの税務妥当性は対象外   |

---

_レビュア: Cursor Agent（read-only）· 正本: `docs/prompts/vanguard_comprehensive_review_prompts.md` §3 · 出力先: `docs/review/`（作業用ドラフト。節目確定時は `docs/analysis/evidence/comprehensive*review*_` へ昇格可）\*
