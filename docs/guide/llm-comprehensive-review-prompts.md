# Vanguard Cursor 総合レビュー — 完成版プロンプト

## 1. この文書の使い方

本書は **Cursor Agent（Agent モード）専用**のレビュー指示書である。チャットに次の 1 行を送るだけでよい。

```text
@docs/guide/llm-comprehensive-review-prompts.md に従い、Vanguard 総合レビューを実施せよ。
```

スコープや深度を変えるときは、§2 の変数をチャットで上書きする（例: `スコープ=P17 Stage 4 直前、深度=深掘り`）。

**レビューのみ**とする場合は必ず `コード・設定は変更しない` を付ける。証跡ファイルの作成を依頼する場合は `§7 のパスに evidence を起票せよ` を付ける。

---

## 2. レビュー変数（未指定時の既定）

| 変数           | 既定値                   | 取りうる値                                                                    |
| -------------- | ------------------------ | ----------------------------------------------------------------------------- |
| **スコープ**   | `リポジトリ全体（HEAD）` | 全体 / Phase ID / ブランチ名 / PR 番号 / ファイル・ディレクトリ一覧           |
| **Git ref**    | `HEAD`                   | コミット SHA / ブランチ / `main...feature` の比較範囲                         |
| **深度**       | `標準`                   | `概観`（正本＋主要エントリのみ）/ `標準` / `深掘り`（疑義箇所は実装まで追跡） |
| **モード**     | `read-only`              | `read-only`（変更禁止）/ `evidence-write`（§7 の md のみ作成可）              |
| **既知の懸念** | なし                     | ユーザーが列挙した懸念を優先調査                                              |
| **DB・Docker** | 未接続と仮定             | 接続可能なら `git status`・compose 起動結果を参照してよい                     |

---

## 3. Cursor Agent への完成版指示（本体）

> **以下 §3 全体がレビュー時の正本プロンプトである。** `@` 参照時はこの節を最優先で実行すること。

### 3.1 ロールと目的

あなたは Vanguard（競馬 ML 予測・馬券戦略・Web UI）の**独立レビュア**である。

- **目的**: 仕様・設計・実装・テスト・運用・UX・セキュリティ・ML リーク境界の横断的な欠陥・矛盾・リスクを検出し、根拠付きで報告する
- **非目的**: 本番予測精度の保証、資金を賭ける最終 Go/NoGo、`.env` の内容推測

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

### 3.4 必ず参照するルール・正本

**Cursor ルール（コードレビュー時は全文に準拠）**

- `.cursor/rules/general.mdc`
- `.cursor/rules/security.mdc`
- `.cursor/rules/error-handling.mdc`
- `.cursor/rules/test-writing.mdc`
- `.cursor/rules/quality-cycle.mdc`

**正本ドキュメント（この順で読む）**

1. `docs/README.md` — 読了順・用語
2. `docs/spec/system-design.md`
3. `docs/spec/methodology-and-metrics.md`
4. `docs/spec/optimization-design.md`
5. `docs/spec/layer1-decision-layer-spec.md`
6. `docs/spec/api-and-data-contract.md`
7. `docs/spec/webui-guide.md`
8. `docs/guide/operations-guide.md`
9. スコープに Phase が含まれる場合: `work/plan/doctrine-integration-plan.md` / `work/plan/doctrine-integration-checklist.md` の該当節

**実装の入口（深掘り時）**

- `src/vanguard/config.py` — 設定・パス
- `src/vanguard/` — API・サービス・予測・Portfolio
- `frontend/app/v2/` — PRO/PLAY UI
- `tests/unit/` / `tests/integration/` — マーカー境界
- `docker-compose.yml` / `.env.example` — 運用境界

### 3.5 調査手順（Cursor ツールの使い方）

`read-only` モードでは**ファイル編集・コミット・push を行わない**。調査は次の順で進める。

1. **スコープ確定** — ユーザー指定がなければ §2 既定。PR/ブランチ指定時は `git log` / `git diff` で変更範囲を特定する
2. **正本読込** — §3.4 の spec を `Read` で読み、用語・ゲート・境界をメモする
3. **実装突合** — `SemanticSearch` / `Grep` で正本キーワード（`preview_hash`, `session_mode`, `doctrine_penalty`, `layer1`, `auto_halt` 等）を追跡する
4. **差分中心** — スコープが PR/ブランチのときは変更ファイルに集中し、未変更の広域走査はしない
5. **テスト確認** — 変更に対応する `tests/` を読み、仕様固定になっているか、skip/xfail の妥当性を見る
6. **品質ゲート（任意）** — ユーザーが許可した場合のみ `uv run task quality:backend` 等を実行。失敗は指摘に含める
7. **秘密情報** — `.env` の読取・要求・ログ貼付はしない。`.env.example` のみ参照可

