# Vanguard ドキュメントハブ

本ディレクトリは Vanguard の正本ドキュメントを `guide` / `spec` / `history` に分離して管理する。  
実験証跡は `docs/analysis/evidence/` に保持し、現行判断は正本側へ集約する。

## 1. 正本ディレクトリ

| ディレクトリ              | 役割                                               |
| ------------------------- | -------------------------------------------------- |
| `docs/guide/`             | 実行導線、運用手順、戦略ロードマップ               |
| `docs/spec/`              | システム設計、API/データ契約、最適化設計、手法規約 |
| `docs/history/`           | 過去結果と採否履歴の参照専用レイヤ                 |
| `docs/analysis/evidence/` | 実験ログ、再現証跡、詳細レポート                   |

## 2. 正本ファイル一覧（evidence除外）

### 2.1 guide

- `docs/guide/execution-backlog.md`
- `docs/guide/operations-guide.md`
- `docs/guide/strategy-and-roadmap.md`
- `docs/guide/diverse-ensemble-diagnostics.md`（P5-1 異種スタック診断）

### 2.2 spec

- `docs/spec/system-design.md`
- `docs/spec/api-and-data-contract.md`
- `docs/spec/optimization-design.md`
- `docs/spec/methodology-and-metrics.md`
- `docs/spec/feature-selection-protocol.md`（特徴量選択プロトコル・P4-5 正本）
- `docs/spec/layer1-decision-layer-spec.md`（Layer1 / Decision 分離仕様）
- `docs/spec/future-work-track.md`（中長期タスク分解・P4 正本）
- `docs/spec/feature-pipeline-leak-and-prev-race.md`（リーク境界・前走定義）
- `docs/spec/webui-guide.md`

### 2.3 history

- `docs/history/results-history.md`
- `docs/history/archived-execution-log.md`（execution-backlog / strategy から分離した過去ログ）
- `docs/history/archived-methodology-log.md`（methodology-and-metrics §8 から分離）
- `docs/history/archived-results-detail.md`（results-history §5 から分離）
- `docs/history/archived-ops-log.md`（operations-guide §7 から分離）

## 3. 推奨読了順

1. 直近作業: `docs/guide/execution-backlog.md`
2. 運用手順: `docs/guide/operations-guide.md`
3. 戦略判断: `docs/guide/strategy-and-roadmap.md`
4. 設計仕様: `docs/spec/system-design.md`
5. Layer1/Decision: `docs/spec/layer1-decision-layer-spec.md`
6. 契約仕様: `docs/spec/api-and-data-contract.md`
7. 戦略設計: `docs/spec/optimization-design.md`
8. 手法規約: `docs/spec/methodology-and-metrics.md`
9. 特徴選択: `docs/spec/feature-selection-protocol.md`
10. 中長期タスク: `docs/spec/future-work-track.md`（P4・M6）
11. リーク境界: `docs/spec/feature-pipeline-leak-and-prev-race.md`
12. UI 仕様: `docs/spec/webui-guide.md`
13. 異種スタック: `docs/guide/diverse-ensemble-diagnostics.md`
14. 履歴参照: `docs/history/results-history.md`
15. 詳細証跡: `docs/analysis/evidence/`

## 4. 移行中ドキュメントの扱い

- 旧文書は `docs/analysis/evidence/archive/*.md` に履歴参照として保持する
- これらの旧文書には移行先注記を付与し、最新の正本は `guide/spec/history` を参照する
- 旧文書を更新する場合は、同内容を正本側へ同時反映すること

## 5. 更新ルール

1. 正本を更新したら関連正本を同時更新する
2. 証跡を追加したら `docs/analysis/evidence/` に配置する
3. ファイル名は命名規約（かな・ローマ字禁止、日付付与禁止）に従う
4. 変更後はリンク整合と文書同期を確認する

## 6. `artifacts/` と Git

- `artifacts/**/*.csv` などの大型再現ファイルは `.gitignore` 方針に従う
- `artifacts/monitoring/mvp_weekly/shadow_comparison/runs/` は実行IDごとに増えるため、原則コミット対象外とする
- 意図的に管理する成果物のみパスを選択してコミットする
