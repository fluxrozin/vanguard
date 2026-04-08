# P4-5 Stage1 バッチ（手順 1〜2）起動記録

| 項目           | 値                                                                                             |
| -------------- | ---------------------------------------------------------------------------------------------- |
| 起動日時 (UTC) | 2026-04-07T10:44:18+00:00                                                                      |
| コマンド       | `nohup bash scripts/run_p45_steps_1_and_2.sh`（`OUTPUT_ROOT=artifacts/backtest`）              |
| ログ           | `artifacts/p45_runs/p45_stage1_steps_1_and_2_20260407T104418Z.log`                             |
| 内容           | Step 1: 格子 A〜D（4 本）→ Step 2: prev_k ON（4 TOML）。**合計 8 本**の `profitability_runner` |

## 完了確認

ログ末尾に各 `profitability_runner` の「利益見積もりラン完了」が **合計 8 回**出ること。プロセス監視はログを `tail -f` するのが確実である（`p45_stage1_batch_interrupted_20260408.md` は中断時の調査例）。

## 完了後に実行する手順（3→4）

1. **Step 3**: `uv run task analysis:p45-meta-from-latest-grid`（必要なら `--scenarios all` 等は `scripts/p45_run_step3_meta_chain.py --help`）
2. **補助**: `uv run python scripts/p45_find_latest_predictions.py`
3. **Step 4**: `docs/analysis/evidence/p45_step4_adoption_checklist.md` を埋める。Stage1 指標は `p45_stage1_grid_results_template.md` の複製に転記する。

正本手順は `docs/analysis/evidence/p45_stage1_grid_and_prev_k_runbook.md` §5 である。
