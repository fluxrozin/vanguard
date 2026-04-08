# P4-5 Stage1 格子・前走パイロット ablation 結果（2026-04-08 記録）

`p45_stage1_grid_results_template.md` の複製である。第一級指標の定義は `docs/spec/methodology-and-metrics.md` §3.1 および `docs/spec/feature-selection-protocol.md` §3.1。

## 0. ここまでの作業確認

| 項目                                         | 状態     | 参照                                                                                                                                                                  |
| -------------------------------------------- | -------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Stage1 再開バッチ（セル C・D + prev_k 4 本） | 完走     | `artifacts/p45_runs/p45_resume_20260407T223743Z.log` 末尾 `再開バッチ完了。`                                                                                          |
| Stage1 初回バッチ（セル A・B）               | 先行完走 | `artifacts/p45_runs/p45_stage1_steps_1_and_2_20260407T104418Z.log`                                                                                                    |
| 最新 `predictions.csv` manifest              | 生成済み | `artifacts/p45_runs/latest_predictions_manifest.csv`（`uv run python scripts/p45_find_latest_predictions.py`）                                                        |
| Step 3 メタ鎖（格子 4 + prev_k 4）           | 完走     | `uv run python scripts/p45_run_step3_meta_chain.py --scenarios all` → ログ上 `p45 step3 meta chain 完了`、出力 `artifacts/meta_model/p45_chain/meta_p45_*/20260408-*` |

| 項目              | 値                                                                                       |
| ----------------- | ---------------------------------------------------------------------------------------- |
| 記録日 (JST 目安) | 2026-04-08                                                                               |
| Git コミット      | `80e7a1b51473f498ede2bf8202561a5c88e181d7`                                               |
| DB / 環境メモ     | ログ上 `jvstable_db` @ LAN（`profitability_runner` / `build_meta_dataset` 実行時と同一） |

## 1. オッズ × expanded（4 セル）

代表値は各 run の `report.md` Summary の **`best_roi` / `best_max_drawdown` / `best_n_bets`**（閾値スイープ上の最良代表）。`methodology-and-metrics.md` §3.1 の **`roi_proxy_corrected`** は確定オッズ補正など別手順の値であり、本表は Stage1 レポート直読の代理指標である。

| セル | `include_odds` | `include_expanded` | `[run].name`                                                  | 成果物ディレクトリ（`artifacts/backtest/...`）                                | `best_roi`（代表） | `best_max_drawdown` | `best_n_bets` | 備考                                                                 |
| ---- | -------------- | ------------------ | ------------------------------------------------------------- | ----------------------------------------------------------------------------- | ------------------ | ------------------- | ------------- | -------------------------------------------------------------------- |
| A    | true           | true               | `unified_opt_best_t67_fsd21`                                  | `unified_opt_best_t67_fsd21/20260407-194420`                                  | 1.165              | -0.1%               | 173           | `run_meta.json` decision: PASS                                       |
| B    | true           | false              | `unified_opt_best_t67_fsd21_p45_cell_b_expanded_off`          | `unified_opt_best_t67_fsd21_p45_cell_b_expanded_off/20260407-233244`          | 1.505              | -0.2%               | 101           | expanded オフ。`run_meta.json` decision: FAIL（件数不足: 101 < 150） |
| C    | false          | true               | `unified_opt_best_t67_fsd21_p45_cell_c_odds_off`              | `unified_opt_best_t67_fsd21_p45_cell_c_odds_off/20260408-073745`              | 0.734              | -0.5%               | 418           | オッズ特徴オフ。decision: FAIL（ROI ゲート）                         |
| D    | false          | false              | `unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off` | `unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off/20260408-074736` | 0.735              | -0.7%               | 592           | オッズ・expanded オフ。decision: FAIL（ROI ゲート）                  |

## 2. 前走順位パイロット（各セルでベースライン対 `include_prev_k_pilot=true`）

`predictions.csv` はリポジトリルートからの相対パス。差分は同一セル内の **`best_roi`（prev_k − ベース）** を数値のみ記載した（§3.1 の総合判定は別途）。

| セル | ベースライン `predictions` パス                                                                                  | prev_k オン `predictions` パス                                                                                                | 差分メモ（`best_roi` 差） |
| ---- | ---------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------- | ------------------------- |
| A    | `artifacts/backtest/unified_opt_best_t67_fsd21/20260407-194420/predictions.csv`                                  | `artifacts/backtest/unified_opt_best_t67_fsd21_p45_cell_a_prev_k_pilot/20260408-075649/predictions.csv`                       | +0.144（1.165 → 1.309）   |
| B    | `artifacts/backtest/unified_opt_best_t67_fsd21_p45_cell_b_expanded_off/20260407-233244/predictions.csv`          | `artifacts/backtest/unified_opt_best_t67_fsd21_p45_cell_b_expanded_off_prev_k_pilot/20260408-080613/predictions.csv`          | -0.135（1.505 → 1.370）   |
| C    | `artifacts/backtest/unified_opt_best_t67_fsd21_p45_cell_c_odds_off/20260408-073745/predictions.csv`              | `artifacts/backtest/unified_opt_best_t67_fsd21_p45_cell_c_odds_off_prev_k_pilot/20260408-081657/predictions.csv`              | -0.024（0.734 → 0.710）   |
| D    | `artifacts/backtest/unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off/20260408-074736/predictions.csv` | `artifacts/backtest/unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off_prev_k_pilot/20260408-082705/predictions.csv` | +0.049（0.735 → 0.784）   |

## 3. メタ（Step 3）出力パス（参照用）

`artifacts/meta_model/p45_chain/` 配下。最新タイムスタンプ（2026-04-08 実行分）の例:

- `meta_p45_unified_opt_best_t67_fsd21/20260408-085446`
- `meta_p45_unified_opt_best_t67_fsd21_p45_cell_b_expanded_off/20260408-090337`
- `meta_p45_unified_opt_best_t67_fsd21_p45_cell_c_odds_off/20260408-091228`
- `meta_p45_unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off/20260408-092047`
- `meta_p45_unified_opt_best_t67_fsd21_p45_cell_a_prev_k_pilot/20260408-092900`
- `meta_p45_unified_opt_best_t67_fsd21_p45_cell_b_expanded_off_prev_k_pilot/20260408-093714`
- `meta_p45_unified_opt_best_t67_fsd21_p45_cell_c_odds_off_prev_k_pilot/20260408-094510`
- `meta_p45_unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off_prev_k_pilot/20260408-095322`

## 4. 解釈（任意）

- 高相関・グループ相互作用: `feature-selection-protocol.md` §8.3
- 本記録時点では **採否は未確定**（`p45_step4_adoption_checklist.md` を参照）
