# work/review — レビュー作業用（非正本）

## 正本の保存先

**総合レビュー・Phase 完了判定**の確定証跡は次に置く。

- `docs/analysis/evidence/comprehensive_review_[topic]_YYYYMMDD.md`
- 起票手順: [`docs/guide/llm-comprehensive-review-prompts.md`](../docs/guide/llm-comprehensive-review-prompts.md) §7

## 本ディレクトリの用途

- レビュー**確定前**のドラフト・作業メモ（例: `docs_workplan_review_*.md`）
- バックテストレビュー（例: `standard_v3_longterm_backtest_review_*.md` — **比較型**・指南書 §3/§5/§9/§10/§11 章立て準拠。再生成: `uv run task analysis:build-standard-v3-backtest-review`）
- 正本へ移したファイルの**リダイレクト stub**（旧 URL 互換）

`docs/guide` / `docs/README.md` からリンクするのは **evidence 正本のみ**とする。
