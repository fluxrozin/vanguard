# Cursor Rules Review

対象: `8557b64` 同梱の `.cursor/rules/*.mdc`（13 ファイル）+ ルート `.cursorrules`。モード=read-only、ファイル変更なし。参照した正本は同梱 docs（`docs/spec/*`、`docs/guide/docs-sync.md`、`docs/prompts/llm-comprehensive-review-prompts.md`）、`README.md`、`.github/workflows/ci.yml`、`frontend/src` 実ファイルである。**注意**: 本 ZIP（profile=code）には `docs/guide/development-posture.md`・`docs/overview/`・`docs/doctrine/` が含まれないため、それらを正本とする記述の真偽は「未確認」と明記する。

## A. 総合判定

**FAIL**（Cursor ルール単体としての監査結果）

理由は 2 点である。第一に、常時適用ルールが宣言する「本番運用なし・Gate を完了条件にしない」という開発姿勢が、リポジトリ内の本番昇格コード・実購入レーン・main 直結 CD と无防備に同居しており、採用ゲート無効化を Cursor に正当化させうる（CR-B1）。第二に、Vanguard の生命線であるドメイン不変条件（リーク禁止、EV/Kelly/MILP の固定、採用ゲート、auto_halt の意味論）を守らせる Cursor ルールが**一つも存在しない**（CR-B2）。文体・品質系ルールは充実しているが、壊れたら一番痛い場所に柵がない状態である。

## B. Blocker / Major / Minor / Nit

### CR-B1（Blocker）開発姿勢「本番運用なし」の常時適用が、採用ゲート無効化と本番系コードの無警告変更を正当化しうる

- **該当ファイル**: `.cursor/rules/general.mdc`（「開発姿勢（2026-06-08）: 本番運用なし — 週次 P0-A · 層 A · Gate による本番昇格は不要」）、`.cursor/rules/docs-sync.mdc`（「2026-06-09 時点で本番運用なし」「本番運用なし時 — 週次 P0 · Gate を完了条件にしない」「P0-A · 層 A · Gate · Release B 実運用は開発ブロッカーにしない」）
- **問題の内容**: (1) 正本とされる `docs/guide/development-posture.md` は本 ZIP に存在せず、ルール本文だけが「Gate 不要」を常時主張する。(2) 同じ姿勢宣言が 2 ファイルに重複し、日付が既に食い違っている（06-08 vs 06-09）— 重複が drift する実証である。(3) 一方でリポジトリには `src/vanguard/analysis/phase_t_u_production_promotion.py`、`src/vanguard/release_b/live_micro_activation.py`（実資金少額レーン）、`.github/workflows/cd.yml`（main push で NAS へ自動デプロイ）が現存する。「本番運用なし」が常時適用される限り、Cursor は本番経路のコード（circuit breaker、auto_halt、live_micro、portfolio prod overlay）を「どうせ動いていない」前提で緩く扱う判断を**ルール準拠のまま**行える。
- **なぜ危険か**: adoption gate 未達のプリセットを「Gate は完了条件でない」を根拠に本番候補 TOML へ反映する、circuit breaker の閾値を検証なしに変更する、といった操作がルール上ブロックされない。main へのコミットは CD で即デプロイされるため、「本番運用なし」の認識のまま実環境が変わる。これは採用判定無効化・資金毀損に直結する構造である（実害の有無は運用実態に依存し未確認だが、ルール設計としては Blocker）。
- **推奨修正**: 姿勢宣言はルール本文から削り、`development-posture.md` への参照 1 行＋「**姿勢に関わらず守る不変条件**（Gate 未達を本番候補にしない・本番 TOML / `.env` / live_micro / CD 対象ブランチは明示承認なしに変更しない）」を常時適用で残す。日付つき状態は単一正本にのみ書く。
- **最小確認方法**: `grep -rn "本番運用なし" .cursor/` が 0 件（または正本参照 1 件のみ）になること。`general.mdc` と `docs-sync.mdc` の姿勢記述の日付差が解消されること。

### CR-B2（Blocker）ドメイン不変条件を守らせるルールが全欠落

