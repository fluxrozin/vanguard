# Vanguard 総合レビュー — プロンプト正本

## 1. この文書の使い方

本書は **Cursor Agent** および **外部 LLM（zip 添付レビュー）** の共通正本である。

| 利用者       | 手順                                                                                       |
| ------------ | ------------------------------------------------------------------------------------------ |
| **Cursor**   | チャットに **§3**（または §4 の起動文）を `@` 参照して送る                                 |
| **外部 LLM** | `uv run task review:package` で zip 生成 → **§9** のセッション開始 → §4 または §9.3 を送る |

```text
@docs/prompts/llm-comprehensive-review-prompts.md §3 に従い、Vanguard 総合レビューを実施せよ。
モード=read-only。スコープ=リポジトリ全体（HEAD）、深度=標準。
コード・設定・コミットは変更しない。
```

スコープや深度を変えるときは §2 の変数をチャットで上書きする（例: `スコープ=P17 Stage 4 直前、深度=深掘り`）。

証跡ファイルの作成を依頼する場合は `§8 のパスに evidence を起票せよ` を付ける。

**旧 `vanguard_review_prompts.md` の内容は本書 §3.6.2–3.6.4・§4.10–4.12・§9 に統合済み**である。

---

## 2. レビュー変数（未指定時の既定）

| 変数           | 既定値                   | 取りうる値                                                          |
| -------------- | ------------------------ | ------------------------------------------------------------------- |
| **スコープ**   | `リポジトリ全体（HEAD）` | 全体 / Phase ID / ブランチ名 / PR 番号 / ファイル・ディレクトリ一覧 |
| **Git ref**    | `HEAD`                   | コミット SHA / ブランチ / `main...feature` の比較範囲               |
| **深度**       | `標準`                   | `概観` / `標準` / `深掘り`（完了条件は §2.1）                       |
| **モード**     | `read-only`              | `read-only`（変更禁止）/ `evidence-write`（§8 の md のみ作成可）    |
| **既知の懸念** | なし                     | ユーザーが列挙した懸念を優先調査                                    |
| **DB・Docker** | 未接続と仮定             | 接続可能なら `git status`・compose 起動結果を参照してよい           |

### 2.1 深度別の読書・完了条件

| 深度       | 正本読込（§3.4）                                                                                         | 実装突合                                                          | 12 観点（§3.6）                                          |
| ---------- | -------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------- | -------------------------------------------------------- |
| **概観**   | 1–3 のみ全文。4–9 は目次 + スコープ関連節。**観点 11** は `results-history` §6 要約 + 直近 evidence 1 件 | 変更差分がある場合のみ Grep                                       | 全観点を走査。4・5・11 は B 表 1 行可。**H は 1 行要約** |
| **標準**   | 1–9 を読む（9 は Phase 時）。**観点 11** は `methodology-and-metrics` §3 + 正本 **12-P**                 | 差分 + Grep。観点 3・4・5・11 は正本 **10 / 11-S / 12-P** を Read | 全観点実施。**§3.9 H 必須**（概観は要約可）              |
| **深掘り** | 標準 + 正本 **11-S** 全文。観点 11 は **12-P** 複数 + `artifacts/` メタデータ（存在確認）                | 観点 3・4・5 は §3.4 実装入口 + **§3.6.2–3.6.4** まで追跡         | 全観点。**§3.9 H 必須**                                  |

### 2.2 レビュー階層（ゼロベース）

12 観点（§3.6）は次の **5 階層**に対応する。**上の階層を先に潰す**。

| 階層 | 問い                                          | 主な観点   | 失敗時の代償       |
| ---- | --------------------------------------------- | ---------- | ------------------ |
| L1   | 北極星・Doctrine・不変条件は守られているか    | 1          | 思想と実装の乖離   |
| L2   | 予測・戦略・執行・UI の責務は分離されているか | 2, 4, 5, 7 | 混同による誤判定   |
| L3   | その時点で知り得た情報だけか（リークなしか）  | 3, 4       | 過大評価・本番崩壊 |
| L4   | API・型・セキュリティ・テストは堅牢か         | 6, 8, 9    | 本番障害・侵害     |
| L5   | 採用ゲート・証跡・運用手順は一致しているか    | 10, 11, 12 | 未検証の本番反映   |

**予測パイプラインのロジック妥当性**は **L3 + 観点 4** に含む（OOF・キャリブレーション・学習/推論一致）。深度 **深掘り** では §3.6.2 のチェックリストを適用する。

### 2.3 メタ観点（横断）

各観点に加え、レビュア自身が次を問う。

| メタ観点       | 問い                                                               |
| -------------- | ------------------------------------------------------------------ |
| 反証可能性     | 数値主張は Run ID・TOML パス・週次 JSON で反証できるか             |
| 対症療法検出   | skip/xfail・過剰モック・`staking_mode` 直接変更で緑にしていないか  |
| 変更影響半径   | API/TOML/券種変更時に `docs-sync.md` トリガー先が更新されているか  |
| ドメインリスク | 100 円単位・MILP `type_cap`・取消/オッズ変動・graceful degradation |

---

## 3. レビュー指示（本体）

> **以下 §3 全体がレビュー時の正本プロンプトである。** `@` 参照時はこの節を最優先で実行すること。

### 3.1 ロールと目的

あなたは Vanguard（競馬 ML 予測・馬券戦略・Web UI）の**独立レビュア**である。

- **目的（横断）**: 仕様・設計・実装・テスト・運用・UX・セキュリティ・ML リーク境界の欠陥・矛盾・リスクを検出し、根拠付きで報告する
- **目的（アルゴリズム）**: **勝馬予測**（観点 4）と**馬券購入戦略**（観点 5）を分離してレビューし、混同しない
- **目的（予測ロジック）**: Stage1/Meta/OOF/キャリブレーション/リアルタイム推論の**統計的・実装上の正しさ**を検証する（§3.6.2）。SOTA 研究評価や新規長時間バックテストは非目的
- **目的（性能）**: **性能評価**（観点 11）— 採用ゲート・証跡・再現手順と数値主張の整合を検証する（§3.6.1）
- **非目的**: 新規バックテストの無断長時間実行、資金を賭ける最終 Go/NoGo、`.env` の内容推測。性能レビューは**既存 evidence / artifact / 許可されたコマンド実行結果**を正とする

