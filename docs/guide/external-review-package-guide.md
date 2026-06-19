# 外部レビュー用 zip パッケージ — 使い方と仕様

## 要点

- **この文書の目的**: 外部 LLM に渡すレビュー用 zip の作り方と、プロファイルの選び方を説明する。
- **読者が取る判断**: 全体監査なら `full` + **§10（00→09）**。一部だけ見るなら `code` / `perf` / `ux` 等 + §9.3 の推奨節。
- **いま関係あること**: `full` の推奨手順は **§10 のみ**（§4.0/§4.1 は Cursor 専用に変更済み）。

## 1. この文書の位置づけ

本書は **Cursor 外の LLM（または第三者）へリポジトリを渡す zip** の生成手順・プロファイル選定・技術仕様の正本である。

| 関連文書                                                                                          | 役割                                                                          |
| ------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| 本書                                                                                              | zip の生成・プロファイル仕様                                                  |
| [`vanguard_comprehensive_review_prompts.md`](../prompts/vanguard_comprehensive_review_prompts.md) | レビュー**プロンプト**正本（§3 監査基準 · **§10 段階手順** · §4 Cursor/部分） |
| [`configs/review_package_profiles.toml`](../../configs/review_package_profiles.toml)              | プロファイル定義の**機械可読正本**（include / exclude）                       |
| [`scripts/package_external_review.py`](../../scripts/package_external_review.py)                  | 生成スクリプト実装                                                            |

---

## 2. 概要

`uv run task review:package` は **Git 追跡済みファイル**を用途別に選別し、zip にまとめる。ローカルの未コミット変更・`.venv`・`node_modules`・未追跡の巨大 `artifacts/` は含まれない。

各プロファイルは **独立して完結**する（層構造・合成は想定しない）。用途に応じて **1 プロファイルだけ**選び、対応するレビュープロンプト（[`vanguard_comprehensive_review_prompts.md`](../prompts/vanguard_comprehensive_review_prompts.md) の該当節）を LLM に渡す。

---

## 3. クイックスタート

```bash
# 既定: full（全体総合レビュー）
uv run task review:package

# 明示的に full
uv run task review:package:full

# 用途別
uv run task review:package:code
uv run task review:package:docs
uv run task review:package:phase
uv run task review:package:perf
uv run task review:package:ux
```

出力先（未指定時）:

```text
dist/vanguard-review-{profile}-{short_sha}-{YYYYMMDD}.zip
```

zip を外部 LLM に渡す前に:

1. zip 内に `.env` 等が**無い**ことを確認する（スクリプトが禁止パスを検証するが、人手でも確認推奨）
2. [`vanguard_comprehensive_review_prompts.md`](../prompts/vanguard_comprehensive_review_prompts.md) **§9.2 セッション開始**を 1 回送る
3. **`full` プロファイル**: **§10.2 から 00→09** を順に送る（§4.0/§4.1 は使わない）
4. **部分プロファイル**: §9.3 の推奨節（§4.2–§4.4 等、または §10 の単フェーズ）を送る
5. zip ルートの **`REVIEW_PACKAGE.json`** にプロファイル名・Git ref・推奨プロンプト節が記載されている — LLM に先に読ませてもよい

---

## 4. プロファイル選定

| プロファイル | task                   | やりたいこと                                      | 外部 LLM 推奨（原則）                        | 軽量代替（網羅監査ではない） |
| ------------ | ---------------------- | ------------------------------------------------- | -------------------------------------------- | ---------------------------- |
| **full**     | `review:package`       | コード・doc・設定・scripts を横断した総合レビュー | **§10（00→09）のみ**                         | §4.0/§4.1 は Cursor 専用     |
| **code**     | `review:package:code`  | 実装・API 契約・テスト                            | **§10.9** + **§10.10**（§10.11b 部分統合可） | §4.11/§4.12 は Cursor 向け   |
| **docs**     | `review:package:docs`  | 正本 doc / evidence / plan の整合                 | §5 `spec,phase` または §10.4 相当            | §4.3                         |
| **phase**    | `review:package:phase` | Doctrine Phase 完了判定・checklist 突合           | §4.3                                         | —                            |
| **perf**     | `review:package:perf`  | 採用ゲート I2・週次証跡・TOML と evidence 数値    | **§10.8**                                    | §4.7                         |
| **ux**       | `review:package:ux`    | Web UI / PRO / mutation                           | **§10.9**（UI 節）                           | §4.4                         |