- **該当ファイル**: `.cursor/rules/` 全体（不在の指摘）
- **問題の内容**: 13 ファイル中、データリーク禁止・banned feature guard・Layer 責務分離・EV 式・Kelly/MILP/100 円丸め順序・払戻計算・adoption gate・auto_halt 意味論に触れるルールが **0 件**である（`grep -rn "banned\|Kelly\|MILP\|auto_halt\|リーク"` で実体的ヒットなし。`plain-language-responses.mdc` の「リークがある→未来の結果が混ざっている」は言い換え例にすぎない）。不変条件の正本は spec 側に存在する（例: `docs/spec/layer1-decision-layer-spec.md` §2.2 の禁止列表・`banned_feature_columns.json`、`docs/spec/optimization-design.md` §9.2 分数 Kelly・「順序固定」・100 円丸め・type_cap 構造）が、Cursor がコード編集時にそれらへ誘導される仕組みがない。
- **なぜ危険か**: Cursor が `features.py` に市場由来列を足す、`milp_selector.py` の丸め順序を「リファクタ」する、`banned_feature_columns.json` から列を外してテストを通す、といった変更を行っても、文体・型ヒント・品質サイクルのルールはすべて満たせてしまう。評価妥当性と資金管理の破壊が「規約準拠」で起こりうる。
- **推奨修正**: §G の不足ルール群（data-leak-guard / betting-math-invariants / adoption-gate / ops-safety 等）を追加する。
- **最小確認方法**: 追加後、`grep -l "banned_feature_columns" .cursor/rules/` が 1 件以上。`src/vanguard/analysis/features.py` を開いた際にリーク禁止ルールが glob で attach されること。

### CR-M1（Major）常時適用 `general.mdc` のプロジェクト記述が古く、存在しない「LLM 補助予測」アーキテクチャを刷り込む

- **該当ファイル**: `.cursor/rules/general.mdc`（「ML…と LLM による補助予測を併用して…策定することを主目的とする」）、`.cursor/rules/docstring.mdc`（例がすべて LLM 予測: 「LLM を活用したレース結果の予測」「PredictionError: LLM の推論に失敗した場合」）、`.cursor/rules/test-writing.mdc`（`mocker.patch("vanguard.predictor.call_llm", ...)`）、`.cursor/rules/test-fixture.mdc`（`mock_llm_client`）
- **問題の内容**: `grep -rn "call_llm\|predictor" src/vanguard --include="*.py"` は 0 件。`vanguard.predictor` モジュールは存在せず、README は「機械学習による定量予測と馬券購入戦略の最適化」とだけ定義する。常時適用ルールと例示が README（および実装）と矛盾している。
- **なぜ危険か**: Cursor が「LLM 予測は本システムの主要素」と誤認し、存在しないモジュールを scaffold する、Stage1/Meta の責務に LLM 呼び出しを混ぜる、実在しないパスをパッチするテストを書く、といった誤誘導が起こる。アーキテクチャ理解の汚染は文体規約より実害が大きい。
- **推奨修正**: `general.mdc` のプロジェクト概要を README と同文に揃える。docstring / test 系ルールの例を実在ドメイン（例: `RaceRepository.fetch_by_id`、`tactic_stake_policy`）に差し替える。
- **最小確認方法**: `grep -rn "LLM\|call_llm" .cursor/rules/` の残存が意図的な箇所のみになること。

### CR-M2（Major）`plain-language-docs.mdc` が `docs/spec`（契約正本）にも「平易さ最優先」を適用する

- **該当ファイル**: `.cursor/rules/plain-language-docs.mdc`（globs `**/*.md`、読者表で「guide / spec → 平易さ **最優先** — 中学生でも要点が分かる」、全 md に「要点ブロック必須」「1 文 35 字以内」「専門用語は付録へ」）
- **問題の内容**: `docs/spec/api-and-data-contract.md`（908 行、要点ブロックなしの契約文書）等を次に編集した瞬間、本ルールが attach し、契約文書の再構成（要点ブロック挿入・35 字分割・専門用語の付録退避）を要求する。契約 spec は厳密さが正であり、平易化の過程でフィールド名・型・順序保証などの精密性が落ちるリスクがある。`badge-ui-copy.mdc` が参照する §9.9.7 のような節番号ベースの相互参照も、平易化リライトで壊れうる。
- **なぜ危険か**: 「ドキュメント更新を優先して実装不整合を隠す」型の事故の温床になる。spec が読みやすく書き換わる一方で契約の正確性が劣化しても、docs lint は通る。
- **推奨修正**: 読者表の「guide / spec」を分割し、`docs/spec/**` は「正確性最優先・要点ブロック任意・用語言い換えは冒頭 1 回」に緩和する。または globs から `docs/spec/**` を除外し spec 専用ルールを別建てする。
- **最小確認方法**: 修正後の読者表で spec 行の平易さが「最優先」でなくなっていること。

### CR-M3（Major）`plain-language-responses.mdc`（常時適用）の数値制約が、レビュー・監査出力の精密性要件と衝突する