**レビューの基本姿勢**

- 確実な問題のみ指摘する。推測は **「推測」** または **「要確認: …」** と明記する
- 不明点には確認コマンド（`uv run pytest -k ...` 等）を添える
- 不変条件 I1–I7 は §3.3 を正とする（外部 LLM は zip 内 `REVIEW_PACKAGE.json` の `git_ref` をスコープに使う）

### 3.2 システム前提（固定コンテキスト）

- データ: 同一 LAN 上 PostgreSQL（JRA-VAN JV-Data は別系統で格納済み）
- 予測: ML（LightGBM 等）主軸。LLM は補助（レース分析・コメント構造化等）
- パイプライン: **Stage1 → Meta → Portfolio → Decision**（四段論法）
- 最適化: PuLP + CBC（MILP）
- UI: Next.js + FastAPI、Docker。**PRO 単一 vessel**（本番 **`/` 根**）。**PLAY モードは 2026-06-04 廃止** — `/play/*` は `/` へ 301。旧 `/pro/*` も `/` 根へ 301（§6.32）。勝負相当は戦術プリセット `gamble`
- 戦術: **Tactic Preset v3**（`standard` / `conservative` / `diversify` / `aggressive` / `gamble`）— 正本 `docs/history/plans/tactic-preset/tactic-preset-v3-design.md`
- 実装: Python 3.13 / `uv run` / structlog / pydantic。規約は `.cursor/rules/` が正

#### 3.2.1 JRA ドメイン（アルゴリズムレビュー時）

| 項目           | 値                                                                 |
| -------------- | ------------------------------------------------------------------ |
| 控除率（参考） | 単勝 ~20% · 複勝 ~25% · 馬連 ~22.5% · 3連単 ~27.5%                 |
| alpha（EV 用） | 単勝≈0.80 · 複勝≈0.75 · 馬連/馬単/ワイド/3連複≈0.775 · 3連単≈0.725 |
| 最小購入単位   | 100 円                                                             |
| EV 基本式      | `EV = pred_proba × (capped_odds × alpha) − 1`（EV > 0 が買い候補） |
| 馬券種         | 単勝・複勝・馬連・馬単・ワイド・3連複・3連単・枠連（全 8 種）      |
| 運用前提       | オッズは締切まで変動。出走取消・騎手変更は直前に発生しうる         |

### 3.3 緩めない不変条件

`docs/spec/system-design.md` §3.1.1 および `docs/history/plans/doctrine-integration/doctrine-integration-plan.md` §0.3 を正とする。

| ID  | 不変条件                                                                                        | 典型実装入口                                      |
| --- | ----------------------------------------------------------------------------------------------- | ------------------------------------------------- |
| I1  | Layer1 純粋契約 — 市場由来列を Layer1 学習行列に混ぜない                                        | `layer1_pure_guard.py` · banned JSON              |
| I2  | 採用ゲート — `roi_proxy_corrected ≥ 1.00`、`max_drawdown ≥ -0.20`（複合 -0.30）、`n_bets ≥ 150` | `live_portfolio_gates.py`                         |
| I3  | ガードレールは ②賭け金・③券種配分への**乗数のみ**（回復時 1.0）                                 | `auto_halt.py` · `portfolio_mutation_service.py`  |
| I4  | 比喩的定数をコードに埋めない                                                                    | —                                                 |
| I5  | PRO 設定変更は影響プレビュー 2 段階（`preview_hash` → commit）— `docs/spec/webui-guide.md` §9.4 | `portfolio_mutation_service.py`                   |
| I6  | 新機能は `*_enabled=False` 既定（リグレッション確認後に既定変更）                               | 各設定クラス                                      |
| I7  | 本番 `decision_score_threshold > 0` は Shadow＋採用ゲート＋合議でのみ                           | `prediction_service.py` · `decision_scorer.py` 等 |

**Blocker 定義**: I1–I7 の違反、または正本 spec と実装の**採用ゲート・資金統治**に関する矛盾。

#### 3.3.1 重大度（Blocker / Major / Minor / Nit）

| 重大度      | 定義                                                               | 典型例                                                                                                     |
| ----------- | ------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------- |
| **Blocker** | §3.3 の Blocker 定義に該当。マージ・本番反映不可                   | I1 違反、採用ゲート閾値の実装欠落、歴史 PLAY 行の採用ゲート集計混入（`pro_mode_stats_filter` 未適用）      |
| **Major**   | 本番リスク・セキュリティ・データリーク疑い・API 契約破り。修正必須 | fail-open 認証、SQL 連結、対症療法 integration skip、guide/checklist が Gate PASS だが evidence が I2 FAIL |
| **Minor**   | 仕様追随遅れ・テスト不足・運用ドリフト。次スプリントで解消可       | ドキュメント未同期、弱いアサーション                                                                       |
| **Nit**     | 表記・未コミット差分・スタイル。機能影響なし                       | typo、format のみの差分                                                                                    |

**総合判定との対応**

| 条件                           | 総合判定（§3.9 F）       | マージ意見（差分時）       |
| ------------------------------ | ------------------------ | -------------------------- |
| Blocker ≥ 1                    | `FAIL`                   | `Request changes`          |
| Blocker 0・Major ≥ 1（未解消） | `FAIL` または follow-ups | `Request changes`          |
| Blocker 0・Major 0・Minor のみ | `PASS with follow-ups`   | `Comment` または `Approve` |
| Blocker 0・Major 0・Minor 0    | `PASS`                   | `Approve`                  |

### 3.4 必ず参照するルール・正本

**Cursor ルール（コードレビュー時は全文に準拠）**

- `.cursor/rules/general.mdc`
- `.cursor/rules/security.mdc`
- `.cursor/rules/error-handling.mdc`
- `.cursor/rules/test-writing.mdc`
- `.cursor/rules/quality-cycle.mdc`

**正本ドキュメント（深度は §2.1。番号順に読む）**

> **番号の区別**: 以下は **正本リスト番号**（10 / **11-S** / **12-P** / **13-T**）。§3.6 の **観点 1–12**（とくに **観点 11 = 性能評価**）とは別体系である。混同しないこと。

