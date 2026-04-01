# docs リライト計画書（evidence 除外）

## 1. 目的

- `docs/analysis/evidence` 以外の Markdown を再編し、運用可能な文書セットへ収束させること
- 情報のシュリンク度合いを 0 とし、既存情報の欠落を発生させないこと
- 古い情報を整理・一覧化し、次タスクと残タスクを具体的に追跡可能にすること
- 最終的に `docs/analysis/evidence` 以外の Markdown を 10 ファイル以内に収めること

## 2. 非機能ゴール（受け入れ基準）

| 指標                 | 目標      | 判定方法                                                        |
| -------------------- | --------- | --------------------------------------------------------------- |
| 情報量維持率         | 100%      | 旧見出し単位で移送マトリクスを作成し、未移送 0 件を確認する     |
| 追跡可能性           | 100%      | 全旧ファイルに「移行先」情報を残し、旧→新の対応を参照可能にする |
| 未解決タスク抽出漏れ | 0 件      | 旧文書内タスクを台帳化し、ステータス未設定を 0 件にする         |
| 文書数上限           | 10 件以内 | `docs/analysis/evidence` 以外の `*.md` 数を最終確認する         |

## 3. スコープ

### 対象

- `docs/analysis/evidence` 以外の `docs` 配下 Markdown

### 非対象

- `docs/analysis/evidence` 配下の証跡文書本体
  - ただし参照索引の整備は本計画の対象とする

## 4. 変更ポリシー

### 方針の定義

- `rewrite`: 再構成を伴う全面改稿（情報欠落は禁止）
- `refresh`: 構成維持で更新・追記・重複除去を実施
- `archive`: 本文は凍結し、移行先リンクを明記して履歴化

### 情報保存ルール（シュリンク 0 の担保）

- 主張、数値、制約、前提、結論、未完了タスクを欠落させないこと
- 要約は許可するが、要約時は統合先の該当見出しに原情報を再配置すること
- `archive` 対象は `docs/analysis/evidence/archive` へ原文退避してから旧配置を削除すること
- 廃止情報には必ず廃止理由と代替参照先を残すこと
- 見出し粒度の移送単位は `H2〜H5` とすること
- `H6` は直上の `H5` へ統合し、`H1` は文書単位の管理情報として扱うこと

### 重複解消ルール

- 正本優先順位は `spec優先 > guide要約 > history参照` とする
- 同一情報が複数ファイルに存在する場合、`spec` に正本を残し、`guide` は実行導線に必要な要約のみ保持する
- `history` は意思決定履歴と過去結果の参照に限定し、現行仕様の正本記述を持たないこと

### ファイル命名規約

- ファイル名のかな・ローマ字名称を禁止する（英語の意味語による `kebab-case` を使用する）
- ファイル名への日付付与を禁止する（履歴情報は本文と `history` 側で管理する）
- 例外的に日付が必要な証跡は `docs/analysis/evidence` 配下のみ許可する

## 5. 対象 md 一覧 + 更新優先度 + 変更方針（台帳）

| 対象 md                                                  | 更新優先度 | 変更方針 |
| -------------------------------------------------------- | ---------- | -------- |
| `docs/README.md`                                         | 高         | refresh  |
| `docs/analysis/next-actions.md`                          | 高         | rewrite  |
| `docs/analysis/operations-guide.md`                      | 高         | refresh  |
| `docs/analysis/roadmap.md`                               | 中         | refresh  |
| `docs/analysis/t67-operational-readiness.md`             | 中         | archive  |
| `docs/analysis/phase-d-alignment.md`                     | 中         | archive  |
| `docs/analysis/model-and-text-protocol.md`               | 中         | refresh  |
| `docs/analysis/feature-dictionary.md`                    | 中         | refresh  |
| `docs/analysis/unified-optimization-results-20260321.md` | 低         | archive  |
| `docs/analysis/edge-baseline-20260307.md`                | 低         | archive  |
| `docs/architecture/system-design.md`                     | 高         | refresh  |
| `docs/architecture/api-contract.md`                      | 高         | refresh  |
| `docs/architecture/data-platform-design.md`              | 高         | refresh  |
| `docs/architecture/betting-optimization-design.md`       | 中         | refresh  |
| `docs/architecture/webui-guide.md`                       | 中         | refresh  |

## 6. ディレクトリ再編方針（最適化）

情報の探索性と更新性を両立するため、役割ベースで再編する。

### 6.1 目標ディレクトリ構成

