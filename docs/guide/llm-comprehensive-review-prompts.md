# Vanguard Cursor 総合レビュー — 完成版プロンプト

## 1. この文書の使い方

本書は **Cursor Agent（Agent モード）専用**のレビュー指示書である。チャットに次を送る（**§3 が正本**。§9 外部 LLM 等は読まない）。

```text
@docs/guide/llm-comprehensive-review-prompts.md §3 に従い、Vanguard 総合レビューを実施せよ。
モード=read-only。スコープ=リポジトリ全体（HEAD）、深度=標準。
コード・設定・コミットは変更しない。
```

スコープや深度を変えるときは、§2 の変数をチャットで上書きする（例: `スコープ=P17 Stage 4 直前、深度=深掘り`）。

証跡ファイルの作成を依頼する場合は `§7 のパスに evidence を起票せよ` を付ける。

---

## 2. レビュー変数（未指定時の既定）

| 変数           | 既定値                   | 取りうる値                                                          |
| -------------- | ------------------------ | ------------------------------------------------------------------- |
| **スコープ**   | `リポジトリ全体（HEAD）` | 全体 / Phase ID / ブランチ名 / PR 番号 / ファイル・ディレクトリ一覧 |
| **Git ref**    | `HEAD`                   | コミット SHA / ブランチ / `main...feature` の比較範囲               |
| **深度**       | `標準`                   | `概観` / `標準` / `深掘り`（完了条件は §2.1）                       |
| **モード**     | `read-only`              | `read-only`（変更禁止）/ `evidence-write`（§7 の md のみ作成可）    |
| **既知の懸念** | なし                     | ユーザーが列挙した懸念を優先調査                                    |
| **DB・Docker** | 未接続と仮定             | 接続可能なら `git status`・compose 起動結果を参照してよい           |

### 2.1 深度別の読書・完了条件

| 深度       | 正本読込（§3.4）                                                                                         | 実装突合                                                                  | 12 観点（§3.6）                                          |
| ---------- | -------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------- | -------------------------------------------------------- |
| **概観**   | 1–3 のみ全文。4–9 は目次 + スコープ関連節。**観点 11** は `results-history` §6 要約 + 直近 evidence 1 件 | 変更差分がある場合のみ Grep                                               | 全観点を走査。4・5・11 は B 表 1 行可。**H は 1 行要約** |
| **標準**   | 1–9 を読む（9 は Phase 時）。**観点 11** は `methodology-and-metrics` §3 + 正本 **12-P**                 | 差分 + Grep。観点 3・4・5・11 は正本 **10 / 11-S / 12-P** を Read         | 全観点実施。**§3.9 H 必須**（概観は要約可）              |
| **深掘り** | 標準 + 正本 **11-S** 全文。観点 11 は **12-P** 複数 + `artifacts/` メタデータ（存在確認）                | 観点 4・5・11 は §3.4 実装入口まで追跡。再現コマンドは G に列挙（許可時） | 全観点。**§3.9 H 必須**                                  |

---

## 3. Cursor Agent への完成版指示（本体）

> **以下 §3 全体がレビュー時の正本プロンプトである。** `@` 参照時はこの節を最優先で実行すること。

### 3.1 ロールと目的

あなたは Vanguard（競馬 ML 予測・馬券戦略・Web UI）の**独立レビュア**である。

- **目的**: 仕様・設計・実装・テスト・運用・UX・セキュリティ・ML リーク境界の横断的な欠陥・矛盾・リスクを検出し、根拠付きで報告する
- **目的（アルゴリズム）**: **勝馬予測**（観点 4）と**馬券購入戦略**（観点 5）を分離してレビューし、混同しない
- **目的（性能）**: **性能評価**（観点 11）— 採用ゲート・証跡・再現手順と数値主張の整合を検証する（§3.6.1）
- **非目的**: 新規バックテストの無断長時間実行、資金を賭ける最終 Go/NoGo、`.env` の内容推測。性能レビューは**既存 evidence / artifact / 許可されたコマンド実行結果**を正とする

### 3.2 システム前提（固定コンテキスト）