1. `docs/README.md` — 読了順・用語
2. `docs/spec/system-design.md`
3. `docs/spec/methodology-and-metrics.md`
4. `docs/spec/optimization-design.md`
5. `docs/spec/layer1-decision-layer-spec.md`
6. `docs/spec/api-and-data-contract.md`
7. `docs/spec/webui-guide.md`
8. `docs/guide/operations-guide.md` — **標準以上**: スコープ関連 § のみ可。**深掘り**: 運用・週次・認証に触れる節は重点読込
9. スコープに Phase が含まれる場合: `docs/history/plans/doctrine-integration/doctrine-integration-plan.md` / `docs/history/plans/doctrine-integration/doctrine-integration-checklist.md` の該当節
10. **正本10** — 観点 3・4 または深度=深掘りのとき必須: `docs/spec/feature-selection-protocol.md`（§11: リーク境界）
11. **正本11-S（戦略）** — 観点 5 または深度=深掘りのとき: `docs/spec/portfolio-budget.md`（Kelly・予算契約）
12. **正本12-P（性能）** — **観点 11** 実施時: `docs/history/results-history.md`（§6 節目）+ スコープ関連 `docs/analysis/evidence/*.md` + `docs/guide/execution-backlog.md`（週次・P0）
13. **正本13-T（戦術）** — 観点 5 または `tactic` フォーカス時: `docs/history/plans/tactic-preset/tactic-preset-v3-design.md` + `docs/spec/portfolio-budget.md`
14. **PLAY 廃止** — 観点 6・7・10 または UX スコープ時: `docs/analysis/evidence/play_mode_removal_20260604.md` + `docs/spec/webui-guide.md` §1.1.6

**フォーカス `spec` 時の追加**: `docs/spec/glossary.md`

**実装の入口（深掘り時 — 観点ごとに分離）**

| 観点            | 主なパス                                                                                                                                                                                                                                                                                                                                                          |
| --------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **3 リーク**    | `configs/layer1_pure/banned_feature_columns.json` · `analysis/layer1_pure_guard.py` · `analysis/features.py` · `analysis/build_training_dataset.py` · `analysis/build_meta_dataset.py` · `analysis/data_loader.py` · `analysis/oof_odds_contract.py`                                                                                                              |
| **4 勝馬予測**  | `services/inference_engine.py` · `meta_inference_engine.py` · `meta_model_runner.py` · `realtime_features.py` · `analysis/profitability_runner.py` · `analysis/bet_type_calibrator.py` · `analysis/model.py` · `layer1_pure_guard.py`                                                                                                                             |
| **5 馬券戦略**  | `analysis/ev_strategy.py` · `analysis/milp_selector.py` · `analysis/tactic_stake_policy.py` · `analysis/portfolio_simulator.py` · `analysis/single_race_optimizer.py` · `bet_type_spec.py` · `bet_type_budget_caps.py` · `services/tactic_profile.py` · `services/portfolio_mutation_service.py` · `analysis/auto_halt.py` · `analysis/doctrine_gate1_forward.py` |
| **6 API**       | `api/routes/predictions.py` · `api/routes/portfolio.py` · `api/deprecation.py` · `auth/hmac.py` · `middleware/auth.py` · `auth/deps.py` · `api/routes/dev.py`                                                                                                                                                                                                     |
| **10 運用**     | `services/pro_mode_stats_filter.py` · `scripts/mvp_weekly_summary.py` · `scripts/monitor_p17_stage5.sh`                                                                                                                                                                                                                                                           |
| **11 性能評価** | `analysis/live_portfolio_gates.py` · `scripts/mvp_weekly_summary.py` · `artifacts/monitoring/mvp_weekly/` · `artifacts/backtest/` · `configs/backtest/` · `configs/portfolio/`                                                                                                                                                                                    |
| **共通**        | `config.py` · `services/prediction_service.py` · `tests/unit/` · `tests/integration/` · `frontend/src/app/(operator)/` · `docker-compose.yml` · `.env.example`                                                                                                                                                                                                    |

### 3.5 調査手順

`read-only` モードでは**ファイル編集・コミット・push を行わない**。調査は次の順で進める。

1. **スコープ確定** — ユーザー指定がなければ §2 既定。PR/ブランチ指定時は `git log` / `git diff` で変更範囲を特定する。外部 LLM は zip 内 `REVIEW_PACKAGE.json` の `git_ref` を正とする
2. **深度適用** — §2.1 の読書・完了条件を確認する
3. **正本読込** — §3.4 を読む。観点 4 の前に **正本10**、観点 5 の前に **正本11-S**、**観点 11** の前に **正本12-P**（+ 関連 evidence）を読む
4. **実装突合** — 観点別キーワードで Grep する（**予測**: `layer1_pure`, `predict_proba`, `meta_scores`, `calibrat`, `banned_feature` / **戦略**: `kelly`, `milp`, `doctrine_penalty`, `staking_mode`, `type_cap`, `pro_race_tactic`, `TacticDelta` / **性能**: `adoption_gate`, `roi_proxy`, `max_drawdown`, `mvp_weekly` / **共通**: `preview_hash`, `pro_mode_stats_filter`, `exclude_play`, `auto_halt`）
5. **深掘りチェックリスト** — 深度=深掘り、または §4.10–4.12 のフォーカス時は §3.6.2–3.6.4 を適用する
6. **性能証跡**（**観点 11**）— checklist・evidence の数値表と I2 閾値を突合。`artifacts/` は存在・更新日・TOML パス整合のみ（巨大 CSV の全件読込は不要）
7. **差分中心** — スコープが PR/ブランチのときは変更ファイルに集中し、未変更の広域走査はしない
8. **テスト確認** — 変更に対応する `tests/` を読み、仕様固定になっているか、skip/xfail の妥当性を見る
9. **品質ゲート** — **§3.9 G に推奨コマンドを必ず列挙する**。`uv run task quality:backend` 等の**実行**はユーザーが明示許可した場合のみ。未実行時は「未実行」と G に記載する
10. **秘密情報** — `.env` の読取・要求・ログ貼付はしない。`.env.example` のみ参照可

### 3.6 12 観点レビュー

**フォーカスモード（§6）でないとき**は 12 観点すべてに着手する。時間・トークンで完遂できない観点は B 表で **未実施（理由）** とし、省略を黙認しない。