- `docs/README.md`: 全体導線と更新ポリシー
- `docs/guide/`: 日次運用、実行キュー、ロードマップ
- `docs/spec/`: アーキテクチャ、契約、最適化仕様、手法定義
- `docs/history/`: 履歴サマリ、過去判定の集約
- `docs/analysis/evidence/`: 証跡原本（現状維持）

### 6.2 目標ファイルセット（evidence 除外で 10 件以内）

最終的な着地を 9 ファイルとする案である。

| ファイル                               | 役割                           |
| -------------------------------------- | ------------------------------ |
| `docs/README.md`                       | 入口、読了順、リンク統制       |
| `docs/guide/execution-backlog.md`      | 直近タスクと実行手順           |
| `docs/guide/operations-guide.md`       | 週次運用ランブック             |
| `docs/guide/strategy-and-roadmap.md`   | 中期方針、採用ゲート、運用準備 |
| `docs/spec/system-design.md`           | システム全体設計               |
| `docs/spec/api-and-data-contract.md`   | API 契約とデータ契約           |
| `docs/spec/optimization-design.md`     | 最適化戦略仕様                 |
| `docs/spec/methodology-and-metrics.md` | 手法、特徴量、評価指標         |
| `docs/history/results-history.md`      | 過去結果と判断履歴             |

## 7. 移行表（現ファイル→統合先）

本表を実行台帳として運用し、`状態=完了` になるまで旧ファイルを `archive` 扱いにしない。

| 現ファイル                                               | 統合先ファイル                         | 統合先ディレクトリ | 統合先見出し（予定）                                                    | 方針    | 状態 | 備考                                                                                             |
| -------------------------------------------------------- | -------------------------------------- | ------------------ | ----------------------------------------------------------------------- | ------- | ---- | ------------------------------------------------------------------------------------------------ |
| `docs/README.md`                                         | `docs/README.md`                       | `docs/`            | `## ドキュメント構成` / `## 読了順` / `## 更新ルール`                   | refresh | 完了 | 新構成（guide/spec/history）へ導線を更新した                                                     |
| `docs/analysis/next-actions.md`                          | `docs/guide/execution-backlog.md`      | `docs/guide/`      | `## 今週の優先タスク` / `## 実行コマンド` / `## 完了条件` / `## 残課題` | rewrite | 完了 | `docs/analysis/evidence/archive/next-actions.md` へ退避し原本を削除済み                          |
| `docs/analysis/operations-guide.md`                      | `docs/guide/operations-guide.md`       | `docs/guide/`      | `## 週次運用フロー` / `## 監視と停止条件` / `## 障害復旧手順`           | refresh | 完了 | `docs/analysis/evidence/archive/operations-guide.md` へ退避し原本を削除済み                      |
| `docs/analysis/roadmap.md`                               | `docs/guide/strategy-and-roadmap.md`   | `docs/guide/`      | `## 戦略方針` / `## フェーズ計画` / `## 採用ゲート`                     | refresh | 完了 | `docs/analysis/evidence/archive/roadmap.md` へ退避し原本を削除済み                               |
| `docs/analysis/t67-operational-readiness.md`             | `docs/guide/strategy-and-roadmap.md`   | `docs/guide/`      | `### 運用準備チェック` / `#### 移行条件`                                | archive | 完了 | `docs/analysis/evidence/archive/t67-operational-readiness.md` へ退避し原本を削除済み             |
| `docs/analysis/phase-d-alignment.md`                     | `docs/guide/strategy-and-roadmap.md`   | `docs/guide/`      | `### フェーズ整合` / `#### 正本同期ルール`                              | archive | 完了 | `docs/analysis/evidence/archive/phase-d-alignment.md` へ退避し原本を削除済み                     |
| `docs/analysis/model-and-text-protocol.md`               | `docs/spec/methodology-and-metrics.md` | `docs/spec/`       | `## モデル運用規約` / `## 評価指標` / `## テキスト特徴量規約`           | refresh | 完了 | `docs/analysis/evidence/archive/model-and-text-protocol.md` へ退避し原本を削除済み               |
| `docs/analysis/feature-dictionary.md`                    | `docs/spec/methodology-and-metrics.md` | `docs/spec/`       | `## 特徴量辞書` / `### 特徴量グループ` / `#### 生成根拠`                | refresh | 完了 | `docs/analysis/evidence/archive/feature-dictionary.md` へ退避し原本を削除済み                    |
| `docs/analysis/unified-optimization-results-20260321.md` | `docs/history/results-history.md`      | `docs/history/`    | `## 2026Q1 結果履歴` / `### 統合最適化結果`                             | archive | 完了 | `docs/analysis/evidence/archive/unified-optimization-results-20260321.md` へ退避し原本を削除済み |
| `docs/analysis/edge-baseline-20260307.md`                | `docs/history/results-history.md`      | `docs/history/`    | `## 2026Q1 結果履歴` / `### 基準線`                                     | archive | 完了 | `docs/analysis/evidence/archive/edge-baseline-20260307.md` へ退避し原本を削除済み                |
| `docs/architecture/system-design.md`                     | `docs/spec/system-design.md`           | `docs/spec/`       | `## 全体アーキテクチャ` / `## 予測パイプライン` / `## 監視設計`         | refresh | 完了 | `docs/analysis/evidence/archive/system-design.md` へ退避し原本を削除済み                         |
| `docs/architecture/api-contract.md`                      | `docs/spec/api-and-data-contract.md`   | `docs/spec/`       | `## API 契約` / `### エンドポイント仕様` / `### I/O スキーマ`           | refresh | 完了 | `docs/analysis/evidence/archive/api-contract.md` へ退避し原本を削除済み                          |
| `docs/architecture/data-platform-design.md`              | `docs/spec/api-and-data-contract.md`   | `docs/spec/`       | `## データ契約` / `### ETL 契約` / `### データ品質要件`                 | refresh | 完了 | `docs/analysis/evidence/archive/data-platform-design.md` へ退避し原本を削除済み                  |
| `docs/architecture/betting-optimization-design.md`       | `docs/spec/optimization-design.md`     | `docs/spec/`       | `## 最適化目的` / `## 制約条件` / `## 執行ロジック` / `## リスク制御`   | refresh | 完了 | `docs/analysis/evidence/archive/betting-optimization-design.md` へ退避し原本を削除済み           |
| `docs/architecture/webui-guide.md`                       | `docs/spec/webui-guide.md`             | `docs/spec/`       | `## 画面構成` / `## UI 運用要件` / `## API 連携仕様` / `## 例外処理`    | refresh | 完了 | `docs/analysis/evidence/archive/webui-guide.md` へ退避し原本を削除済み                           |