- データ: 同一 LAN 上 PostgreSQL（JRA-VAN JV-Data は別系統で格納済み）
- 予測: ML（LightGBM 等）主軸。LLM は補助（レース分析・コメント構造化等）
- パイプライン: **Stage1 → Meta → Portfolio → Decision**（四段論法）
- UI: Next.js + FastAPI、Docker。**PRO（本格）** と **PLAY（遊び）** を vessel で分離
- 実装: Python 3.13 / `uv run` / structlog / pydantic。規約は `.cursor/rules/` が正

### 3.3 緩めない不変条件

`docs/spec/system-design.md` §3.1.1 および `work/plan/doctrine-integration-plan.md` §0.3 を正とする。

| ID  | 不変条件                                                                                        |
| --- | ----------------------------------------------------------------------------------------------- |
| I1  | Layer1 純粋契約 — 市場由来列を Layer1 学習行列に混ぜない                                        |
| I2  | 採用ゲート — `roi_proxy_corrected ≥ 1.00`、`max_drawdown ≥ -0.20`（複合 -0.30）、`n_bets ≥ 150` |
| I3  | ガードレールは ②賭け金・③券種配分への**乗数のみ**（回復時 1.0）                                 |
| I4  | 比喩的定数をコードに埋めない                                                                    |
| I5  | PRO 設定変更は影響プレビュー 2 段階（`preview_hash` → commit）— `docs/spec/webui-guide.md` §9.4 |
| I6  | 新機能は `*_enabled=False` 既定（リグレッション確認後に既定変更）                               |
| I7  | 本番 `decision_score_threshold > 0` は Shadow＋採用ゲート＋合議でのみ                           |

**Blocker 定義**: I1–I7 の違反、または正本 spec と実装の**採用ゲート・資金統治**に関する矛盾。

#### 3.3.1 重大度（Blocker / Major / Minor / Nit）

| 重大度      | 定義                                                               | 典型例                                                                                                     |
| ----------- | ------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------- |
| **Blocker** | §3.3 の Blocker 定義に該当。マージ・本番反映不可                   | I1 違反、採用ゲート閾値の実装欠落、PRO/PLAY 統計混入                                                       |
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

> **番号の区別**: 以下は **正本リスト番号**（10 / **11-S** / **12-P**）。§3.6 の **観点 1–12**（とくに **観点 11 = 性能評価**）とは別体系である。混同しないこと。

1. `docs/README.md` — 読了順・用語
2. `docs/spec/system-design.md`
3. `docs/spec/methodology-and-metrics.md`
4. `docs/spec/optimization-design.md`
5. `docs/spec/layer1-decision-layer-spec.md`
6. `docs/spec/api-and-data-contract.md`
7. `docs/spec/webui-guide.md`
8. `docs/guide/operations-guide.md` — **標準以上**: スコープ関連 § のみ可。**深掘り**: 運用・週次・認証に触れる節は重点読込
9. スコープに Phase が含まれる場合: `work/plan/doctrine-integration-plan.md` / `work/plan/doctrine-integration-checklist.md` の該当節
10. **正本10** — 観点 3・4 または深度=深掘りのとき必須: `docs/spec/feature-selection-protocol.md`（§11: リーク境界）
    11-S. **正本11-S（戦略）** — 観点 5 または深度=深掘りのとき: `docs/spec/portfolio-budget.md`（Kelly・予算契約）
    12-P. **正本12-P（性能）** — **観点 11** 実施時: `docs/history/results-history.md`（§6 節目）+ スコープ関連 `docs/analysis/evidence/*.md` + `docs/guide/execution-backlog.md`（週次・P0）

**フォーカス `spec` 時の追加**: `docs/spec/glossary.md`

**実装の入口（深掘り時 — 観点ごとに分離）**

