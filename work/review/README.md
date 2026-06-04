# work/review — レビュー作業用（非正本）

## 正本の保存先

**総合レビュー・Phase 完了判定**の確定証跡は次に置く。

- `docs/analysis/evidence/comprehensive_review_[topic]_YYYYMMDD.md`
- 起票手順: [`docs/prompts/llm-comprehensive-review-prompts.md`](../docs/prompts/llm-comprehensive-review-prompts.md) §8

## 本ディレクトリの用途

- **実装進捗監査**（計画 vs リポジトリ）: `plan_implementation_audit_YYYYMMDD.md` — 未完了・本番未反映は [`execution-backlog.md`](../docs/guide/execution-backlog.md) §未完了キュー · [`doctrine-integration-checklist.md`](../work/plan/doctrine-integration-checklist.md) §0.2 へ転記
- バックテストレビュー（例: `standard_v3_longterm_backtest_review_*.md` — 標準 vs v3 の **2 者比較**。`uv run task analysis:build-standard-v3-backtest-review`）
- **4 者統合**（標準 / v3 / v3.1 D3 / v3.1 D6）: `standard_v3_unified_quad_backtest_review_*.md` — `uv run task analysis:build-standard-v3-unified-backtest-review`
- 正本へ移したファイルの**リダイレクト stub**（旧 URL 互換）

`docs/guide` / `docs/README.md` からリンクするのは **evidence 正本のみ**とする。