### 7.1 統合先見出し骨子（H2〜H5）

以下を統合先の初期テンプレートとして固定する。

#### `docs/guide/execution-backlog.md`

- `## 今週の優先タスク`
- `## 実行コマンド`
- `## 完了条件`
- `## 残課題`

#### `docs/guide/operations-guide.md`

- `## 週次運用フロー`
- `## 監視と停止条件`
- `## 障害復旧手順`
- `## 監査ログ確認`

#### `docs/guide/strategy-and-roadmap.md`

- `## 戦略方針`
- `## フェーズ計画`
- `## 採用ゲート`
- `### 運用準備チェック`
- `### フェーズ整合`

#### `docs/spec/methodology-and-metrics.md`

- `## モデル運用規約`
- `## 評価指標`
- `## 特徴量辞書`
- `### 特徴量グループ`
- `#### 生成根拠`

#### `docs/spec/api-and-data-contract.md`

- `## API 契約`
- `### エンドポイント仕様`
- `### I/O スキーマ`
- `## データ契約`
- `### ETL 契約`
- `### データ品質要件`

## 8. 旧情報整理一覧（分類ルール）

旧情報は次の 3 区分で一覧化すること。

- 現行で有効: 現時点で運用判断に使用する情報
- 履歴参照のみ: 意思決定履歴として保持する情報
- 廃止: 現在は採用しない情報（廃止理由と代替参照先を必須とする）

一覧化台帳（初版）を以下に定義する。