- **該当ファイル**: `.cursor/rules/plain-language-responses.mdc`（「1 文 35 字以内」「専門用語 1 段落 1 語」「内部名 1 段落 1 個」「読者の行動に関係ない内部名・ファイルパス・節番号を本文から削る」、最優先宣言つき）vs `docs/prompts/llm-comprehensive-review-prompts.md` §3.9（出力フォーマット厳守、根拠ファイル・関数名・行番号の提示が前提）
- **問題の内容**: レビュー正本は「根拠ファイル・関数・行番号を必ず示せ」を要求するが、常時適用の文体ルールは「ファイルパスを主語にした文は禁止」「内部名は 1 段落 1 個」「他ルールより本規約が優先」と宣言する。優先順位が両正本で逆向きに「最優先」を主張しており、Cursor がレビュー時にどちらへ従うか不定である。
- **なぜ危険か**: 監査出力から根拠（パス・関数名・数値）が間引かれ、検証可能性が落ちる。逆に prompts に従えば文体ルール違反となり、Cursor が出力を二重に書き直して劣化する。アルゴリズム監査・リーク調査という最も精密性が要る場面で品質が下がる。
- **推奨修正**: `plain-language-responses.mdc` に適用除外を 1 節追加する — 「レビュー・監査・evidence 起票で出力フォーマット正本（`llm-comprehensive-review-prompts.md` §3.9）が指定されている場合は、根拠の精密性（パス・関数・行番号）を優先し、本規約は要約部にのみ適用する」。
- **最小確認方法**: 両ファイルの「最優先」宣言の優先関係が一意に読めること。

### CR-M4（Major）長時間処理・本番 DB・デプロイに関する禁止操作ルールが存在しない

- **該当ファイル**: `.cursor/rules/` 全体（不在の指摘）。関連事実: `general.mdc` は「定型タスクは `uv run task <name>`」と推奨し、`pyproject.toml` の taskipy には週次パイプライン・バックテスト系タスクが多数定義される（例: `analysis:ensemble-three-leg-pipeline`、行 214）。`quality-cycle.mdc` は「通常の `uv run task test` では結合テストも含めて実行される」と明記し、結合テストは実 DB 接続を想定する（`test-writing.mdc` 結合テスト節）。CD は main push で自動デプロイ（`.github/workflows/cd.yml`）。
- **問題の内容**: Cursor が品質サイクル遵守の名目で実 DB 接続を要するテストや長時間 analysis タスクを起動すること、`alembic_app/` のマイグレーションを生成・適用すること、main へ push して NAS デプロイを発火させることを抑止する記述がどこにもない。
- **なぜ危険か**: 本レビュー指示の「長時間処理や本番DB操作をCursorが勝手に実行しうる記述がないか」に対し、抑止が**ない**だけでなく、常時適用の品質サイクルが「編集のたびに test を回し切れ」と実行を**促進**している。DB 汚染・予期せぬデプロイ・無駄な長時間ジョブのリスクがある。
- **推奨修正**: §G の `ops-safety.mdc`（alwaysApply: true、短文）を追加し、「実 DB への書き込み・migration 適用・`analysis:*` 長時間タスク・main への push・`.env` 読取は、ユーザーの明示指示なしに実行しない。test は既定で `-m "not integration"`」を定める。
- **最小確認方法**: ルール追加後、`quality-cycle.mdc` のテスト節に integration 除外の既定が反映されていること。

### CR-m1（Minor）API 契約同期トリガーが docs 編集時にしか attach しない

- **該当ファイル**: `.cursor/rules/docs-sync.mdc`（globs `docs/**/*.md`, `README.md`。本文に「API 契約変更 → `api-and-data-contract` · OpenAPI export · frontend types」）
- **問題の内容**: API 契約同期の指示が docs glob のルール内にあるため、Cursor が `src/vanguard/api/routes/*.py` を編集する場面（最も同期が必要な瞬間）ではこのルールが attach しない。`quality-cycle.mdc`（常時適用）の「関連タスク」節と CI の `api-schema-sync` job（`ci.yml` 行 98–139）が後段で検出するため Blocker ではないが、検出が CI まで遅延する。
- **推奨修正**: §G の `api-contract-sync.mdc`（globs: `src/vanguard/api/**`, `src/vanguard/api/schemas/**`, `frontend/src/lib/*api*.ts`）を追加する。
- **最小確認方法**: routes 編集時に export → 型生成 → spec 更新の 3 点を促すルールが attach すること。