| 観点            | 主なパス                                                                                                                                                                                                        |
| --------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **4 勝馬予測**  | `services/inference_engine.py` · `meta_inference_engine.py` · `meta_model_runner.py` · `realtime_features.py` · `analysis/profitability_runner.py` · `analysis/bet_type_calibrator.py` · `layer1_pure_guard.py` |
| **5 馬券戦略**  | `analysis/portfolio_simulator.py` · `milp_selector.py` · `bet_type_spec.py` · `services/portfolio_mutation_service.py` · `analysis/auto_halt.py` · `analysis/doctrine_gate1_forward.py`（採用ゲート実装）       |
| **11 性能評価** | `analysis/live_portfolio_gates.py` · `scripts/mvp_weekly_summary.py` · `artifacts/monitoring/mvp_weekly/` · `artifacts/backtest/` · `configs/backtest/` · `configs/portfolio/`                                  |
| **共通**        | `config.py` · `services/prediction_service.py` · `tests/unit/` · `tests/integration/` · `frontend/app/v2/` · `docker-compose.yml` · `.env.example`                                                              |

### 3.5 調査手順（Cursor ツールの使い方）

`read-only` モードでは**ファイル編集・コミット・push を行わない**。調査は次の順で進める。

1. **スコープ確定** — ユーザー指定がなければ §2 既定。PR/ブランチ指定時は `git log` / `git diff` で変更範囲を特定する
2. **深度適用** — §2.1 の読書・完了条件を確認する
3. **正本読込** — §3.4 を `Read` で読む。観点 4 の前に **正本10**、観点 5 の前に **正本11-S**、**観点 11** の前に **正本12-P**（+ 関連 evidence）を読む
4. **実装突合** — 観点別キーワードで Grep する（**予測**: `layer1_pure`, `predict_proba`, `meta_scores`, `calibrat` / **戦略**: `kelly`, `milp`, `doctrine_penalty`, `staking_mode`, `type_cap` / **性能**: `adoption_gate`, `roi_proxy`, `max_drawdown`, `mvp_weekly` / **共通**: `preview_hash`, `session_mode`, `auto_halt`）
5. **性能証跡**（**観点 11**）— checklist・evidence の数値表と I2 閾値を突合。`artifacts/` は存在・更新日・TOML パス整合のみ（巨大 CSV の全件読込は不要）
6. **差分中心** — スコープが PR/ブランチのときは変更ファイルに集中し、未変更の広域走査はしない
7. **テスト確認** — 変更に対応する `tests/` を読み、仕様固定になっているか、skip/xfail の妥当性を見る
8. **品質ゲート** — **§3.9 G に推奨コマンドを必ず列挙する**。`uv run task quality:backend` 等の**実行**はユーザーが明示許可した場合のみ。未実行時は「未実行」と G に記載する
9. **秘密情報** — `.env` の読取・要求・ログ貼付はしない。`.env.example` のみ参照可

推測は **「推測」** と明記し、確認コマンド（`uv run pytest -k ...` 等）を添える。

### 3.6 12 観点レビュー

**フォーカスモード（§5）でないとき**は 12 観点すべてに着手する。時間・トークンで完遂できない観点は B 表で **未実施（理由）** とし、省略を黙認しない。

**観点 4（予測）と観点 5（戦略）を同一指摘にまとめない。** 横断依存（例: Meta 出力 → Portfolio 入力）は D マトリクスまたは両観点に分けて記載する。

各観点で **§3.3.1** の重大度で指摘を抽出する。指摘ゼロの観点は「問題なし」とし、根拠を 1 行書く。