| 情報 ID  | 元ファイル                                               | 元見出し                         | 区分         | 判定理由                                 | 参照先（新）                           | 備考                          |
| -------- | -------------------------------------------------------- | -------------------------------- | ------------ | ---------------------------------------- | -------------------------------------- | ----------------------------- |
| INFO-001 | `docs/analysis/next-actions.md`                          | `## 3`〜`## 6`                   | 履歴参照のみ | 実行キュー正本を `guide` へ移したため    | `docs/guide/execution-backlog.md`      | `evidence/archive` へ退避済み |
| INFO-002 | `docs/analysis/operations-guide.md`                      | `## 4`〜`## 7`, `## 12`〜`## 13` | 履歴参照のみ | 運用正本を `guide` へ統合したため        | `docs/guide/operations-guide.md`       | `evidence/archive` へ退避済み |
| INFO-003 | `docs/analysis/roadmap.md`                               | `## 2`〜`## 8`                   | 履歴参照のみ | 戦略正本を `guide` へ統合したため        | `docs/guide/strategy-and-roadmap.md`   | `evidence/archive` へ退避済み |
| INFO-004 | `docs/analysis/t67-operational-readiness.md`             | `## ゴール` ほか                 | 履歴参照のみ | 運用準備チェックへ統合済みのため         | `docs/guide/strategy-and-roadmap.md`   | `evidence/archive` へ退避済み |
| INFO-005 | `docs/analysis/phase-d-alignment.md`                     | `## 目的`, `## 制約`             | 履歴参照のみ | フェーズ整合方針へ統合済みのため         | `docs/guide/strategy-and-roadmap.md`   | `evidence/archive` へ退避済み |
| INFO-006 | `docs/analysis/model-and-text-protocol.md`               | `## 6`, `## 7`, `## 11`          | 履歴参照のみ | 手法・評価規約の正本を `spec` 化したため | `docs/spec/methodology-and-metrics.md` | `evidence/archive` へ退避済み |
| INFO-007 | `docs/analysis/feature-dictionary.md`                    | `## 3`〜`## 5`                   | 履歴参照のみ | 特徴量辞書正本を `spec` 化したため       | `docs/spec/methodology-and-metrics.md` | `evidence/archive` へ退避済み |
| INFO-008 | `docs/analysis/unified-optimization-results-20260321.md` | `## 1`, `## 5`                   | 履歴参照のみ | 結果履歴は `history` へ集約したため      | `docs/history/results-history.md`      | `evidence/archive` へ退避済み |
| INFO-009 | `docs/analysis/edge-baseline-20260307.md`                | `## 固定した基準線`              | 履歴参照のみ | 基準線履歴を `history` へ集約したため    | `docs/history/results-history.md`      | `evidence/archive` へ退避済み |
| INFO-010 | `docs/architecture/system-design.md`                     | `## 4`, `## 10`                  | 履歴参照のみ | システム設計正本を `spec` へ移したため   | `docs/spec/system-design.md`           | `evidence/archive` へ退避済み |
| INFO-011 | `docs/architecture/api-contract.md`                      | `## 5`, `## 10`                  | 履歴参照のみ | API 契約正本を `spec` へ移したため       | `docs/spec/api-and-data-contract.md`   | `evidence/archive` へ退避済み |
| INFO-012 | `docs/architecture/data-platform-design.md`              | `## 5`, `## 6`                   | 履歴参照のみ | データ契約正本を `spec` へ移したため     | `docs/spec/api-and-data-contract.md`   | `evidence/archive` へ退避済み |
| INFO-013 | `docs/architecture/betting-optimization-design.md`       | `## 5`, `## 5A`, `## 7`, `## 8`  | 履歴参照のみ | 最適化設計正本を `spec` へ移したため     | `docs/spec/optimization-design.md`     | `evidence/archive` へ退避済み |
| INFO-014 | `docs/architecture/webui-guide.md`                       | `## Part 1`〜`## Part 3`         | 履歴参照のみ | WebUI 正本を `spec` へ移したため         | `docs/spec/webui-guide.md`             | `evidence/archive` へ退避済み |

## 9. 情報移送マトリクス（欠落防止）

旧見出し単位で、移送状況を管理する。