### CR-m2（Minor）`dashboard-ui-copy.mdc` の globs がプレフィックス列挙で、対象外のユーザー向け UI が残る

- **該当ファイル**: `.cursor/rules/dashboard-ui-copy.mdc`
- **問題の内容**: globs は `v2-pro-*` 等 10 プレフィックスの列挙だが、ユーザー可視文言を持つコンポーネントはほかにも存在する（例: `frontend/src/components/prediction-result-card.tsx`、`race-card-table.tsx`、`components/v2/` の非列挙ファイル群 — v2 配下は 67 ファイル）。正本 `webui-guide.md` §9.12 は画面全体の規範を主張しており、glob の網が仕様より狭い。
- **推奨修正**: `frontend/src/components/**/*.tsx` + `frontend/src/constants/**` へ広げ、対象外（`*.stories.tsx`、`DevInternalMetricsPanel`）を本文の除外節で示す方式に変える。
- **最小確認方法**: `prediction-result-card.tsx` 編集時に本ルールが attach すること。

### CR-m3（Minor）`overview-docs.mdc` の対象・参照正本が本パッケージに存在しない

- **該当ファイル**: `.cursor/rules/overview-docs.mdc`（globs `docs/overview/**`、本文が `docs/overview/README.md`・`development-posture.md`・`vanguard_overview.html` を参照）
- **問題の内容**: 対象ディレクトリも参照先も ZIP に不在（profile=code の除外による可能性が高い。リポジトリ実体での存在は**未確認**）。本パッケージ単体では死にルールであり、参照整合の検証ができない。
- **推奨修正**: 次回 docs プロファイル zip での突合を推奨。リポジトリ実体に `docs/overview/` がなければルールごと整理する。
- **最小確認方法**: profile=standard または docs の zip で `docs/overview/README.md` の存在確認。

### CR-m4（Minor）旧 `.cursorrules` と `general.mdc` の重複（である調規約）・見出し不整合

- **該当ファイル**: `.cursorrules`（見出しは「# Role & Objective」だが内容はコミットメッセージ規則と文体のみ）、`.cursor/rules/general.mdc`
- **問題の内容**: である調の規定が両方にあり、現状は矛盾していないが、CR-B1 と同型の「重複 → drift」リスクを抱える。見出し「Role & Objective」と中身（コミット規則）も不一致。コミットメッセージ規則は `.mdc` 体系の外にあり、改廃時に見落とされやすい。
- **推奨修正**: コミット規則を `.cursor/rules/commit-message.mdc`（alwaysApply: true、短文）へ移し、`.cursorrules` は廃止または `.mdc` 群へのポインタのみとする。
- **最小確認方法**: 文体規定の定義箇所が 1 か所になること。

### CR-n1（Nit）`quality-cycle.mdc` のチェック対象に ZIP 外パスが残る

`scripts/`、`docs/doctrine/**/*.html`、`.crossnote/**` を参照するが本 ZIP には不在（profile 除外。リポジトリ実体は未確認）。実害なし。

### CR-n2（Nit）`plain-language-docs.mdc` の「要点ブロック必須」を `.mdc` 自身が満たしていない

globs は `**/*.mdc` を含むが、13 ルールのいずれにも要点ブロックがない。自己適用すると全ルールが違反となる。`.mdc` を要点ブロック必須の対象外と明記するのが簡明である。

### CR-n3（Nit）`docstring.mdc` の globs `"**/*.py"` が tests/ にも適用され、test 系ルールと重畳する

矛盾はしないが、テスト関数 docstring の規定が `test-writing.mdc` と二重になる。`src/**/*.py` へ絞ってよい。

## C. ルール別レビュー表