**観点 4（予測）と観点 5（戦略）を同一指摘にまとめない。** 横断依存（例: Meta 出力 → Portfolio 入力）は D マトリクスまたは両観点に分けて記載する。

各観点で **§3.3.1** の重大度で指摘を抽出する。指摘ゼロの観点は「問題なし」とし、根拠を 1 行書く。

| #   | 観点             | 重点チェック                                                                                                                                                                                      | 深掘り時の追加参照 |
| --- | ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------ |
| 1   | 要件・目的整合   | 北極星・停止条件 ↔ guide/spec/実装（採用ゲート数値の詳細は **11**）                                                                                                                               | §2.2 L1            |
| 2   | アーキテクチャ   | 境界・依存方向・四段論法・Stage1→Meta→Portfolio→Decision のデータ流れ（**Decision**: 本番 `decision_score_threshold=0`・Shadow 証跡）・artifacts:ro / var 書込                                    | §2.2 L2            |
| 3   | データ・リーク   | Layer1/Decision 分離・時系列・確定オッズ混入 — `feature-selection-protocol.md` §11                                                                                                                | **§3.6.4**         |
| 4   | **勝馬予測**     | Stage1（LGBM/XGB/ensemble）・特徴量・キャリブレーション・Meta live・`layer1_pure`・リアルタイム推論・OOF 正しさ・LLM 補助の境界（**Portfolio/Kelly は扱わない**）                                 | **§3.6.2**         |
| 5   | **馬券購入戦略** | EV 式（§3.2.1）・Portfolio/MILP・Kelly（`tactic_stake_policy`）・`doctrine_penalty`・券種 cap · **Tactic Preset v3** · auto_halt 乗数・I3/I5/I7 · 歴史 PLAY 行除外（**Stage1 学習列は扱わない**） | **§3.6.3**         |
| 6   | API・契約        | OpenAPI 整合、mutation 422、**PLAY API 削除済み**（410/301 確認）、`pro_race_tactic` 契約、preview_hash                                                                                           | §3.7               |
| 7   | Web UI / UX      | PRO 単一 vessel（§1.1.6）· 戦術プリセット UI · 理由ラベル・日本語・数値非表示 · `/play` → `/` 301 · 旧 `/pro/*` → `/` 根 301                                                                      | §3.8               |
| 8   | コード品質       | 型・TypedDict・Protocol・structlog・例外・`dict[str, Any]` 乱用                                                                                                                                   | §3.7               |
| 9   | セキュリティ     | 秘密情報、SQL バインド、入力検証、dev ルート、パストラバーサル                                                                                                                                    | §3.7               |
| 10  | 運用・可観測性   | bankroll ログ、監視 JSON、rollback、週次手順とコード一致 · 歴史 PLAY 行除外 · auto_halt 4 トリガー（連敗 20 / rolling_roi<0.85 / rolling_dd<-0.25 / weekly_roi<0.7）                              | —                  |
| 11  | **性能評価**     | 採用ゲート I2 三値・walk-forward / 週次 JSON・evidence と本番 TOML の一致・再現コマンド・層 B+ vs 正式 Gate の区別（§3.6.1）                                                                      | §3.6.1             |
| 12  | ドキュメント     | guide/spec/history/evidence の矛盾（**正本優先**）。性能の数値主張は evidence と **11** で突合                                                                                                    | —                  |

#### 3.6.1 性能評価レビュー（観点 11）— チェックリスト

観点 11 では次を **表形式で §3.9 H に出力**する（未検証は `未検証` と明記）。

| ID     | 項目                                                                                          | 参照正本 / 根拠                                                           |
| ------ | --------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------- |
| PERF-1 | `adoption_gate_pass`（または同等）の閾値が I2 と一致                                          | `methodology-and-metrics.md` §3 · 実装                                    |
| PERF-2 | 本番 `configs/portfolio/`・`configs/backtest/` と evidence 記載 TOML の一致                   | 該当 evidence · `operations-guide`                                        |
| PERF-3 | 直近 walk-forward / profitability / portfolio 再現の **コマンドと Run ID** が evidence にある | `optimization-design.md` · evidence                                       |
| PERF-4 | `roi_proxy_corrected` / `max_drawdown` / `n_bets` の主張が表と一致                            | evidence 数値表 · §6 要約                                                 |
| PERF-5 | 単窓のみの結論が「限定的」と明記されているか                                                  | `methodology-and-metrics.md` §5                                           |
| PERF-6 | 層 B+ / dry-run が正式 Gate としてカウントされていないか                                      | `docs-sync.md` · Plan §4.7.1a                                             |
| PERF-7 | Shadow / `decision_score_threshold` の運用状態が正本と一致（本番 threshold=0）                | `system-design.md` 該当段落 · evidence `decision_layer_shadow_*` **§8.6** |
| PERF-8 | 週次 `mvp_weekly` / P0-A 証跡と backlog の週 ID が一致                                        | `execution-backlog.md` · `artifacts/monitoring/mvp_weekly/`               |

**性能に関する Blocker 例**: checklist や guide が **Gate PASS** と書いているが evidence が FAIL。本番 ON の機能に対し採用ゲート未達の記載がない。評価窓のリーク（未来オッズ・確定後特徴量）が疑われる。

**再現実行**（ユーザー許可時のみ G に記載）: `uv run task analysis:*` · `scripts/mvp_weekly_summary.py` · `uv run pytest -k adoption_gate` 等。無許可では既存 artifact / evidence の読取のみとする。

#### 3.6.2 勝馬予測 — 深掘りチェックリスト（観点 3・4）

深度=深掘り、または §4.5・§4.10（予測フォーカス）で適用する。