| 元ファイル                                               | 元見出し                                                                            | 新ファイル                             | 新見出し                                                                            | 扱い（移送 / 統合 / 廃止） | 理由                                                 | 状態 |
| -------------------------------------------------------- | ----------------------------------------------------------------------------------- | -------------------------------------- | ----------------------------------------------------------------------------------- | -------------------------- | ---------------------------------------------------- | ---- |
| `docs/analysis/next-actions.md`                          | `## 3. いま着手する（P0）`                                                          | `docs/guide/execution-backlog.md`      | `### P0-A 新週到達後トラック（最優先）` / `### P0-B 新週待機中トラック（先行着手）` | 移送                       | 直近実行の導線を `guide` に集約するため              | 完了 |
| `docs/analysis/next-actions.md`                          | `## 4. 週次・監査（P1）`                                                            | `docs/guide/execution-backlog.md`      | `### P1（週次・監査）` / `#### P1 固定実行順`                                       | 移送                       | 週次監査の固定順を正本化するため                     | 完了 |
| `docs/analysis/next-actions.md`                          | `## 5. バックログ（P2）`                                                            | `docs/guide/execution-backlog.md`      | `### P2（運用強化）` / `#### P2 再開条件（共通）`                                   | 統合                       | P2 実行条件を簡潔化し運用軸へ再配置するため          | 完了 |
| `docs/analysis/next-actions.md`                          | `## 6. 研究・将来（P3）`                                                            | `docs/guide/execution-backlog.md`      | `### P3（研究）` / `#### P3 重点監視`                                               | 統合                       | 研究トラックの監視軸のみを `guide` に残すため        | 完了 |
| `docs/analysis/roadmap.md`                               | `## 2. North Star`                                                                  | `docs/guide/strategy-and-roadmap.md`   | `## 戦略方針` / `### North Star`                                                    | 移送                       | 方針と判定目標を戦略正本へ統合するため               | 完了 |
| `docs/analysis/roadmap.md`                               | `## 3. 現在地（2026-03-31）`                                                        | `docs/guide/strategy-and-roadmap.md`   | `## 現在地（2026-03-31）`                                                           | 移送                       | 現況を実行文書と分離し戦略文書へ集約するため         | 完了 |
| `docs/analysis/roadmap.md`                               | `## 4. 計画体系（M0〜M5）`                                                          | `docs/guide/strategy-and-roadmap.md`   | `## フェーズ計画`                                                                   | 移送                       | フェーズ進行管理を単一文書化するため                 | 完了 |
| `docs/analysis/roadmap.md`                               | `## 5. 優先度バックログ（P0〜P3）`                                                  | `docs/guide/strategy-and-roadmap.md`   | `## 優先度バックログ（P0〜P3）`                                                     | 移送                       | 実行分類の上位方針を保持するため                     | 完了 |
| `docs/analysis/roadmap.md`                               | `## 8. 成果物契約`                                                                  | `docs/guide/strategy-and-roadmap.md`   | `## 成果物契約`                                                                     | 移送                       | 成果物更新の責務境界を明示するため                   | 完了 |
| `docs/analysis/operations-guide.md`                      | `## 4. 標準実行` / `## 5. 実行後チェック`                                           | `docs/guide/operations-guide.md`       | `## 3. 週次標準運用`                                                                | 移送                       | 週次運用導線を `guide` 正本へ移送するため            | 完了 |
| `docs/analysis/operations-guide.md`                      | `## 6. 共通判定ゲート` / `## 7. 停止条件`                                           | `docs/guide/operations-guide.md`       | `## 4. 判定と停止`                                                                  | 移送                       | 判定/停止条件の正本を一本化するため                  | 完了 |
| `docs/analysis/operations-guide.md`                      | `## 12. モデルアーティファクト管理` / `## 13. トラブルシューティング`               | `docs/guide/operations-guide.md`       | `## 5. リアルタイム推論運用`                                                        | 統合                       | 推論運用の要点を統合整理するため                     | 完了 |
| `docs/architecture/system-design.md`                     | `## 4. 全体アーキテクチャ` / `## 10. 予測アルゴリズム`                              | `docs/spec/system-design.md`           | `## 3. 全体アーキテクチャ` / `## 4. 予測パイプライン`                               | 移送                       | 設計正本を `spec` へ移すため                         | 完了 |
| `docs/architecture/system-design.md`                     | `## 10.6 成果物契約` / `## 10.8.1 推論アーキテクチャ`                               | `docs/spec/system-design.md`           | `## 5. 成果物とインターフェース契約`                                                | 移送                       | 成果物契約と推論契約を同一章へ集約するため           | 完了 |
| `docs/architecture/api-contract.md`                      | `## 5. エンドポイント契約` / `## 10. 拡張契約`                                      | `docs/spec/api-and-data-contract.md`   | `## 3. API 契約`                                                                    | 移送                       | API 契約の拡張を含めて統合するため                   | 完了 |
| `docs/architecture/data-platform-design.md`              | `## 5. データ契約とラインエージ` / `## 6. 品質監査`                                 | `docs/spec/api-and-data-contract.md`   | `## 4. データ契約`                                                                  | 移送                       | データ契約と品質要件を API 契約と並列管理するため    | 完了 |
| `docs/architecture/betting-optimization-design.md`       | `## 5. 最適化問題の定義` / `## 5A. 発走30分前制約下のロバスト最適化仕様`            | `docs/spec/optimization-design.md`     | `## 2. 最適化目的` / `## 3. 制約条件`                                               | 移送                       | 最適化核となる目的・制約を `spec` 正本へ移送するため | 完了 |
| `docs/architecture/betting-optimization-design.md`       | `## 7. 候補生成フロー` / `## 8. 推奨購入額設計` / `## 14. ロギング・監査`           | `docs/spec/optimization-design.md`     | `## 4. 執行ロジック` / `## 5. リスク制御`                                           | 統合                       | 実行ロジックと監査項目を運用向けに統合整理するため   | 完了 |
| `docs/analysis/model-and-text-protocol.md`               | `## 6. 評価プロトコル` / `## 7. 採用判定ルール` / `## 11. テキスト特徴量プロトコル` | `docs/spec/methodology-and-metrics.md` | `## 2. モデル運用規約` / `## 3. 評価指標` / `## 5. テキスト特徴量規約`              | 移送                       | モデル評価とテキスト規約を単一正本へ集約するため     | 完了 |
| `docs/analysis/feature-dictionary.md`                    | `## 3. ベース特徴量` / `## 4. オプション特徴量` / `## 5. 構造化コメント特徴量`      | `docs/spec/methodology-and-metrics.md` | `## 4. 特徴量辞書`                                                                  | 移送                       | 特徴量定義を評価規約と同一文書で管理するため         | 完了 |
| `docs/analysis/unified-optimization-results-20260321.md` | `## 1. 実施概要` / `## 5. フル検証バックテスト結果`                                 | `docs/history/results-history.md`      | `## 3. 統合最適化履歴`                                                              | 移送                       | 結果履歴を現行仕様から分離して保持するため           | 完了 |
| `docs/analysis/edge-baseline-20260307.md`                | `## 固定した基準線`                                                                 | `docs/history/results-history.md`      | `## 2. 基準線履歴`                                                                  | 移送                       | 基準線を履歴レイヤへ集約するため                     | 完了 |
| `docs/architecture/webui-guide.md`                       | `## Part 1: 技術選定` / `## Part 2: 運用手順` / `## Part 3: 実装状況`               | `docs/spec/webui-guide.md`             | `## 2. 画面構成` / `## 3. UI 運用要件` / `## 4. API 連携仕様`                       | 移送                       | UI 正本を `spec` レイヤへ統一するため                | 完了 |
| `docs/README.md`                                         | `## 1. 正本ドキュメント一覧` / `## 2. 推奨読了順`                                   | `docs/README.md`                       | `## 1. 正本ディレクトリ` / `## 3. 推奨読了順`                                       | 移送                       | 新構成の入口導線へ置換するため                       | 完了 |
| `docs/analysis/t67-operational-readiness.md`             | `## ゴール` / `## 次アクション（運用判断）`                                         | `docs/guide/strategy-and-roadmap.md`   | `## 運用準備チェック` / `### T67 主レーン準備`                                      | 統合                       | 運用準備項目をロードマップへ統合するため             | 完了 |
| `docs/analysis/phase-d-alignment.md`                     | `## 目的` / `## 制約` / `## 解釈`                                                   | `docs/guide/strategy-and-roadmap.md`   | `## フェーズ整合` / `### Phase D 整合方針`                                          | 統合                       | フェーズ整合の技術制約を一元化するため               | 完了 |