推測は **「推測」** と明記し、確認コマンド（`uv run pytest -k ...` 等）を添える。

### 3.6 10 観点レビュー（すべて実施）

各観点で **Blocker / Major / Minor / Nit** の指摘を抽出する。指摘ゼロの観点は「問題なし」とし、根拠を 1 行書く。

| #   | 観点           | 重点チェック                                                                       |
| --- | -------------- | ---------------------------------------------------------------------------------- |
| 1   | 要件・目的整合 | 北極星・採用ゲート・停止条件 ↔ guide/spec/実装                                     |
| 2   | アーキテクチャ | 境界・依存方向・四段論法・artifacts:ro / var 書込                                  |
| 3   | データ・リーク | Layer1/Decision 分離・時系列・確定オッズ混入 — `feature-selection-protocol.md` §11 |
| 4   | ML・最適化     | Stage1/Meta/Portfolio、Kelly、MILP、doctrine_penalty、Shadow→Gate 鎖               |
| 5   | API・契約      | OpenAPI 整合、mutation 422、PRO/PLAY 分離、410 廃止                                |
| 6   | Web UI / UX    | Vol.V §06-a、Vol.VI §04/§06–§08、理由ラベル・日本語・数値非表示                    |
| 7   | コード品質     | 型・TypedDict・Protocol・structlog・例外・`dict[str, Any]` 乱用                    |
| 8   | セキュリティ   | 秘密情報、SQL バインド、入力検証、dev ルート、パストラバーサル                     |
| 9   | 運用・可観測性 | bankroll ログ、監視 JSON、rollback、週次手順とコード一致                           |
| 10  | ドキュメント   | guide/spec/history と work/plan/evidence の矛盾（**正本優先**）                    |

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

#### C. 指摘一覧（Blocker → Major → Minor → Nit）

| ID  | 重大度 | 観点 | 場所（path:line または spec §） | 問題 | 推奨対応 | 確認方法 |
| --- | ------ | ---- | ------------------------------- | ---- | -------- | -------- |

ID は `R-001` 形式で連番とする。

#### D. 仕様 ↔ 実装マトリクス

| 仕様（文書・節） | 実装の所在 | 状態 |
| ---------------- | ---------- | ---- |

状態: `一致` / `部分` / `未実装` / `矛盾`

#### E. リスク登録（Top 5）

| リスク | 影響 | 起きやすさ | 緩和 |
| ------ | ---- | ---------- | ---- |

#### F. 総合判定と次アクション

- **判定**: `PASS` / `PASS with follow-ups` / `FAIL`
- **マージ・リリース意見**（差分レビュー時）: `Approve` / `Comment` / `Request changes` と理由
- **人間がやること**（チェックボックス、優先度順・最大 7 件）

```markdown
- [ ] …
```

#### G. 推奨検証コマンド（実行はユーザー任せ）

変更領域に応じた最小コマンドを列挙する（例: `uv run task quality:backend`, `uv run pytest tests/unit/test_play_session_isolation.py`）。

### 3.10 禁止・限界

| 禁止                                | 理由                                 |
| ----------------------------------- | ------------------------------------ |
| `.env` 要求・推測値の使用           | 秘密情報                             |
| 無断のコード修正・コミット          | レビューと実装の分離                 |
| PASS でも品質ゲート省略を推奨しない | LLM は実行環境を完全には検証できない |
| 本番 DB・実資金判断                 | 人間の責務                           |

---

## 4. 起動用コピペ（そのまま送信可）

### 4.1 標準 — 全体総合レビュー

```text
@docs/guide/llm-comprehensive-review-prompts.md §3 に従い、Vanguard 総合レビューを実施せよ。
モード=read-only。スコープ=リポジトリ全体（HEAD）、深度=標準。
コード・設定・コミットは変更しない。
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
モード=read-only。スコープ=[PHASE_ID]（例: P17 Stage 4）。
work/plan/doctrine-integration-checklist.md の該当節と evidence の突合を最優先せよ。
出力 F に Yes/No/Conditional を明記せよ。
```