| ファイル                       | intended scope            | actual scope                | activation  | 問題                                                                                    | 影響                               | 推奨修正                                 | 優先度 |
| ------------------------------ | ------------------------- | --------------------------- | ----------- | --------------------------------------------------------------------------------------- | ---------------------------------- | ---------------------------------------- | ------ |
| `general.mdc`                  | プロジェクト全般          | 全コンテキスト              | alwaysApply | 開発姿勢の常時宣言（CR-B1）、LLM 補助予測の古い記述（CR-M1）                            | 採用ゲート軽視・アーキテクチャ誤認 | 姿勢は正本参照化、概要を README と同期   | 最高   |
| `security.mdc`                 | 機密・SQL・依存・入力検証 | 全コンテキスト              | alwaysApply | 大きな問題なし。auth(HMAC/JTI) 固有の規約は範囲外                                       | —                                  | 現状維持。認証系は別ルール検討           | 低     |
| `quality-cycle.mdc`            | 品質サイクル              | 全コンテキスト              | alwaysApply | integration を含む test 実行を常時要求（CR-M4 関連）。根本療法節は良い                  | DB 依存テストの無差別実行圧        | 既定を `-m "not integration"` に         | 中     |
| `plain-language-responses.mdc` | AI 回答文体               | 全コンテキスト              | alwaysApply | 「最優先」宣言がレビュー正本 §3.9 と衝突（CR-M3）                                       | 監査出力の根拠が間引かれる         | レビュー時の適用除外を明記               | 高     |
| `plain-language-docs.mdc`      | 全 md/mdc の平易化        | `**/*.md`, `**/*.mdc`       | glob        | spec 契約文書に平易さ最優先を適用（CR-M2）、.mdc 自己違反（CR-n2）                      | 契約精密性の劣化                   | spec を除外/緩和                         | 高     |
| `docs-sync.mdc`                | docs 同期トリガー         | `docs/**/*.md`, `README.md` | glob        | 姿勢宣言の重複・日付不一致（CR-B1）、API 同期トリガーの activation 不足（CR-m1）        | 採用判定無効化・契約遅延検出       | 姿勢を正本参照化、API 同期は専用ルールへ | 最高   |
| `docstring.mdc`                | docstring 規約            | `**/*.py`                   | glob        | 例が LLM 予測ベース（CR-M1）、glob 過広（CR-n3)                                         | 誤った scaffold 誘発               | 例の差し替え、`src/**` へ                | 中     |
| `error-handling.mdc`           | 例外設計                  | `src/**/*.py`               | glob        | 問題なし。scripts/（ZIP 外）は対象外                                                    | —                                  | scripts を含めるか検討                   | 低     |
| `test-writing.mdc`             | テスト規約                | `tests/**/*.py`             | glob        | `vanguard.predictor.call_llm` の実在しない例（CR-M1）。skip 抑止は quality-cycle 側のみ | 存在しないパスのモック誘発         | 例の差し替え                             | 中     |
| `test-fixture.mdc`             | fixture 規約              | `tests/**/*.py`             | glob        | `mock_llm_client` 例（CR-M1）以外は良好                                                 | 軽微                               | 例の差し替え                             | 低     |
| `overview-docs.mdc`            | docs/overview 執筆        | `docs/overview/**`          | glob        | 対象・正本が本 ZIP に不在（CR-m3、未確認）                                              | 検証不能                           | docs profile で再監査                    | 低     |
| `badge-ui-copy.mdc`            | Badge 文言                | 列挙 glob                   | glob        | globs は実ファイルに一致（`badge.tsx`・`vg-state-badge.ts` 等、存在確認済み）。問題なし | —                                  | 現状維持                                 | 低     |
| `dashboard-ui-copy.mdc`        | ダッシュボード文言        | プレフィックス列挙          | glob        | 網が仕様（§9.12 全画面規範）より狭い（CR-m2）                                           | 新規 UI の規約逸脱                 | glob 拡大+除外節                         | 中     |
| `.cursorrules`                 | コミット規則・文体        | 全コンテキスト              | legacy      | 重複・見出し不一致（CR-m4）                                                             | drift リスク                       | `.mdc` へ移行                            | 低     |

## D. alwaysApply 監査

| ルール                         | 妥当性       | 評価                                                                                                                                                                                                                                  |
| ------------------------------ | ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `general.mdc`                  | 条件つき妥当 | 技術スタック・コマンド規約の常時適用は適切。ただし「開発姿勢」「LLM 併用」という**時点依存・誤りの記述**を常時適用に同居させている点が不適切（CR-B1/M1）。常時適用ルールは「腐らない内容」に限定すべきである                          |
| `security.mdc`                 | 妥当         | 内容は普遍的（機密・SQL・検証）。常時適用が正しい                                                                                                                                                                                     |
| `quality-cycle.mdc`            | 概ね妥当     | 重いが「編集→検証」の徹底は本プロジェクトに合う。ただし「すべてのチェックが通るまで繰り返す」+ integration 込み test の常時要求は、DB 不在環境での skip 濫用圧になりうる。最小実行の既定を unit に絞る修正を推奨（CR-M4）             |
| `plain-language-responses.mdc` | 過剰         | 文体ルールとしては良質だが、「他ルールより本規約が優先」を**無条件**で常時適用するのは過剰。レビュー・監査・spec 編集という精密性必須の文脈で適用除外がないため、CR-M3 の衝突を生む。常時適用は維持しつつ優先順位の例外節を必須とする |