## 10. タスク実行台帳（次タスク・残タスク管理）

タスクは「次に何をすべきか」が即時に分かる粒度で定義する。

| タスク ID | 背景               | 実施内容                                       | 完了条件（DoD）                           | 依存                         | 優先度 | ステータス | 次アクション                                                                |
| --------- | ------------------ | ---------------------------------------------- | ----------------------------------------- | ---------------------------- | ------ | ---------- | --------------------------------------------------------------------------- |
| TASK-001  | 計画書初期化       | 対象 15 ファイルの移送マトリクス初期登録       | 15 ファイル分の元見出し棚卸し完了         | なし                         | 高     | 完了       | 対象文書の見出し棚卸しと移送マトリクス初期化を完了した                      |
| TASK-002  | ディレクトリ最適化 | `guide/spec/history` の移行順序を確定          | 15 ファイルすべての移行先ディレクトリ確定 | TASK-001                     | 高     | 完了       | 目標ディレクトリと見出し骨子を確定した                                      |
| TASK-003  | 情報欠落防止       | `next-actions` を `execution-backlog` へ再配置 | 未移送項目 0 件                           | TASK-001, TASK-002           | 高     | 完了       | `next-actions` を `evidence/archive` へ退避し、統合先の導線を更新済みである |
| TASK-004  | 設計文書統合       | API/データ契約文書を統合                       | 統合後に旧文書へ移行先を明記              | TASK-001, TASK-002           | 高     | 完了       | `spec` 主要5文書への統合と旧設計文書の `evidence/archive` 退避を完了した    |
| TASK-005  | 履歴整理           | 旧結果文書を `results-history` へ集約          | 廃止・履歴区分の理由記載完了              | TASK-001, TASK-002           | 中     | 完了       | `results-history` への集約と旧結果文書の `evidence/archive` 退避を完了した  |
| TASK-006  | 最終収束           | 文書数の最終確認                               | 10 ファイル以内を確認                     | TASK-003, TASK-004, TASK-005 | 高     | 完了       | evidence 除外の正本を 10 ファイルへ収束済みである                           |

## 11. 実行順序（推奨）

