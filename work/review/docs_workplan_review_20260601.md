# docs / work-plan ドキュメントレビュー結果（2026-06-01）

## 1. レビュー概要

| 項目     | 内容                                                                 |
| -------- | -------------------------------------------------------------------- |
| 対象     | `docs` および `work/plan` 配下の Markdown 文書                       |
| 重点     | 仕様整合性、手順の実行可能性、リンク整合性、用語の一貫性、更新日整合 |
| 初回判定 | Critical 3 / High 4 / Medium 3 — **計 10 件**                        |
| 対応日   | **2026-06-01**                                                       |
| 対応後   | **解消 10 / 残 0**                                                   |
| 検証     | `uv run task docs:lint` · `docs:format:check` — **0 error**        |

### レビュー方式

- `work/plan`: 11 ファイルを全件レビュー
- `docs`: 正本群（`README` / `guide` / `spec` / `history`）を優先レビュー
- `docs/analysis/evidence` は巨大領域のため精読対象外とし、`TODO/TBD/FIXME/未定` の機械走査のみ実施

## 2. 総評

- 初回レビュー時点では、**リンク切れ**・**進捗表現の矛盾**・**戦術プリセット正本モジュールの混在**が Critical だった。
- **2026-06-01 対応後**: 上記 10 件はすべて解消済である。正本群は現行実装（P17 Stage 4 完了・`TacticProfile` v2・`var/play_mode/`）と整合する。

## 3. 指摘一覧（対応ステータス付き）

| ID  | Sev      | 概要                                     | 状態     | 主な変更                                                                 |
| --- | -------- | ---------------------------------------- | -------- | ------------------------------------------------------------------------ |
| C1  | Critical | `work/plan` 内 `../docs/` リンク切れ     | **解消** | 3 ファイル計 19 箇所を `../../docs/` に修正                              |
| C2  | Critical | roadmap Gantt と実績バナーの矛盾         | **解消** | P17 Stage 0a–4 を `done`、Stage 5 のみ `active` に更新                   |
| C3  | Critical | TacticProfile / TacticalPolicy 正本混在  | **解消** | `plan.md` §5.17.6.5・§10 #23、`amendment-4.8` §4.2/4.3 を v2 正本に統一 |
| H1  | High     | `docs_jvstable` リンク 1 階層不足        | **解消** | `odds-time-pipeline-design.md`・`api-and-data-contract.md` を修正        |
| H2  | High     | execution-backlog 現在地二重化           | **解消** | 中段を 2026-06-01 に同期、`strategy-and-roadmap` 正本リンク更新          |
| H3  | High     | runbook 旧手順残存                       | **解消** | Plan v2.8 / Stage 4 完了前提、§17.2 完了済み、パス・UX を現行正本に更新  |
| H4  | High     | PLAY ストレージパス混在                  | **解消** | `var/play_mode/` に統一（runbook・checklist・roadmap・webui-guide 等）   |
| M1  | Medium   | Kelly 段階（0.125 vs 0.25）の曖昧さ       | **解消** | `optimization-design.md` §10.7・`glossary.md` に段階注記を追加           |
| M2  | Medium   | `work/plan/README.md` 索引古い           | **解消** | v2.8・合議 24 件・改定案 2 本追加・アーカイブ 11 文書                    |
| M3  | Medium   | webui-guide 節番号重複（1.1.4）          | **解消** | 2 つ目を **§1.1.5** に変更                                               |

## 4. 優先修正トップ 5（対応結果）

| #   | 初回指摘                                       | 状態     |
| --- | ---------------------------------------------- | -------- |
| 1   | `work/plan` 壊れた相対リンク一括修正           | **解消** |
| 2   | 戦術プリセット正本単一化（TacticalPolicy 位置づけ） | **解消** |
| 3   | roadmap Gantt の P17 完了工程反映              | **解消** |
| 4   | execution-backlog 中段「現在地」同期           | **解消** |
| 5   | `docs/spec` の `docs_jvstable` リンク修正      | **解消** |

## 5. 変更ファイル（14 件）

- `docs/guide/execution-backlog.md`
- `docs/spec/api-and-data-contract.md`
- `docs/spec/glossary.md`
- `docs/spec/odds-time-pipeline-design.md`
- `docs/spec/optimization-design.md`
- `docs/spec/webui-guide.md`
- `work/plan/doctrine-integration-plan.md`
- `work/plan/doctrine-integration-plan-amendment-4.7-layer-b-plus.md`
- `work/plan/doctrine-integration-plan-amendment-4.8-preset-calibration-reference.md`
- `work/plan/doctrine-integration-roadmap.md`
- `work/plan/doctrine-integration-runbook.md`
- `work/plan/doctrine-integration-checklist.md`
- `work/plan/README.md`

## 6. 補足（機械走査・未対応範囲）

- `docs/analysis/evidence` に対するキーワード走査（`TODO|TBD|FIXME|未定`）で 4 ファイルにヒットを確認した。
- 本レビューでは同領域を精読対象外としているため、上記ヒットは「補助情報」として扱う（今回の 10 件対応のスコープ外）。

## 7. 判定

- **総合: PASS**（指摘 10 件すべて解消済）
- **残課題**: 本レビュー範囲内の未解消指摘 **0 件**

## 8. 更新履歴

| 日付       | 内容                                           |
| ---------- | ---------------------------------------------- |
| 2026-06-01 | 初版（docs / work-plan レビュー）              |
| 2026-06-01 | 指摘 10 件対応完了・ステータス追記（PASS 判定） |