`alwaysApply: true` は 4/13 で件数自体は健全である。問題は件数ではなく、**時点依存情報（開発姿勢）と無条件最優先宣言**が常時適用に含まれている質の問題である。

## E. globs 監査

| ルール                                  | globs                       | 実ファイルとの一致                                                                                                                          | 評価                                                                                                      |
| --------------------------------------- | --------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| `plain-language-docs.mdc`               | `**/*.md`, `**/*.mdc`       | 一致（過広）                                                                                                                                | `docs/spec/**` を含むのが問題（CR-M2）。`README.md`・`.cursor/rules/**` も対象になり自己適用矛盾（CR-n2） |
| `docs-sync.mdc`                         | `docs/**/*.md`, `README.md` | 一致                                                                                                                                        | 妥当。ただし本文の API 同期トリガーは src 編集時に効かない（CR-m1）                                       |
| `docstring.mdc`                         | `**/*.py`                   | 一致（過広）                                                                                                                                | tests/ と重畳（CR-n3）。`src/**/*.py` 推奨                                                                |
| `error-handling.mdc`                    | `src/**/*.py`               | 一致                                                                                                                                        | 妥当。scripts/（ZIP 外・未確認）が対象外な点のみ留意                                                      |
| `test-writing.mdc` / `test-fixture.mdc` | `tests/**/*.py`             | 一致                                                                                                                                        | 妥当                                                                                                      |
| `overview-docs.mdc`                     | `docs/overview/**`          | **対象不在**（ZIP 内）                                                                                                                      | 本 ZIP では死にルール。リポジトリ実体は未確認（CR-m3）                                                    |
| `badge-ui-copy.mdc`                     | 6 パターン列挙              | 全パターン実在確認済み（`badge.tsx`、`*badge*.tsx` 4 件、`shrink-phase-indicator.tsx`、`*-labels.ts`、`v2-shrink.ts`、`vg-state-badge.ts`） | 妥当                                                                                                      |
| `dashboard-ui-copy.mdc`                 | 16 パターン列挙             | 列挙分は実在確認済み                                                                                                                        | 列挙方式ゆえ非列挙のユーザー向け UI（`prediction-result-card.tsx` 等）が漏れる（CR-m2）                   |

**抜けの総括**: `src/vanguard/analysis/**`（予測・戦略の中核）、`src/vanguard/api/**`（契約）、`alembic_app/**`（migration）、`configs/**`（本番 TOML・banned JSON）に attach するルールが**一つもない**。文体 > ドメインという適用範囲の逆転が本ルールセット最大の構造問題である（CR-B2）。

## F. ルール間矛盾

| 組み合わせ                                                                                  | 矛盾の内容                                                                                               | 深刻度             |
| ------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------- | ------------------ |
| `general.mdc` ↔ `docs-sync.mdc`                                                             | 開発姿勢の日付不一致（2026-06-08 vs 2026-06-09）。同一事実の二重定義が既に drift している                | 高（CR-B1 の一部） |
| `general.mdc` ↔ `README.md`（リポジトリ正本）                                               | 「LLM による補助予測を併用」vs「機械学習による定量予測」。プロジェクト定義レベルの食い違い               | 高（CR-M1）        |
| `plain-language-responses.mdc` ↔ `docs/prompts/llm-comprehensive-review-prompts.md`         | 双方が「最優先・厳守」を主張（文体の平易化・内部名削除 vs 根拠パス・関数・行番号必須）。優先順位が未定義 | 高（CR-M3）        |
| `plain-language-docs.mdc` ↔ `docs/spec` の既存様式                                          | spec は要点ブロックなし・厳密記述で書かれており、ルール適用時に契約文書の全面再構成を要求してしまう      | 中（CR-M2）        |
| `plain-language-docs.mdc` ↔ 自身（`**/*.mdc` 対象）                                         | 全 `.mdc` が要点ブロック必須に違反                                                                       | 低（CR-n2）        |
| `quality-cycle.mdc`（test 全件実行）↔ `test-writing.mdc`（integration は DB 依存・skip 可） | 矛盾ではないが、DB 不在環境で「通るまで繰り返す」圧と skip 許容が組み合わさり、skip 濫用の抜け道になる   | 中                 |
| `docstring.mdc`・`test-writing.mdc` の例示 ↔ 実コードベース                                 | 実在しない `vanguard.predictor.call_llm` を規範例として提示                                              | 中（CR-M1）        |