**部分プロファイルも外部 LLM は原則 §10 の該当フェーズを使う。** §4.x は軽量代替であり網羅監査ではない（[`§9.3`](../prompts/vanguard_comprehensive_review_prompts.md)）。

**非推奨**（後方互換のみ）:

| プロファイル | task                      | 備考                                                      |
| ------------ | ------------------------- | --------------------------------------------------------- |
| standard     | `review:package:standard` | `full` と同等。警告ログが出る                             |
| slim         | `review:package:slim`     | `full` と同等。警告ログが出る                             |
| raw-git      | `review:package:raw-git`  | Git 追跡全件（巨大 artifact 含む）。外部 LLM 向けではない |

---

## 5. プロファイル別の含有範囲

各プロファイルは**互いの上位集合ではない**。交差はあるが、1 つ選べばその用途に必要なファイルが zip 内に揃う。

| カテゴリ                                                          | full | code | docs | phase | perf | ux  |
| ----------------------------------------------------------------- | :--: | :--: | :--: | :---: | :--: | :-: |
| `.cursor/` + `.cursorrules`                                       |  ●   |  ●   |  ●   |   ●   |  ●   |  ●  |
| `src/` 全体                                                       |  ●   |  ●   |  —   |   —   |  —   |  —  |
| `src/` 一部（gate 等・include_files 明示）                        |  —   |  —   |  —   |   —   |  ◐   |  —  |
| `tests/` 全体                                                     |  ●   |  ●   |  —   |   —   |  —   |  ●  |
| `tests/` 一部（`tests/unit/analysis/` 等）                        |  —   |  —   |  —   |   —   |  ◐   |  —  |
| `frontend/`                                                       |  ●   |  ●   |  —   |   —   |  —   |  ●  |
| `configs/` 全体（`portfolio/` `backtest/` 以外も含む）            |  ●   |  ●   |  —   |   —   |  —   |  —  |
| `configs/portfolio/` + `configs/backtest/`（`generated_*` 除く）  |  ●   |  ●   |  ◐   |   ◐   |  ◐   |  —  |
| `scripts/`（`scripts/output/` 除く）                              |  ●   |  —   |  —   |   —   |  ◐   |  —  |
| `docs/` 全体（archive 等の exclude 適用後）                       |  ●   |  —   |  ●   |   —   |  —   |  —  |
| `docs/spec/`                                                      |  ●   |  ●   |  ◐   |   ◐   |  ◐   |  ◐  |
| `docs/guide/`                                                     |  ●   |  ◐   |  ◐   |   ◐   |  ◐   |  —  |
| `docs/history/` + `docs/plan/` + `docs/review/`                   |  ●   |  —   |  ●   |   ●   |  —   |  —  |
| `docs/doctrine/`（Vol HTML）                                      |  ●   |  ●   |  ●   |   ●   |  —   |  —  |
| `docs/analysis/evidence/`（archive 除く）                         |  ●   |  —   |  ◐   |   ●   |  ●   |  —  |
| `docs_jvstable/`                                                  |  ●   |  —   |  ●   |   —   |  —   |  —  |
| `docs/prompts/`（レビュープロンプト正本）                         |  ●   |  ●   |  ●   |   ●   |  ●   |  ●  |
| `docker/`                                                         |  ●   |  ●   |  —   |   —   |  —   |  —  |
| `.github/`                                                        |  ●   |  ●   |  —   |   —   |  —   |  —  |
| `models/`                                                         |  ●   |  ●   |  —   |   —   |  —   |  —  |
| `alembic_app/`                                                    |  ●   |  ●   |  —   |   —   |  —   |  —  |
| ルート設定（README / pyproject / docker-compose / .env.example）  |  ●   |  ●   |  ◐   |   ◐   |  ◐   |  ◐  |
| `artifacts/openapi/`                                              |  ●   |  ●   |  —   |   —   |  —   |  ●  |
| `artifacts/` その他                                               |  —   |  —   |  —   |   —   |  —   |  —  |
| `artifacts/monitoring/mvp_weekly/`（512 KiB 以下の json/md/toml） |  —   |  —   |  —   |   —   |  ◐   |  —  |