1. 台帳と移送マトリクスを初期化する
2. `guide/spec/history` の移行順序と作成順を固定する
3. 高優先度（`next-actions`, `operations-guide`, `system-design`, `api/data`）を処理する
4. 中優先度を統合し、`archive` 対象へ移行先を明記する
5. 低優先度の履歴統合を実施する
6. ファイル数、未移送件数、未定義タスク件数を最終検証する

## 12. レビュー観点チェックリスト

- 数値、日付、バージョン、固有名詞の整合が取れているか
- 旧文書の主要主張が新文書へ移送済みか
- 残タスクの完了条件が具体化されているか
- `evidence` 参照リンクに欠落がないか
- `archive` 文書に移行先が明記されているか
- `guide/spec/history` の責務境界が崩れていないか
- `H2〜H5` の見出しが移送マトリクス上で追跡されているか
- 重複記述が `spec優先 > guide要約 > history参照` に従って解消されているか
- ファイル名が命名規約（かな・ローマ字禁止、日付禁止）に違反していないか

## 13. 完了定義（Definition of Done）

- `docs/analysis/evidence` 以外の Markdown が 10 ファイル以内である
- 情報移送マトリクスに未着手・未定義項目が存在しない
- 残タスク台帳の全項目に次アクションが設定されている
- 古い情報一覧に区分・理由・参照先が記載済みである
- 目標ディレクトリ構成（`guide/spec/history`）への移行が完了している
- 見出し移送単位（`H2〜H5`）の未移送項目が 0 件である
- 重複解消ルール（`spec優先 > guide要約 > history参照`）に反する項目が 0 件である
- 命名規約違反（かな・ローマ字名称、日付付与）が 0 件である

## 14. archive 実行条件（安全手順）

旧文書を縮退または削除する前に、次を満たすこと。

1. 旧文書先頭に移行先注記があること
2. 情報移送マトリクスの該当行がすべて `完了` であること
3. 新正本側に対応見出し（`H2〜H5`）が存在すること
4. 旧情報整理一覧の区分・理由・参照先が記載済みであること
5. `docs/README.md` の導線が新正本を指していること

実行順:

1. 旧文書を「履歴参照専用」に縮退する
2. 1週間の運用で参照破綻がないことを確認する
3. 最終的に不要と判定した旧文書を削除し、件数を 10 件以内へ収束させる

## 15. 欠落監査台帳（archive -> 正本）

`H2〜H5` 粒度で `archive` と統合先を突合した監査台帳である。  
本台帳は「未転記の疑い」を管理する作業台帳として運用し、`状態=完了` になるまで DoD を満たしたとみなさないこと。