「平易な説明」ルール群そのものは UI 文言・overview に限れば優れた設計である。問題は**契約 spec とレビュー出力にまで無差別に最優先を主張する**射程設定にある。UI 文言（`dashboard-ui-copy.mdc`・`badge-ui-copy.mdc`）への波及は §9.9.7 / §9.12.9 と整合しており適切。docstring への波及はない（docstring.mdc は日本語・Google スタイルのみ規定）ことを確認した。

## G. 不足している `.mdc` 提案

優先度順。frontmatter 案と本文要約を示す。

### G-1. `data-leak-guard.mdc`（最優先）

```yaml
---
description: データリーク禁止 — Layer1 純粋性・banned feature guard・時点整合の不変条件
globs:
  - "src/vanguard/analysis/**/*.py"
  - "src/vanguard/services/realtime_features.py"
  - "src/vanguard/services/meta_live_features.py"
  - "configs/layer1_pure/**"
alwaysApply: false
---
```

本文要約: Layer1 に市場由来列（オッズ・人気・implied_prob）、確定結果・払戻由来の特徴を**追加しない**。`configs/layer1_pure/banned_feature_columns.json` への列追加は可・**削除は明示承認必須**。`layer1_pure_guard` / `oof_odds_contract` / `text_leak_auditor` の呼び出しを迂回・無効化する変更を禁止。特徴量追加時は「レース発走前にその値が確定しているか」を docstring に明記。正本: `docs/spec/layer1-decision-layer-spec.md` §2.2、`odds-time-pipeline-design.md`。

### G-2. `betting-math-invariants.mdc`

```yaml
---
description: EV・Kelly・MILP・100円丸め・払戻計算の固定仕様（変更は spec 改訂が先）
globs:
  - "src/vanguard/analysis/ev_strategy.py"
  - "src/vanguard/analysis/milp_selector.py"
  - "src/vanguard/analysis/portfolio_optimizer.py"
  - "src/vanguard/analysis/portfolio_simulator.py"
  - "src/vanguard/analysis/tactic_stake_policy.py"
  - "src/vanguard/analysis/settlement_refund.py"
  - "src/vanguard/analysis/single_race_backtest_settlement.py"
  - "src/vanguard/analysis/bankroll_update.py"
---
```

本文要約: EV 定義（pred_proba × capped_odds × alpha − 1）と、オッズ確認 → EV ゲート → Kelly → MILP →100 円丸め → 予算縮小 → 払戻の**順序は固定**（正本: `optimization-design.md` §9・「順序固定」表・§ 券別上限と 100 円単位）。リファクタで式・順序・丸め位置を変えない。変更が必要な場合は spec 改訂 → テスト固定 → 実装の順。type_cap < 100 円の構造的 0 行など既知の仕様挙動を「バグ修正」しない。

### G-3. `adoption-gate.mdc`

```yaml
---
description: 採用ゲート — gate 未達成果物を本番候補・本番 TOML に昇格させない
globs:
  - "configs/portfolio/**"
  - "src/vanguard/analysis/phase_*_promotion*.py"
  - "src/vanguard/analysis/*gate*.py"
  - "src/vanguard/analysis/v31_production_*.py"
---
```

本文要約: 開発姿勢（本番運用の有無）に**関わらず**、gate 判定ロジックの閾値緩和・スキップ・「とりあえず prod TOML へ反映」を禁止。`portfolio_prod_*.toml` と shadow 系 TOML の用途を混同しない。昇格系スクリプトの判定条件変更は evidence 起票とセット。

### G-4. `ops-safety.mdc`（alwaysApply: true・短文）

```yaml
---
description: 禁止操作 — 本番DB書込・migration適用・長時間ジョブ・デプロイ発火・.env
alwaysApply: true
---
```

本文要約: 明示指示なしに (1) 実 DB への書込・`alembic upgrade` 実行、(2) `analysis:*` 等の長時間タスク・バックテスト・学習・Optuna、(3) main への push / merge（CD が NAS へ自動デプロイするため）、(4) `.env` の読取・出力、(5) auto_halt / circuit breaker の状態・閾値の直接変更を行わない。auto_halt は停止判定専用であり、staking_mode・tactic の切替手段として使わない。テストは既定で `-m "not integration"`。

### G-5. `layer-responsibility.mdc`

```yaml
---
description: Stage1 / Meta / Portfolio / Decision の責務分離
globs:
  - "src/vanguard/analysis/**/*.py"
  - "src/vanguard/services/inference_engine.py"
  - "src/vanguard/services/meta_inference_engine.py"
  - "src/vanguard/services/tactical_policy.py"
---
```