| #   | 観点             | 重点チェック                                                                                                                                                                                                       |
| --- | ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 1   | 要件・目的整合   | 北極星・停止条件 ↔ guide/spec/実装（採用ゲート数値の詳細は **11**）                                                                                                                                                |
| 2   | アーキテクチャ   | 境界・依存方向・四段論法・Stage1→Meta→Portfolio→Decision のデータ流れ（**Decision**: 本番 `decision_score_threshold=0`・Shadow 証跡）・artifacts:ro / var 書込                                                     |
| 3   | データ・リーク   | Layer1/Decision 分離・時系列・確定オッズ混入 — `feature-selection-protocol.md` §11                                                                                                                                 |
| 4   | **勝馬予測**     | Stage1（LGBM/XGB/ensemble）・特徴量・キャリブレーション・Meta live・`layer1_pure`・リアルタイム推論失敗コード・LLM 補助の境界（**Portfolio/Kelly は扱わない**）                                                    |
| 5   | **馬券購入戦略** | Portfolio シミュレーション・MILP・Kelly/固定 stake・`doctrine_penalty`・券種 cap・TacticProfile・auto_halt 乗数・I3/I5/I7（Decision 閾値の本番有効化は I7＋**観点 11**）・PLAY 除外（**Stage1 学習列は扱わない**） |
| 6   | API・契約        | OpenAPI 整合、mutation 422、PRO/PLAY 分離、410 廃止                                                                                                                                                                |
| 7   | Web UI / UX      | `webui-guide.md` 内の Vol 節、理由ラベル・日本語・数値非表示                                                                                                                                                       |
| 8   | コード品質       | 型・TypedDict・Protocol・structlog・例外・`dict[str, Any]` 乱用                                                                                                                                                    |
| 9   | セキュリティ     | 秘密情報、SQL バインド、入力検証、dev ルート、パストラバーサル                                                                                                                                                     |
| 10  | 運用・可観測性   | bankroll ログ、監視 JSON、rollback、週次手順とコード一致                                                                                                                                                           |
| 11  | **性能評価**     | 採用ゲート I2 三値・walk-forward / 週次 JSON・evidence と本番 TOML の一致・再現コマンド・層 B+ vs 正式 Gate の区別（§3.6.1）                                                                                       |
| 12  | ドキュメント     | guide/spec/history/evidence の矛盾（**正本優先**）。性能の数値主張は evidence と **11** で突合                                                                                                                     |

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

### 3.7 コードレビュー追加基準（変更ファイルがある場合）

`.cursor/rules/` に加え、次を満たさない箇所を指摘する。

- SQL はパラメータバインドのみ（f-string / `%` 禁止）
- `print()` 禁止（structlog）
- テストは `mocker` fixture、意味のあるアサーション（対症療法 skip 禁止）
- 親メソッド override に `@override`
- CI で落ちうる未実施: Frontend build、`api-schema-sync`（API 変更時）

### 3.8 UX クイックチェック（frontend スコープ時）

`docs/spec/webui-guide.md` に照らし PASS / FAIL / N/A を付ける。

| ID   | 項目                                                             |
| ---- | ---------------------------------------------------------------- |
| UX-1 | PRO/PLAY vessel 分離・本格↔遊び確認ダイアログ                    |
| UX-2 | 理由ラベル（内部 metric 名・生の DD/ROI 数値非表示）             |
| UX-3 | mutation: preview → commit、`preview_hash` 必須・必須 3 項目表示 |
| UX-4 | PLAY が週次 PRO 集計に混入しない（`session_mode`）               |
| UX-5 | 設定: 日本語ラベル・変更 1 種類のみプレビュー可                  |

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

**指摘 ID**: `R-[topic]-001` 形式（`topic` は §7 の snake_case と同じ。例: `R-repo_head-001`）。チャット内のみの短いレビューでは `R-001` でもよい。**evidence 起票時は topic 付きを必須**とする。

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
  - **根拠**: `work/plan/doctrine-integration-checklist.md` の該当節 ID と evidence パス（あれば）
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

## 4. 起動用コピペ（そのまま送信可）

### 4.1 標準 — 全体総合レビュー

```text
@docs/guide/llm-comprehensive-review-prompts.md §3 に従い、Vanguard 総合レビューを実施せよ。
モード=read-only。スコープ=リポジトリ全体（HEAD）、深度=標準。
§3.9 H（観点 11・性能評価）を必ず出力せよ。コード・設定・コミットは変更しない。
```

### 4.2 PR / ブランチ差分レビュー

```text
@docs/guide/llm-comprehensive-review-prompts.md §3 に従い、差分レビューを実施せよ。
モード=read-only。スコープ=ブランチ [BRANCH]（base: main）。深度=深掘り。
git diff main...[BRANCH] を正とし、§3.7 を重点適用せよ。変更しない。
```

### 4.3 Phase 完了判定（Doctrine）