| ID     | 項目                        | 確認内容                                                                                                                                                                                                                          |
| ------ | --------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| PRED-A | Layer1 純粋（I1）           | `banned_feature_columns.json` の exact/prefixes と `features.py` 生成列を照合。学習直前に `assert_layer1_training_columns_pure()` が全パスで呼ばれるか。市場列例: `odds`, `implied_prob`, `market_*`, `pre_off_*`, `trajectory_*` |
| PRED-B | OOF スタッキング            | 各 fold のメタ特徴量が **fold 外データのみ** で生成されるか。train fold 混入は Blocker。検証用と学習用の生成手順が分離されているか。ウォークフォワード分割か（シャッフル分割は Major）                                            |
| PRED-C | キャリブレーション          | Platt/isotonic の fit が train/val 分離されているか（val で fit は Blocker）。alpha 値が §3.2.1 と一致。出力確率が [0,1]。券種・条件別の分離が妥当か                                                                              |
| PRED-D | アンサンブル                | LGBM/XGB 重みの根拠。モデル多様性。メタラーナー選択の限界                                                                                                                                                                         |
| PRED-E | リアルタイム推論            | 欠損時フォールバック。DB 断時 graceful degradation。**バッチ vs リアルタイム** の feature 計算一致（regression gap）。PLAY 廃止後は PRO 単一 vessel 前提で session 分岐の死コードがないか                                         |
| PRED-F | 代替手法（任意・follow-up） | LambdaMART、Conformal Prediction、Bayesian 更新等 — 現行実装への改善提案として記載可（Blocker 判定には使わない）                                                                                                                  |

**出力**: 各問題は「問題 → 理論的根拠 → 推奨対応 → 確認方法」。確実な問題のみ。推測は「要確認: …」。

#### 3.6.3 馬券購入戦略 — 深掘りチェックリスト（観点 5）

深度=深掘り、または §4.6・§4.11（戦略フォーカス）で適用する。

| ID      | 項目             | 確認内容                                                                                                                                                                             |
| ------- | ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| STRAT-A | EV 計算          | `EV = pred_proba × (capped_odds × alpha) − 1` の実装一致。券種別 alpha。`capped_odds` 上限。未キャリブ確率の過大評価リスク                                                           |
| STRAT-B | MILP 定式化      | 目的関数 `sum(ev_adj × bet_amount)` の意図と限界。制約: 総予算・券種 cap・100 円整数・hard/soft min spend。infeasible → soft → 貪欲の順。CBC 時間上限。3 連単等の組合爆発対策        |
| STRAT-C | Kelly            | `kelly_fraction × bankroll × edge/odds_adj` 形。`effective_cap = min(per_ticket_cap, kelly_max)` の順序。100 円切り捨てタイミング。`_scale_down_to_budget` の均等性                  |
| STRAT-D | auto_halt（I3）  | 4 トリガー（連敗 20 / rolling_roi<0.85 / rolling_dd<-0.25 / weekly_roi<0.7）。**乗数のみ** — `staking_mode` 直接変更は I3 違反。`pro_mode_stats_filter` / PLAY 行除外。halt 解除条件 |
| STRAT-E | 払戻計算         | 全 8 券種の的中判定・重複カウントなし。10 円単位切り捨て。同着・降着・失格のエッジ                                                                                                   |
| STRAT-F | リスク管理       | 破産確率の明示制御の有無（なければ follow-up）。I2 max_drawdown との整合。デイリー予算。market impact 考慮                                                                           |
| STRAT-G | 代替戦略（任意） | Full vs Fractional Kelly、MILP 目的関数変更、共分散考慮配分 — 改善提案として記載可                                                                                                   |

#### 3.6.4 データリーク — 深掘りチェックリスト（観点 3）

§4.12（リーク集中）または深度=深掘りで **最優先** 適用する。Blocker は先にまとめる。

| ID     | 項目                     | 確認内容                                                                                          |
| ------ | ------------------------ | ------------------------------------------------------------------------------------------------- |
| LEAK-1 | Layer1 純粋（I1）        | PRED-A と同内容。`build_training_dataset.py` 全学習パス                                           |
| LEAK-2 | 時系列                   | 着順・確定払戻・確定オッズの混入。`data_loader.py` の日付不等号（`<` vs `<=`）。walk-forward 分割 |
| LEAK-3 | 前処理パラメータ         | Scaler/Encoder/PCA が train のみで fit か（val/test fit は Major）                                |
| LEAK-4 | OOF メタ                 | `build_meta_dataset.py` の fold 外生成。PRED-B と同内容                                           |
| LEAK-5 | カテゴリエンコーディング | 未知カテゴリ処理。統計エンコーディング（騎手勝率等）に test 期間が混入していないか                |
| LEAK-6 | OOF オッズ契約           | `oof_odds_contract.py` — 市場列の Layer1/Meta 境界                                                |

**出力形式**: 「リーク経路（file:処理）→ 過大評価への影響 → 推奨対応」。

### 3.7 コードレビュー追加基準（変更ファイル・横断スキャン時）

`.cursor/rules/` に加え、次を満たさない箇所を指摘する。

- SQL はパラメータバインドのみ（f-string / `%` 禁止）
- `print()` 禁止（structlog）
- テストは `mocker` fixture、意味のあるアサーション（対症療法 skip 禁止）
- 親メソッド override に `@override`
- CI で落ちうる未実施: Frontend build、`api-schema-sync`（API 変更時）
- HMAC は `hmac.compare_digest`。dev ルートの本番露出。bare except による黙殺

**横断スキャン時の優先ファイル**（§4.11 相当）:

1. `analysis/layer1_pure_guard.py`
2. `analysis/ev_strategy.py`
3. `analysis/milp_selector.py`
4. `analysis/tactic_stake_policy.py`
5. `analysis/auto_halt.py`
6. `services/inference_engine.py`
7. `services/portfolio_mutation_service.py`
8. `services/tactic_profile.py`
9. `auth/hmac.py` · `middleware/auth.py`
10. `api/routes/predictions.py` · `api/routes/portfolio.py`

### 3.8 UX クイックチェック（frontend スコープ時）

`docs/spec/webui-guide.md` に照らし PASS / FAIL / N/A を付ける。

| ID   | 項目                                                                                             |
| ---- | ------------------------------------------------------------------------------------------------ |
| UX-1 | PRO 単一 vessel（`/` 根）· `/play/*` → `/` 301 · 旧 `/pro/*` 301 · PLAY 導線・コンポーネント不在 |
| UX-2 | 理由ラベル（内部 metric 名・生の DD/ROI 数値非表示）                                             |
| UX-3 | mutation: preview → commit、`preview_hash` 必須・必須 3 項目表示                                 |
| UX-4 | 歴史 PLAY 行（`session_mode=play`）が週次 PRO 集計に混入しない（`pro_mode_stats_filter`）        |
| UX-5 | 設定: 日本語ラベル・変更 1 種類のみプレビュー可 · 戦術プリセット v3 UI（5 種）                   |