本文要約: 勝馬予測（確率を出す）と購入戦略（何をいくら買うか）を同一関数・同一モジュールに混ぜない。Stage1 出力に賭け金概念を持ち込まない。Decision 層から Layer1 学習へ特徴を逆流させない（v0.2 系の Layer1 学習禁止 — `layer1-decision-layer-spec.md` §2.2)。

### G-6. `api-contract-sync.mdc`

```yaml
---
description: API 契約同期 — routes/schemas 変更時の OpenAPI export・frontend 型生成・spec 更新
globs:
  - "src/vanguard/api/**"
  - "frontend/src/lib/*api*.ts"
---
```

本文要約: routes / schemas 変更時は `uv run task api:export-openapi` → `npm --prefix frontend run types:generate:api` → `docs/spec/api-and-data-contract.md` 更新を 1 セットで行う（CI `api-schema-sync` と同等）。後方非互換変更は `api/deprecation.py` の手順に従う。

### G-7. `db-migration.mdc`

```yaml
---
description: alembic_app マイグレーション規約（生成・命名・適用は指示時のみ）
globs:
  - "alembic_app/**"
  - "src/vanguard/app_db/**"
---
```

本文要約: migration の自動適用禁止（生成と適用を分離）。既存 revision の書き換え禁止・新 revision 追加のみ。`docker/app-db/init.sql` と alembic の整合を変更時に確認。

### G-8. `test-minimum.mdc`（test-writing への追補でも可）

本文要約: 仕様変更を伴う修正は「テストで仕様を固定 → 実装」の順（quality-cycle の根本療法を test 側にも明記）。金額・確率・払戻のテストは**値の等値アサーション**を基本とし、`IsPositiveInt` 等の型レベル検証だけで済ませない。skip / xfail には理由と issue 参照を必須とする。リーク回帰（`test_layer1_pure_guard.py`、`test_meta_model_odds_leak_filter.py`、`test_model_oof_inner_splits.py`）と精算系テストの削除・弱体化を禁止。

## H. Cursor ルール起因で起こりうる危険な誤実装トップ5

1. **Gate 未達プリセットの本番候補化**: `docs-sync.mdc`「週次 P0 · Gate を完了条件にしない」+ `general.mdc`「本番昇格は不要」を根拠に、Cursor が adoption gate の判定を省略・緩和したまま `configs/portfolio/portfolio_prod_*.toml` や昇格スクリプトを更新する。CD が main push で自動デプロイするため、認識上「本番なし」のまま実環境へ反映される（CR-B1 + CR-M4）。
2. **リーク特徴の混入が無検知で通る**: `features.py` や realtime 特徴量に市場由来・結果由来列を追加しても、attach するルールは docstring と型ヒントの規約のみ。banned JSON の編集にもルールがなく、「テストを通すため banned リストから列を外す」操作すら規約違反にならない（CR-B2）。評価が実際より良く見え、誤った昇格判断の根拠になる。
3. **Kelly / MILP / 丸め順序の「善意のリファクタ」**: 順序固定・100 円丸め位置・type_cap の構造的 0 行といった仕様挙動を守らせるルールがないため、Cursor が可読性向上の名目で計算順序を入れ替え、賭け金・予算消化が静かに変わる。テストが等値でなく構造検証（dirty-equals）中心に書かれた場合、回帰を素通りする（CR-B2 + G-8）。
4. **監査・evidence 出力の根拠消失**: `plain-language-responses.mdc` の「内部名・パス・節番号を本文から削る」「最優先」が、リーク調査やレビュー結果の報告から根拠（ファイル・関数・行番号・生値）を間引く方向に働く。検証可能性が落ち、誤判定が後から追跡できなくなる（CR-M3）。spec への平易化適用（CR-M2）が重なると、契約正本の精密性も同時に劣化する。
5. **実在しない LLM 予測経路の scaffold**: 常時適用の `general.mdc` と docstring / test 規約の例示がそろって「LLM 補助予測」を規範として提示するため、Cursor が `vanguard.predictor` 系モジュールや LLM 呼び出しを新設し、Stage1（過去データのみ）/ Meta の責務境界に発走前確定でない情報経路を持ち込む足場を作る（CR-M1 + G-5）。

---

**未確認事項の明示**: `docs/guide/development-posture.md`・`docs/overview/`・`scripts/`・`docs/doctrine/` はリポジトリ実体に存在する可能性が高いが本 ZIP（profile=code）に含まれず、内容は未確認である。CR-B1 / CR-m3 / CR-n1 の最終確定には profile=standard または docs の zip での再突合を要する。