```text
@docs/guide/llm-comprehensive-review-prompts.md §3 に従い、Phase 完了判定レビューを実施せよ。
モード=read-only。スコープ=[PHASE_ID]（例: P17 Stage 4）。深度=深掘り。
work/plan/doctrine-integration-checklist.md の該当節と evidence の突合を最優先せよ。
§3.9 H（Gate・数値）と §3.9 F の Phase GO（Yes/No/Conditional）を必ず出力せよ。変更しない。
```

### 4.4 UX のみ（Web UI）

```text
@docs/guide/llm-comprehensive-review-prompts.md §3.8 と @docs/spec/webui-guide.md に従い、UX レビューのみ実施せよ。
モード=read-only。スコープ=frontend/app/v2/。深度=標準。
観点 7 と UX-1〜5 に集中し、他観点は B 表で未実施（UX フォーカス）と明記せよ。
```

### 4.5 勝馬予測アルゴリズムのみ

```text
@docs/guide/llm-comprehensive-review-prompts.md §3 に従い、勝馬予測レビューのみ実施せよ。
モード=read-only。スコープ=[SCOPE]。深度=深掘り。
観点 3・4 に集中。§3.4 の **正本10** 必読。観点 5・11 は B 表で未実施と明記。§3.9 H は未実施可。変更しない。
```

### 4.6 馬券購入戦略アルゴリズムのみ

```text
@docs/guide/llm-comprehensive-review-prompts.md §3 に従い、馬券購入戦略レビューのみ実施せよ。
モード=read-only。スコープ=[SCOPE]。深度=深掘り。
観点 5 に集中。§3.4 の **正本11-S**（portfolio-budget）必読。観点 4 は未実施可。§3.9 H は未実施可。変更しない。
```

### 4.7 性能評価のみ

```text
@docs/guide/llm-comprehensive-review-prompts.md §3・§3.6.1 に従い、性能評価レビューのみ実施せよ。
モード=read-only。スコープ=[SCOPE]（例: 本番 TOML / P0 週 / Phase Gate）。深度=標準。
観点 11 に集中し §3.9 H を必ず出力。観点 4・5 は未実施可。大規模再実行はしない。変更しない。
```

### 4.8 証跡付き（evidence 起票可）

```text
@docs/guide/llm-comprehensive-review-prompts.md §3・§7 に従い、総合レビューを実施し evidence を起票せよ。
モード=evidence-write。スコープ=[SCOPE]、深度=標準。
コードは変更しない。§7 の 1 ファイルのみ作成・更新可。
```

---

## 5. フォーカスモード（§3 の部分実行）

総合が重いときは、チャットで **観点番号またはキーワード** を指定する。Agent は §3.6 の該当行と §3.4 の関連 spec のみ深掘りし、他は B 表で **未実施（フォーカスモード）** とする。

| キーワード                                     | 観点      | 追加正本                                     |
| ---------------------------------------------- | --------- | -------------------------------------------- |
| `spec`                                         | 1, 12     | `docs/spec/glossary.md`                      |
| `arch`                                         | 2         | `docker-compose.yml`                         |
| `leak`                                         | 3         | `feature-selection-protocol.md`              |
| `prediction` / `predict` / `stage1` / `meta`   | 3, 4      | `layer1-decision-layer-spec.md`              |
| `strategy` / `portfolio` / `staking` / `kelly` | 5         | 正本 **11-S** · `optimization-design.md` §10 |
| `perf` / `performance` / `gate`                | 11        | 正本 **12-P** · `results-history` §6         |
| `api`                                          | 6         | OpenAPI 成果物があれば `frontend` 生成型     |
| `ux`                                           | 7         | §3.8                                         |
| `security`                                     | 9         | `.cursor/rules/security.mdc`                 |
| `ops`                                          | 10        | `docs/guide/operations-guide.md`             |
| `phase`                                        | 1, 11, 12 | checklist 該当節                             |

**非推奨（後方互換）**: `leak,ml` → `leak,prediction` に置き換える。

例:

```text
@docs/guide/llm-comprehensive-review-prompts.md — フォーカス=prediction。§3 準拠。read-only。変更しない。
```

---

## 6. 大規模変更時の推奨分割（同一 Cursor セッションまたは複数チャット）