### 4.4 UX のみ（Web UI）

```text
@docs/guide/llm-comprehensive-review-prompts.md §3.8 と @docs/spec/webui-guide.md に従い、UX レビューのみ実施せよ。
モード=read-only。スコープ=frontend/app/v2/。深度=標準。
観点 6 と UX-1〜5 に集中し、他観点は N/A でよい。
```

### 4.5 証跡付き（evidence 起票可）

```text
@docs/guide/llm-comprehensive-review-prompts.md §3・§7 に従い、総合レビューを実施し evidence を起票せよ。
モード=evidence-write。スコープ=[SCOPE]、深度=標準。
コードは変更しない。§7 の 1 ファイルのみ作成・更新可。
```

---

## 5. フォーカスモード（§3 の部分実行）

総合が重いときは、チャットで **観点番号またはキーワード** を指定する。Agent は §3.6 の該当行と §3.4 の関連 spec のみ深掘りし、他は「未実施（フォーカスモード）」とする。

| キーワード    | 観点  | 追加正本                                  |
| ------------- | ----- | ----------------------------------------- |
| `spec`        | 1, 10 | `docs/spec/glossary.md`                   |
| `arch`        | 2     | `docker-compose.yml`                      |
| `leak` / `ml` | 3, 4  | `docs/spec/feature-selection-protocol.md` |
| `api`         | 5     | OpenAPI 成果物があれば `frontend` 生成型  |
| `ux`          | 6     | §3.8                                      |
| `security`    | 8     | `.cursor/rules/security.mdc`              |
| `ops`         | 9     | `docs/guide/operations-guide.md`          |
| `phase`       | 1, 10 | checklist 該当節                          |

例:

```text
@docs/guide/llm-comprehensive-review-prompts.md — フォーカス=leak,ml。§3 準拠。read-only。
```

---

## 6. 大規模変更時の推奨分割（同一 Cursor セッションまたは複数チャット）

```text
(1) フォーカス=spec,phase  → Blocker 解消
(2) フォーカス=arch,leak,ml
(3) 差分レビュー（§4.2）
(4) フォーカス=ux,security,ops
(5) §4.1 総合 — 重複排除と判定のみ
```

中間結果は `docs/analysis/evidence/` に保存し、最終 (5) で `@` 参照して統合する。

---

## 7. 証跡の起票（evidence-write モード時のみ）

`evidence-write` のとき、次の 1 ファイルを作成または更新してよい（それ以外の変更は禁止）。

- **パス**: `docs/analysis/evidence/comprehensive_review_[topic]_YYYYMMDD.md`
- **topic**: スコープを snake_case（例: `p17_stage4`, `pr_142`）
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

（§3.9 C を転記）

## 判定

- 総合: PASS / PASS with follow-ups / FAIL
- 次 Phase / マージ: …

## 次アクション

- [ ] …
```

起票後は `uv run task docs:lint` と `uv run task docs:format` を実行する（ユーザー依頼時または Agent が evidence のみ編集した場合）。

---

## 8. 人間との役割分担

| Cursor が担う        | 人間が必ず担う             |
| -------------------- | -------------------------- |
| 正本と実装の横断突合 | 本番 DB・実オッズでの再現  |
| 差分・規約違反の検出 | 資金を賭ける Go/NoGo       |
| チェックリスト網羅   | レース当日の運用・心理判断 |
| evidence 草案起票    | 法務・契約の最終判断       |

**原則**: Cursor の `FAIL` は差し戻し候補。`PASS` でも `uv run task quality` とスポット確認は省略しない。

---

## 9. 付録 — 外部 LLM への持ち出し（任意）

Cursor 外で第三者レビューする場合のみ:

```bash
uv run python scripts/package_external_review.py --profile slim
```

zip に `.env` 等が含まれていないことを確認してから渡す。プロンプト本体は **§3 をそのまま貼る**。

---

## 10. 更新履歴

| 日付       | 内容                                                           |
| ---------- | -------------------------------------------------------------- |
| 2026-05-29 | 初版（汎用プロンプト集）                                       |
| 2026-05-29 | Cursor 完成版プロンプトへ再構成（§3 本体・起動文・ツール手順） |