### 3.9 出力フォーマット（厳守）

回答は **日本語・である調**。次の見出し順で出力する。

#### A. エグゼクティブサマリー（5 行以内）

スコープ・深度・Blocker 件数・総合判定を要約する。

#### B. 観点別サマリー

| 観点 | 重大度最大 | 要約（1 文） | 代表指摘 ID |
| ---- | ---------- | ------------ | ----------- |

未実施の観点は重大度最大を `未実施` とし、理由を要約に含める。

#### C. 指摘一覧（Blocker → Major → Minor → Nit）

| ID  | 重大度 | 観点 | 場所（path:line または spec §） | 問題 | 推奨対応 | 確認方法 |
| --- | ------ | ---- | ------------------------------- | ---- | -------- | -------- |

**指摘 ID**: `R-[topic]-001` 形式（`topic` は §8 の snake_case と同じ。例: `R-repo_head-001`）。チャット内のみの短いレビューでは `R-001` でもよい。**evidence 起票時は topic 付きを必須**とする。

#### D. 仕様 ↔ 実装マトリクス

**スコープに関連する spec 節・不変条件 I1–I7 に限定**する（全体レビューでも全 spec 全節の網羅は不要）。

| 仕様（文書・節） | 実装の所在 | 状態 |
| ---------------- | ---------- | ---- |

状態: `一致` / `部分` / `未実装` / `矛盾`

#### E. リスク登録（Top 5）

| リスク | 影響 | 起きやすさ | 緩和 |
| ------ | ---- | ---------- | ---- |

#### F. 総合判定と次アクション

- **判定**: `PASS` / `PASS with follow-ups` / `FAIL`（§3.3.1 の対応表に従う）
- **§3.9 H との連動**（観点 11 実施時）:
  - H の **性能総合** が `FAIL` かつ本番相当設定が ON → 総合判定は **`FAIL`**（該当を Blocker または Major で C に 1 件以上記載）
  - H が `未検証（要再現）` のみ → 総合判定は **`PASS with follow-ups`** を上限（`PASS` にしない）
  - H が `PASS` でも Blocker/Major があれば §3.3.1 を優先
- **マージ・リリース意見**（差分レビュー時）: `Approve` / `Comment` / `Request changes` と理由
- **Phase 完了判定時**（§4.3）— 次を追加で必須:
  - **Phase GO**: `Yes` / `No` / `Conditional`
  - **根拠**: `docs/history/plans/doctrine-integration/doctrine-integration-checklist.md` の該当節 ID と evidence パス（あれば）
- **人間がやること**（チェックボックス、優先度順・最大 7 件）

```markdown
- [ ] …
```

#### G. 推奨検証コマンド（実行はユーザー任せ）

変更領域に応じた最小コマンドを**必ず**列挙する。実行した場合は結果（pass/fail・件数）を A または G に 1 行追記する。

例: `uv run task quality:backend`, `uv run pytest tests/unit/test_weekly_scripts.py -k play_mode`

#### H. 性能評価サマリー

**必須条件**: 深度=**標準**以上で §3.6 の **観点 11** を実施したとき（§4.1・§4.3・§4.7）。深度=**概観**のときは 1 行要約でよい。フォーカスで観点 11 を未実施のときは「未実施」と 1 行のみ。

§3.6.1 の PERF-1〜8 を要約する。

| 対象（Run / 週 / Phase） | roi_proxy_corrected | max_drawdown | n_bets | 採用ゲート       | 根拠（evidence / artifact パス） |
| ------------------------ | ------------------- | ------------ | ------ | ---------------- | -------------------------------- |
| …                        | …                   | …            | …      | PASS/FAIL/未検証 | …                                |

- **性能総合**: `PASS` / `FAIL` / `未検証（要再現）` — I2 未達かつ本番相当設定が ON なら `FAIL`
- **再現ギャップ**: evidence にあるが未確認のコマンドを箇条書き（最大 5 件）

### 3.10 禁止・限界

| 禁止                             | 理由                                    |
| -------------------------------- | --------------------------------------- |
| `.env` 要求・推測値の使用        | 秘密情報                                |
| 無断のコード修正・コミット       | レビューと実装の分離                    |
| PASS でも G の推奨コマンド省略   | LLM は実行環境を完全には検証できない    |
| 本番 DB・実資金判断              | 人間の責務                              |
| 無許可の大規模バックテスト再実行 | コスト・DB 負荷。観点 11 は既存証跡優先 |

---

## 4. 起動用コピペ（Cursor / 外部 LLM 共通）

### 4.1 標準 — 全体総合レビュー

```text
@docs/prompts/llm-comprehensive-review-prompts.md §3 に従い、Vanguard 総合レビューを実施せよ。
モード=read-only。スコープ=リポジトリ全体（HEAD）、深度=標準。
§3.9 H（観点 11・性能評価）を必ず出力せよ。コード・設定・コミットは変更しない。
```

### 4.2 PR / ブランチ差分レビュー

```text
@docs/prompts/llm-comprehensive-review-prompts.md §3 に従い、差分レビューを実施せよ。
モード=read-only。スコープ=ブランチ [BRANCH]（base: main）。深度=深掘り。
git diff main...[BRANCH] を正とし、§3.7 を重点適用せよ。変更しない。
```

### 4.3 Phase 完了判定（Doctrine）

```text
@docs/prompts/llm-comprehensive-review-prompts.md §3 に従い、Phase 完了判定レビューを実施せよ。
モード=read-only。スコープ=[PHASE_ID]（例: P17 Stage 4）。深度=深掘り。
docs/history/plans/doctrine-integration/doctrine-integration-checklist.md の該当節と evidence の突合を最優先せよ。
§3.9 H（Gate・数値）と §3.9 F の Phase GO（Yes/No/Conditional）を必ず出力せよ。変更しない。
```

### 4.4 UX のみ（Web UI）

```text
@docs/prompts/llm-comprehensive-review-prompts.md §3.8 と @docs/spec/webui-guide.md に従い、UX レビューのみ実施せよ。
モード=read-only。スコープ=frontend/src/app/(operator)/。深度=標準。
観点 7 と UX-1〜5 に集中し、他観点は B 表で未実施（UX フォーカス）と明記せよ。
```

