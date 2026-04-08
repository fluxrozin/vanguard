# P4-5 Stage1 格子（§5）と前走パイロット ablation の実行手順

正本は `docs/spec/feature-selection-protocol.md` §5・§6 および `docs/analysis/evidence/p45_p44_feature_work_plan_20260407.md` §1.3 である。

## 1. オッズ × expanded の 4 セル（必須）

| セル | `include_odds` | `include_expanded` | 設定ファイル                                                                        |
| ---- | -------------- | ------------------ | ----------------------------------------------------------------------------------- |
| A    | `true`         | `true`             | `configs/backtest/unified_opt_best_t67_fsd21.toml`                                  |
| B    | `true`         | `false`            | `configs/backtest/unified_opt_best_t67_fsd21_p45_cell_b_expanded_off.toml`          |
| C    | `false`        | `true`             | `configs/backtest/unified_opt_best_t67_fsd21_p45_cell_c_odds_off.toml`              |
| D    | `false`        | `false`            | `configs/backtest/unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off.toml` |

セル C・D は `[model].roi_proxy_weight_mode = "none"` とし、オッズ特徴オフと整合させる（`feature-selection-protocol.md` §4.2）。

## 2. 前走順位パイロット（各セルでベースライン対 `include_prev_k_pilot=true`）

いずれも `[run].include_previous_features = true` とする（列がローダで結合される前提）。

| セル | `include_prev_k_pilot` | 設定ファイル                                                                                     |
| ---- | ---------------------- | ------------------------------------------------------------------------------------------------ |
| A    | `false`                | `configs/backtest/unified_opt_best_t67_fsd21.toml`                                               |
| A    | `true`                 | `configs/backtest/unified_opt_best_t67_fsd21_p45_cell_a_prev_k_pilot.toml`                       |
| B    | `false`                | `configs/backtest/unified_opt_best_t67_fsd21_p45_cell_b_expanded_off.toml`                       |
| B    | `true`                 | `configs/backtest/unified_opt_best_t67_fsd21_p45_cell_b_expanded_off_prev_k_pilot.toml`          |
| C    | `false`                | `configs/backtest/unified_opt_best_t67_fsd21_p45_cell_c_odds_off.toml`                           |
| C    | `true`                 | `configs/backtest/unified_opt_best_t67_fsd21_p45_cell_c_odds_off_prev_k_pilot.toml`              |
| D    | `false`                | `configs/backtest/unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off.toml`              |
| D    | `true`                 | `configs/backtest/unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off_prev_k_pilot.toml` |

## 2.1 結果記録

実行後は `docs/analysis/evidence/p45_stage1_grid_results_template.md` を複製し、日付付きファイル名で指標を記入する（`feature-selection-protocol.md` §8）。

## 3. 実行コマンド例（DB 要・長時間）

```bash
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/unified_opt_best_t67_fsd21.toml \
  --output-root artifacts/backtest
```

`--config` を上表のパスに差し替える。成果物は `artifacts/backtest/<run.name>/<timestamp>/` 以下に出力される。

## 4. 採否の記録

`feature-selection-protocol.md` §3.1 の第一級指標と、シナリオ別 `predictions.csv` のパスを `docs/analysis/evidence/` に表形式で残す（`feature-selection-protocol.md` §8）。テンプレ: `p45_stage1_grid_results_template.md`。

## 5. 手順 1〜4 を順に一括で進める場合

| 手順 | 内容                                                                | コマンド（リポジトリルート）                                                                                                                                                                                    |
| ---- | ------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1〜2 | Stage1 格子 4 本 + prev_k ON 4 本＝**計 8 本**（**長時間・DB 要**） | `chmod +x scripts/run_p45_steps_1_and_2.sh` のうえ `./scripts/run_p45_steps_1_and_2.sh` または `uv run task analysis:p45-stage1-grid-and-prevk`。中断時は `scripts/run_p45_steps_1_and_2_resume_from_cell_c.sh` |
| 補助 | 最新 `predictions.csv` の manifest                                  | `uv run python scripts/p45_find_latest_predictions.py`                                                                                                                                                          |
| 3    | メタ CSV 生成 + メタ学習（**DB 要**）。既定は格子 4 セルのみ        | `uv run task analysis:p45-meta-from-latest-grid`（`--fair-compare` を付けたい場合は `scripts/p45_run_step3_meta_chain.py` を直接実行し引数を追加）                                                              |
| 4    | 採否・spec 同期                                                     | `p45_step4_adoption_checklist.md` を埋める                                                                                                                                                                      |

Step 3 の `--scenarios`: `grid`（4 セル） / `prevk`（4 本） / `all`（8 本）。詳細は `scripts/p45_run_step3_meta_chain.py --help`。
