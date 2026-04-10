# P4-4 T4-3〜T4-6: 構造化コメント単列 ablation 証跡テンプレ

`methodology-and-metrics.md` §5.3.2〜5.3.4・`future-work-track.md` §6 の**列単位採否**用。生成 TOML は `uv run task analysis:generate-p44-structured-comment-ablation-configs`（出力は `configs/backtest/generated_p44_sc_ablation/`、`manifest.csv` で一覧可）。**2026-04-10 再生成**: `n_configs=11`（`manifest.csv` 正本）。

## 必須 1 行（T4-5）

> **相関注意**: テキスト由来列の間に強い相関がある場合、単列 ablation は**相互作用を過小評価**しうる。段階 2 の結果を優先し、単列結果のみで本番採否しないこと。

## 記入テンプレ

| 項目                      | 値                                                                                        |
| ------------------------- | ----------------------------------------------------------------------------------------- |
| 記録日                    | YYYY-MM-DD                                                                                |
| Git（任意）               | `<commit>`                                                                                |
| 母集団                    | `p45_p44_feature_work_plan_20260407.md` §3.3 の **N 列** 等                               |
| 落とした列（段階 1 セル） | `sc_xxx`                                                                                  |
| Run ディレクトリ          | `artifacts/backtest/<run.name>/<timestamp>/`                                              |
| 第一級指標（§3.1）        | `best_roi` / `max_drawdown` / `n_bets`（`report.md` または `run_meta.json` 要約から転記） |
| 採否（その列）            | 採用 / 保留 / 却下 + 一文理由                                                             |

## 段階 2（組み合わせ）用の追記表

| 組み合わせ ID | 残す列集合 | Run パス | 第一級指標要約 | 採否 |
| ------------- | ---------- | -------- | -------------- | ---- |
| C-01          | …          | …        | …              | …    |

## 実ランの集約

- 全セル完走後、`p45_stage1_grid_results_*.md` 様式の一覧表にまとめてもよい。
- 本番反映は `feature-selection-protocol.md` §3.4 を経ること。

---

## 改訂履歴

| 日付       | 内容                                                 |
| ---------- | ---------------------------------------------------- |
| 2026-04-10 | 初版（T4-5 テンプレ・T4-3 結果整理用）               |
| 2026-04-10 | ジェネレータ再実行メモ（`n_configs=11`）を冒頭に追記 |