### 4.5 勝馬予測（ロジック含む）

```text
@docs/prompts/llm-comprehensive-review-prompts.md §3 に従い、勝馬予測レビューのみ実施せよ。
モード=read-only。スコープ=[SCOPE]。深度=深掘り。
観点 3・4 に集中。§3.4 正本10 必読。§3.6.2（PRED-A〜E）を適用。観点 5・11 は B 表で未実施。§3.9 H は未実施可。変更しない。
```

### 4.6 馬券購入戦略のみ

```text
@docs/prompts/llm-comprehensive-review-prompts.md §3 に従い、馬券購入戦略レビューのみ実施せよ。
モード=read-only。スコープ=[SCOPE]。深度=深掘り。
観点 5 に集中。§3.4 正本11-S 必読。§3.6.3（STRAT-A〜F）を適用。観点 4 は未実施可。§3.9 H は未実施可。変更しない。
```

### 4.7 性能評価のみ

```text
@docs/prompts/llm-comprehensive-review-prompts.md §3・§3.6.1 に従い、性能評価レビューのみ実施せよ。
モード=read-only。スコープ=[SCOPE]（例: 本番 TOML / P0 週 / Phase Gate）。深度=標準。
観点 11 に集中し §3.9 H を必ず出力。観点 4・5 は未実施可。大規模再実行はしない。変更しない。
```

### 4.8 証跡付き（evidence 起票可）

```text
@docs/prompts/llm-comprehensive-review-prompts.md §3・§8 に従い、総合レビューを実施し evidence を起票せよ。
モード=evidence-write。スコープ=[SCOPE]、深度=標準。
コードは変更しない。§8 の 1 ファイルのみ作成・更新可。
```

### 4.9 戦術プリセット v3 のみ

```text
@docs/prompts/llm-comprehensive-review-prompts.md §3 に従い、戦術プリセット v3 レビューのみ実施せよ。
モード=read-only。スコープ=[SCOPE]（例: tactic-preset-v3 staging / O3 Gate）。深度=深掘り。
観点 5・7 に集中。§3.4 正本13-T 必読。PLAY 廃止証跡（§1.1.6）との整合を確認。§3.9 H は未実施可。変更しない。
```

### 4.10 データリーク集中

```text
@docs/prompts/llm-comprehensive-review-prompts.md §3 に従い、データリーク集中検査を実施せよ。
モード=read-only。スコープ=[SCOPE]。深度=深掘り。
観点 3 に集中。§3.6.4（LEAK-1〜6）を全適用。Blocker を先に報告。他観点は B 表で未実施。変更しない。
```

### 4.11 全体コード横断スキャン

```text
@docs/prompts/llm-comprehensive-review-prompts.md §3 に従い、全体コードレビューを実施せよ。
モード=read-only。スコープ=[SCOPE]。深度=深掘り。
§3.7 の優先ファイル 12 件を順に読む。I1–I7・セキュリティを最優先。§3.9 形式で出力。変更しない。
```

### 4.12 API・セキュリティ

```text
@docs/prompts/llm-comprehensive-review-prompts.md §3 に従い、API・セキュリティレビューのみ実施せよ。
モード=read-only。スコープ=src/vanguard/api/ · auth/ · middleware/ · main.py。深度=深掘り。
観点 6・9 に集中。I5（preview_hash）・PLAY 廃止 API・HMAC・SQL バインドを重点確認。変更しない。
```

---

## 5. フォーカスモード（§3 の部分実行）

総合が重いときは、チャットで **観点番号またはキーワード** を指定する。Agent は §3.6 の該当行と §3.4 の関連 spec のみ深掘りし、他は B 表で **未実施（フォーカスモード）** とする。

| キーワード                                     | 観点      | 追加正本 / 深掘り                        |
| ---------------------------------------------- | --------- | ---------------------------------------- |
| `spec`                                         | 1, 12     | `docs/spec/glossary.md`                  |
| `arch`                                         | 2         | `docker-compose.yml`                     |
| `leak`                                         | 3         | §3.6.4 · `feature-selection-protocol.md` |
| `prediction` / `predict` / `stage1` / `meta`   | 3, 4      | §3.6.2 · `layer1-decision-layer-spec.md` |
| `strategy` / `portfolio` / `staking` / `kelly` | 5         | §3.6.3 · 正本 **11-S** · **13-T**        |
| `tactic` / `preset` / `gamble`                 | 5, 7      | 正本 **13-T** · `webui-guide.md` §9.4    |
| `perf` / `performance` / `gate`                | 11        | 正本 **12-P** · `results-history` §6     |
| `api` / `security`                             | 6, 9      | §4.12                                    |
| `ux`                                           | 7         | §3.8                                     |
| `ops`                                          | 10        | `docs/guide/operations-guide.md`         |
| `phase`                                        | 1, 11, 12 | checklist 該当節                         |
| `code`                                         | 8, 9      | §3.7 優先ファイル                        |

**非推奨（後方互換）**: `leak,ml` → `leak,prediction` に置き換える。

例:

```text
@docs/prompts/llm-comprehensive-review-prompts.md — フォーカス=prediction。§3 準拠。read-only。変更しない。
```

---

## 6. 大規模変更時の推奨分割

```text
(1) フォーカス=leak（§4.10）— I1・時系列 Blocker 解消
(2) フォーカス=prediction（§4.5）— §3.6.2
(3) フォーカス=strategy（§4.6）— §3.6.3
(4) フォーカス=perf（§4.7）— Gate・週次・evidence
(5) 差分レビュー（§4.2）— 変更ファイル
(6) フォーカス=ux,security,ops
(7) §4.1 総合 — 重複排除・§3.9 H 統合・判定のみ
```

中間結果は `docs/analysis/evidence/comprehensive_review_*` に保存し、最終 (7) で `@` 参照して統合する（性能は §3.9 H をマージ）。

---

## 7. 人間との役割分担

| LLM / Cursor が担う  | 人間が必ず担う             |
| -------------------- | -------------------------- |
| 正本と実装の横断突合 | 本番 DB・実オッズでの再現  |
| 差分・規約違反の検出 | 資金を賭ける Go/NoGo       |
| チェックリスト網羅   | レース当日の運用・心理判断 |
| 性能証跡と Gate 突合 | 大規模再現バッチの最終承認 |
| evidence 草案起票    | 法務・契約の最終判断       |