```text
(1) フォーカス=spec,phase  → Blocker 解消
(2) フォーカス=arch,leak
(3) フォーカス=prediction（§4.5）→ フォーカス=strategy（§4.6）
(4) フォーカス=perf（§4.7）— Gate・週次・evidence
(5) 差分レビュー（§4.2）— 変更ファイル
(6) フォーカス=ux,security,ops
(7) §4.1 総合 — 重複排除・§3.9 H 統合・判定のみ
```

中間結果は `docs/analysis/evidence/comprehensive_review_*` に保存し、最終 (7) で `@` 参照して統合する（性能は §3.9 H をマージ）。

---

## 7. 証跡の起票（evidence-write モード時のみ）

### 7.1 保存先（正本）

| 種別                     | パス                                                              | 備考                                     |
| ------------------------ | ----------------------------------------------------------------- | ---------------------------------------- |
| **総合・Phase レビュー** | `docs/analysis/evidence/comprehensive_review_[topic]_YYYYMMDD.md` | **正本**。guide / README からリンクする  |
| **作業中ドラフト**       | `work/review/`（任意）                                            | 確定前のみ。正本確定後は evidence へ移す |

`work/review/` に置いた過去ファイルは evidence へ移行済みの場合、[`work/review/README.md`](../../work/review/README.md) のリダイレクトを参照すること。

`evidence-write` のとき、**§7.1 正本パスの 1 ファイル**を作成または更新してよい（それ以外の変更は禁止）。

- **topic**: スコープを snake_case（例: `p17_stage4`, `pr_142`, `repo_head`）
- **体裁**: `docs/analysis/evidence/P17_ux_review_20260526.md` と同型（試用環境表・チェック表・判定・follow-up）

証跡テンプレート:

```markdown
# [タイトル] — YYYY-MM-DD

## レビュー条件

| 項目           | 内容                                              |
| -------------- | ------------------------------------------------- |
| スコープ       | …                                                 |
| Git ref        | …                                                 |
| 深度           | …                                                 |
| プロンプト正本 | docs/guide/llm-comprehensive-review-prompts.md §3 |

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

**節目確定時**（Doctrine Gate・本番切替と同列）: [`docs-sync.md`](docs-sync.md) §2 — evidence に加え、必要なら `results-history` §6 と checklist を更新する。

---

## 8. 人間との役割分担

| Cursor が担う        | 人間が必ず担う             |
| -------------------- | -------------------------- |
| 正本と実装の横断突合 | 本番 DB・実オッズでの再現  |
| 差分・規約違反の検出 | 資金を賭ける Go/NoGo       |
| チェックリスト網羅   | レース当日の運用・心理判断 |
| 性能証跡と Gate 突合 | 大規模再現バッチの最終承認 |
| evidence 草案起票    | 法務・契約の最終判断       |

**原則**: Cursor の `FAIL` は差し戻し候補。`PASS` でも **§3.9 G のコマンドを人間が実行して確認**する（Agent が quality を実行していなくても省略しない）。

---

## 9. 付録 — 外部 LLM への持ち出し（任意）

Cursor 外で第三者レビューする場合のみ:

```bash
uv run python scripts/package_external_review.py --profile slim
```

zip に `.env` 等が含まれていないことを確認してから渡す。プロンプト本体は **§3 をそのまま貼る**。

---

## 10. 更新履歴

| 日付       | 内容                                                                                      |
| ---------- | ----------------------------------------------------------------------------------------- |
| 2026-05-29 | 初版（汎用プロンプト集）                                                                  |
| 2026-05-29 | Cursor 完成版プロンプトへ再構成（§3 本体・起動文・ツール手順）                            |
| 2026-06-02 | メタレビュー反映 — 重大度定義・深度別完了条件・証跡正本統一・Phase GO・指摘 ID・§1 起動文 |
| 2026-06-02 | 観点 4/5 分離（勝馬予測・馬券戦略）・観点 11 性能評価・§3.9 H・§4.5–4.7 起動文            |
| 2026-06-02 | 再レビュー反映 — 正本10/11-S/12-P ラベル・H↔F 連動・Decision 明記・PERF-7 参照修正        |