| 監査 ID   | archive 元文書                                                            | 統合先文書                             | 監査観点                                    | 判定 | 状態 | 次アクション                                                                                    |
| --------- | ------------------------------------------------------------------------- | -------------------------------------- | ------------------------------------------- | ---- | ---- | ----------------------------------------------------------------------------------------------- |
| AUDIT-001 | `docs/analysis/evidence/archive/next-actions.md`                          | `docs/guide/execution-backlog.md`      | P0〜P3 の詳細手順、実施ログ、証跡リンク     | 解消 | 完了 | `P3-4`〜`P3-6` の手順・判定ログ詳細と追加証跡リンクを転記済み                                   |
| AUDIT-002 | `docs/analysis/evidence/archive/operations-guide.md`                      | `docs/guide/operations-guide.md`       | O1〜O5 履歴、停止閾値、障害切り分け詳細     | 解消 | 完了 | `4.2.1` 具体閾値、`4.4` soft monitor、`7.4` インシデント分類を追加済み                          |
| AUDIT-003 | `docs/analysis/evidence/archive/roadmap.md`                               | `docs/guide/strategy-and-roadmap.md`   | 現在地、フェーズ、同期ルールの粒度          | 解消 | 完了 | `次担当への最短導線` を追加し、実行後の更新先まで含めた導線を明記済み                           |
| AUDIT-004 | `docs/analysis/evidence/archive/t67-operational-readiness.md`             | `docs/guide/strategy-and-roadmap.md`   | T67 運用判断、トラック A〜D、再現手順       | 解消 | 完了 | `運用準備チェック` にトラック別実行手順（A-1〜D）を追加済み                                     |
| AUDIT-005 | `docs/analysis/evidence/archive/phase-d-alignment.md`                     | `docs/guide/strategy-and-roadmap.md`   | Phase D 制約、実行ログ、解釈                | 解消 | 完了 | `Phase D 実行結果（D-1〜D-3）` と制約差・合議 D1 の扱いを追記済み                               |
| AUDIT-006 | `docs/analysis/evidence/archive/model-and-text-protocol.md`               | `docs/spec/methodology-and-metrics.md` | 評価プロトコル段階、採用判定、研究履歴      | 解消 | 完了 | Stage A/B/A'/B' と採用判定・実装タスクを転記済み                                                |
| AUDIT-007 | `docs/analysis/evidence/archive/feature-dictionary.md`                    | `docs/spec/methodology-and-metrics.md` | 特徴量群の列粒度、データ契約、変更ルール    | 解消 | 完了 | `データソース契約` と `Target Encoding` 節を追加済み                                            |
| AUDIT-008 | `docs/analysis/evidence/archive/system-design.md`                         | `docs/spec/system-design.md`           | 実装対応表、モデル一覧、標準シーケンス      | 解消 | 完了 | `主要ユースケース` と `実行・運用方針`、週次監査 JSON を転記済み                                |
| AUDIT-009 | `docs/analysis/evidence/archive/api-contract.md`                          | `docs/spec/api-and-data-contract.md`   | 拡張契約、エラー契約、I/O 詳細              | 解消 | 完了 | `9.1 endpoint 単位監査チェック` と `9.2 拡張 I/O 契約監査` を追加済み                           |
| AUDIT-010 | `docs/analysis/evidence/archive/data-platform-design.md`                  | `docs/spec/api-and-data-contract.md`   | DB 論理設計、ラインエージ、品質監査         | 解消 | 完了 | `8.3 主要テーブル責務` と `8.4 監査コマンド` を追加済み                                         |
| AUDIT-011 | `docs/analysis/evidence/archive/betting-optimization-design.md`           | `docs/spec/optimization-design.md`     | 5A ロバスト仕様、券種式、統合アーキテクチャ | 解消 | 完了 | `9.3` を式レベルへ拡張し `win/show/wide/quinella/exacta` の確率・オッズ・EV・採用条件を転記済み |
| AUDIT-012 | `docs/analysis/evidence/archive/webui-guide.md`                           | `docs/spec/webui-guide.md`             | 技術選定根拠、運用手順、状態遷移詳細        | 解消 | 完了 | `技術選定比較` と `日次運用コマンド` を転記済み                                                 |
| AUDIT-013 | `docs/analysis/evidence/archive/unified-optimization-results-20260321.md` | `docs/history/results-history.md`      | 22次元探索空間、感度分析全文、成果物一覧    | 解消 | 完了 | `探索空間` と `slippage 詳細表` を転記済み                                                      |
| AUDIT-014 | `docs/analysis/evidence/archive/edge-baseline-20260307.md`                | `docs/history/results-history.md`      | 基準線再現確認、許容差分、run整合           | 解消 | 完了 | `再現確認` 節と許容差分条件を転記済み                                                           |

### 15.1 監査完了条件

1. 各 `AUDIT-*` の `状態` が `完了` であること
2. `H2〜H5` 単位で未転記見出しが 0 件であること
3. 数値・閾値・コマンドの一次情報が統合先に存在すること
4. `AUDIT-001`〜`AUDIT-014` がすべて `解消 / 完了` であること
5. 台帳内に `未着手` / `進行中` / `欠落あり` / `一部欠落` が存在しないこと

### 15.2 再監査ログ（2026-03-31）

1. archive 由来の識別子（`analysis:*` / `scripts/*.py` / `api:*`）34 件を再突合し、統合先 10 文書で **未反映 0 件**を確認した
2. 欠落補完として、`execution-backlog` に詳細実験コマンド索引を追記した
3. `methodology-and-metrics`、`api-and-data-contract`、`system-design`、`optimization-design`、`webui-guide`、`results-history` に再現コマンドを追記した
4. 追加補完として、以下 4 論点を正本へ転記した
   - `optimization-design`: `Fast Launch v1`（`daily_stop_loss_rate=-0.03`, `phase2_unlock_window_weeks=4`, `phase2_unlock_min_bets=120`）
   - `webui-guide`: `Cloudflare Tunnel / Access` 運用注意（LAN 直アクセスと認証境界）
   - `methodology-and-metrics`: `T4.5-03 Trial #63` 固定判断と安定性実測（`stability_verdict=STABLE`, `roi.cv=0.0103`, `selection_score.cv=0.0178`）
   - `strategy-and-roadmap`: T67 実行ログ数値（`ROI≈1.226`, `best_roi_proxy_corrected≈1.221`, `phase2_unlock_ready=true`）
5. 上記 4 論点はキーワード再確認で存在を検証済みであり、未保持候補から除外した
6. 追加転記（26 行）を実施し、`archive -> 正本` の key-number 行再監査で `unresolved_total=0` を確認した