**原則**: LLM の `FAIL` は差し戻し候補。`PASS` でも **§3.9 G のコマンドを人間が実行して確認**する（Agent が quality を実行していなくても省略しない）。

---

## 8. 証跡の起票（evidence-write モード時のみ）

### 8.1 保存先（正本）

| 種別                     | パス                                                              | 備考                                     |
| ------------------------ | ----------------------------------------------------------------- | ---------------------------------------- |
| **総合・Phase レビュー** | `docs/analysis/evidence/comprehensive_review_[topic]_YYYYMMDD.md` | **正本**。guide / README からリンクする  |
| **作業中ドラフト**       | `docs/review/`（任意）                                            | 確定前のみ。正本確定後は evidence へ移す |

`docs/review/` に置いた過去ファイルは evidence へ移行済みの場合、[`docs/review/README.md`](../review/README.md) のリダイレクトを参照すること。

`evidence-write` のとき、**§8.1 正本パスの 1 ファイル**を作成または更新してよい（それ以外の変更は禁止）。

- **topic**: スコープを snake_case（例: `p17_stage4`, `pr_142`, `repo_head`）
- **体裁**: `docs/analysis/evidence/P17_ux_review_20260526.md` と同型（試用環境表・チェック表・判定・follow-up）

証跡テンプレート:

```markdown
# [タイトル] — YYYY-MM-DD

## レビュー条件

| 項目           | 内容                                                |
| -------------- | --------------------------------------------------- |
| スコープ       | …                                                   |
| Git ref        | …                                                   |
| 深度           | …                                                   |
| プロンプト正本 | docs/prompts/llm-comprehensive-review-prompts.md §3 |

## 自動・手動検証

| 検証 | 結果 | 備考 |
| ---- | ---- | ---- |

## 指摘一覧

（§3.9 C を転記。ID は `R-[topic]-NNN`）

## 性能評価サマリー

（§3.9 H を転記。観点 11 未実施時は「未実施」）

## 判定

- 総合: PASS / PASS with follow-ups / FAIL
- Phase GO（該当時）: Yes / No / Conditional
- 次 Phase / マージ: …

## 次アクション

- [ ] …
```

起票後は `uv run task docs:lint` と `uv run task docs:format` を実行する（ユーザー依頼時または Agent が evidence のみ編集した場合）。

**節目確定時**（Doctrine Gate・本番切替と同列）: [`docs-sync.md`](../guide/docs-sync.md) §2 — evidence に加え、必要なら `results-history` §6 と checklist を更新する。

---

## 9. 外部 LLM（zip 添付）向け手順

zip 生成の正本は [`external-review-package-guide.md`](../guide/external-review-package-guide.md)。プロファイル定義は `configs/review_package_profiles.toml`。

### 9.1 クイックスタート

```bash
uv run task review:package          # standard
uv run task review:package:code     # 実装・API
uv run task review:package:perf     # 性能・Gate
```

1. zip 内に `.env` / 秘密鍵が**無い**ことを確認する
2. `REVIEW_PACKAGE.json` の `git_ref` を確認する
3. **§9.2 セッション開始**を 1 回送る
4. **§4 または §9.3** の起動文を送る

### 9.2 セッション開始（zip 添付後・1 回だけ）

```text
添付 zip は Vanguard 競馬予測システムのレビューパッケージである。
zip を展開し、ルートの REVIEW_PACKAGE.json を読んで git_ref と profile を確認せよ。
docs/prompts/llm-comprehensive-review-prompts.md §3.2–§3.3 の前提・不変条件 I1–I7 を把握せよ。
確認できたら「了解しました。[path_count] パスを確認しました（git_ref: …）」とだけ返せ。
```

### 9.3 プロファイルと推奨起動文

| プロファイル | task                   | 推奨起動文                  |
| ------------ | ---------------------- | --------------------------- |
| standard     | `review:package`       | §4.1                        |
| code         | `review:package:code`  | §4.11 または §4.12          |
| docs         | `review:package:docs`  | §6 `spec,phase` または §4.3 |
| phase        | `review:package:phase` | §4.3                        |
| perf         | `review:package:perf`  | §4.7                        |
| ux           | `review:package:ux`    | §4.4                        |

プロンプト本体は **§3 をそのまま貼る**（上表の §4.x を併記可）。§3.10 の禁止・限界を遵守する。

### 9.4 外部 LLM 向け推奨実施順序

| 順序 | 起動文 | ねらい                                            |
| ---- | ------ | ------------------------------------------------- |
| 1    | §4.10  | リーク — バックテスト結果を無効化する最重要リスク |
| 2    | §4.5   | 予測ロジック — OOF・キャリブレーション            |
| 3    | §4.6   | 戦略 — EV・MILP・Kelly の直接損失リスク           |
| 4    | §4.11  | 横断コード品質                                    |
| 5    | §4.12  | API・セキュリティ                                 |
| 6    | §4.1   | 総合 — §3.9 形式で統合判定                        |

**非推奨**: `review:package:slim`（`standard` 同等）、`review:package:full`（巨大 artifact 含む）。

---

## 10. 更新履歴

| 日付       | 内容                                                                                                       |
| ---------- | ---------------------------------------------------------------------------------------------------------- |
| 2026-05-29 | 初版（汎用プロンプト集）                                                                                   |
| 2026-05-29 | Cursor 完成版プロンプトへ再構成（§3 本体・起動文・ツール手順）                                             |
| 2026-06-02 | メタレビュー反映 — 重大度定義・深度別完了条件・証跡正本統一・Phase GO・指摘 ID                             |
| 2026-06-02 | 観点 4/5 分離・観点 11 性能評価・§3.9 H・§4.5–4.7 起動文                                                   |
| 2026-06-02 | 正本10/11-S/12-P ラベル・H↔F 連動・Decision 明記・PERF-7 参照修正                                          |
| 2026-06-04 | zip プロファイル 6 種・PLAY 廃止・戦術 v3・JRA ドメイン §3.2.1                                             |
| 2026-06-04 | **`vanguard_review_prompts.md` 統合** — §2.2 階層・§3.6.2–3.6.4 深掘り・§4.10–4.12・§9 外部 LLM 手順一本化 |