● 広く含む　◐ 一部のみ　— 含まない

**非推奨プロファイル**（`standard` / `slim` / `raw-git`）: `standard` と `slim` は上表の **full** 列と同等。`raw-git` は禁止パス・glob 除外以外の **Git 追跡全件**（上表の — も ◐ も含めてすべて含む可能性あり）。

詳細な include / exclude リストは [`configs/review_package_profiles.toml`](../../configs/review_package_profiles.toml) を参照すること。

---

## 6. CLI オプション

スクリプト直叩き:

```bash
uv run python scripts/package_external_review.py --profile full
uv run python scripts/package_external_review.py --profile perf --ref main
uv run python scripts/package_external_review.py --profile code --output-path dist/my-review.zip
uv run python scripts/package_external_review.py --profiles-path configs/review_package_profiles.toml
```

| オプション        | 既定                                   | 説明                                    |
| ----------------- | -------------------------------------- | --------------------------------------- |
| `--profile`       | `full`                                 | プロファイル名                          |
| `--ref`           | `HEAD`                                 | アーカイブ対象 Git ref（ブランチ・SHA） |
| `--output-path`   | 自動命名                               | 出力 zip パス                           |
| `--profiles-path` | `configs/review_package_profiles.toml` | プロファイル定義 TOML                   |

taskipy 経由でオプションを渡す例:

```bash
uv run task review:package -- --profile perf --ref main
```

---

## 7. 技術仕様

### 7.1 データソース

- **Git 追跡ファイルのみ**（`git ls-tree -r --name-only <ref>`）
- アーカイブ生成は **`git archive`**（`ref` 時点のスナップショット）
- **未コミットの変更は含まれない**。WIP を渡す場合は先にコミットするか、diff を別途添付する

### 7.2 パス選別アルゴリズム

プロファイルごとに TOML で定義されたルールを適用する。優先順位:

1. **禁止パス**（全プロファイル共通）→ 常に除外。含まれていれば生成失敗
2. **`include_files`** に列挙されたパス → 除外ルールより優先して含める（例: `artifacts/openapi/openapi.json`）
3. **`exclude_*`** に該当 → 除外
4. **`include_all_tracked = true`**（raw-git のみ）→ 残りをすべて含める
5. **`include_prefixes`** に該当 → 含める（`perf` の artifact には追加フィルタあり）
6. 上記いずれにも該当しない → 除外

### 7.3 全プロファイル共通の禁止パス

| ルール         | 例                                           |
| -------------- | -------------------------------------------- |
| 完全一致       | `.env`                                       |
| プレフィックス | `id_rsa*`, `var/predictions/*`               |
| サフィックス   | `*.pem`, `*_secret.json`, `credentials.json` |

### 7.4 典型的な exclude（プロファイルにより異なる）

| パターン                            | 理由                                    |
| ----------------------------------- | --------------------------------------- |
| `artifacts/`（openapi 除く）        | 巨大生成物。evidence の数値表で足りる   |
| `scripts/output/`                   | 実験 CSV（Git 誤追跡分）                |
| `docs/analysis/evidence/archive/`   | 旧文書アーカイブ                        |
| `docs/history/archived-logs.md`     | 追記禁止ログ                            |
| `**/*.{csv,parquet,pkl,db,log,...}` | バイナリ・巨大テキスト                  |
| `configs/backtest/generated_*`      | 自動生成 TOML 群（docs / phase / perf） |

### 7.5 perf プロファイルの artifact 制限

`artifacts/monitoring/mvp_weekly/` 配下のみ、次の追加条件で含める:

- 拡張子: `.json`, `.md`, `.toml`
- 最大サイズ: **512 KiB**（`artifact_max_file_bytes = 524288`）

### 7.6 必須同梱（検証対象）

各プロファイルは zip 生成後に次を検証する:

- `.cursorrules` が含まれる
- `.cursor/` 配下が 1 件以上含まれる
- `REVIEW_PACKAGE.json` が含まれる（生成後に zip へ追記）
- 禁止パスが含まれない

### 7.7 REVIEW_PACKAGE.json

zip ルートに同梱されるメタデータ。外部 LLM 向けの「この bundle の説明書」。

| フィールド                 | 内容                                                   |
| -------------------------- | ------------------------------------------------------ |
| `profile`                  | プロファイル名                                         |
| `description` / `purpose`  | 用途説明                                               |
| `prompt_section`           | 推奨プロンプト節（例: `§10（00→09）`）                 |
| `prompt_file`              | プロンプト正本パス（zip 同梱 md と一致すること）       |
| `prompt_canonical_file`    | 正本パス（`prompt_file` と同一。§3.5.0 PROMPT-INT 用） |
| `git_ref` / `git_ref_full` | 短縮 SHA / 完全 SHA                                    |
| `path_count`               | zip に含まれる Git パス数                              |
| `generated_at`             | 生成日時（UTC ISO8601）                                |
| `limitations`              | 含まれないもの・できないこと                           |

---

## 8. 外部 LLM への渡し方（チェックリスト）

- [ ] 用途に合ったプロファイルで zip を生成した
- [ ] zip 内に `.env` / 秘密鍵が無いことを確認した
- [ ] `REVIEW_PACKAGE.json` の `git_ref` が意図したコミットである
- [ ] [`vanguard_comprehensive_review_prompts.md`](../prompts/vanguard_comprehensive_review_prompts.md) **§9.2 セッション開始**を送った
- [ ] **`full` なら §10（00→09）**、部分なら §9.3 の推奨節を送った
- [ ] 未コミット変更をレビュー対象に含めたい場合、コミット済み ref を `--ref` で指定した

---

## 9. プロファイル定義の変更

1. [`configs/review_package_profiles.toml`](../../configs/review_package_profiles.toml) を編集する
2. [`tests/unit/test_package_external_review.py`](../../tests/unit/test_package_external_review.py) に選別ルールのテストを追加する
3. `uv run pytest tests/unit/test_package_external_review.py` を実行する
4. 実際に zip を生成し、サイズ・含有を確認する
5. 本書 §5 の要約表が古くなった場合は本書も更新する

TOML の主なキー:

| キー                                                   | 説明                                            |
| ------------------------------------------------------ | ----------------------------------------------- |
| `include_prefixes`                                     | このプレフィックスで始まる Git 追跡パスを含める |
| `include_files`                                        | 完全一致で含める（exclude より優先）            |
| `include_all_tracked`                                  | `true` なら除外ルール以外の全追跡ファイル       |
| `exclude_prefixes` / `exclude_files` / `exclude_globs` | 除外                                            |
| `artifact_*`                                           | perf 向け artifact の拡張子・サイズ制限         |
| `deprecated`                                           | `true` なら生成時に警告ログ                     |

---

## 10. 制限事項

- ローカル作業ツリー（100GB 級の `artifacts/` 等）は対象外。Git 追跡分のみ
- 2 つの zip を渡しても「完全版」にはならない（プロファイルは用途別スライス）
- 大規模バックテスト再実行・本番 DB 接続は外部 LLM では不可（[`vanguard_comprehensive_review_prompts.md`](../prompts/vanguard_comprehensive_review_prompts.md) §3.10 参照）

---

## 11. 更新履歴

| 日付       | 内容                                                                                                |
| ---------- | --------------------------------------------------------------------------------------------------- |
| 2026-06-04 | 初版 — 6 プロファイル・task 対応・仕様整理                                                          |
| 2026-06-19 | `standard` を `full` に改名。`docs/doctrine/` を full / code / docs に含める。§5 含有範囲表を完全化 |
