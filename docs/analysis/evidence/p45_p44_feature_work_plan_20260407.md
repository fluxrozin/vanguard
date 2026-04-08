# P4-5 / P4-4 着手ブロック（実験計画・ベースライン・テキスト列正本）

## 0. 位置づけ

| タスク        | 本書での扱い                                                      |
| ------------- | ----------------------------------------------------------------- |
| **P4-5 T5-1** | §1 実験計画（期間・指標・格子・手順）                             |
| **P4-5 T5-2** | §2 Stage1 / メタのベースライン固定                                |
| **P4-4 T4-1** | §3 テキスト由来**モデル列**の候補正本（列単位 ablation の母集団） |

手順の全体正本は `docs/spec/feature-selection-protocol.md`、タスク ID の正本は `docs/spec/future-work-track.md` §6・§7 とする。

---

## 1. P4-5 T5-1 実験計画

### 1.1 比較期間（固定）

| 項目                | 値                           | 備考                                                |
| ------------------- | ---------------------------- | --------------------------------------------------- |
| Stage1 `test_end`   | `2026-04-05`                 | 本番 TOMLに合わせる                                 |
| Stage1 `test_start` | `2025-01-01`                 | 同上                                                |
| メタ `test_end`     | Stage1 と同一 CSV 窓に揃える | 例: `meta_model_t67_fsd21_*_w13.toml` の `[period]` |

全シナリオで **同一カレンダー** とする。延長する場合は別計画書で rev を上げる。

### 1.2 採否の第一級指標

`docs/spec/methodology-and-metrics.md` §3.1 に従う。

- `roi_proxy_corrected`、`max_drawdown`、`n_bets`、下位分位・seed/期間安定性を主とする。
- 単一指標（例: logloss のみ）での最終採否は行わない。
- sklearn 参照選択子は §5.4 どおり**補助**に限定する。

### 1.3 最低実験格子（Stage1）

| セル ID           | `include_odds` | `include_expanded` | 設定ファイル（`[run].name`）                                                        | 備考 |
| ----------------- | -------------- | ------------------ | ----------------------------------------------------------------------------------- | ---- |
| A（ベースライン） | `true`         | `true`             | `configs/backtest/unified_opt_best_t67_fsd21.toml`（`unified_opt_best_t67_fsd21`）  | 既存 |
| B                 | `true`         | `false`            | `configs/backtest/unified_opt_best_t67_fsd21_p45_cell_b_expanded_off.toml`          | 新規 |
| C                 | `false`        | `true`             | `configs/backtest/unified_opt_best_t67_fsd21_p45_cell_c_odds_off.toml`              | 新規 |
| D                 | `false`        | `false`            | `configs/backtest/unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off.toml` | 新規 |

各セルで前走順位パイロットのみ追加する ablation 用 TOML（`include_prev_k_pilot = true`）: `unified_opt_best_t67_fsd21_p45_cell_a_prev_k_pilot.toml`、`unified_opt_best_t67_fsd21_p45_cell_b_expanded_off_prev_k_pilot.toml`、`unified_opt_best_t67_fsd21_p45_cell_c_odds_off_prev_k_pilot.toml`、`unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off_prev_k_pilot.toml`。手順は `p45_stage1_grid_and_prev_k_runbook.md` §2。

セル B〜D はいずれも **`[model].roi_proxy_weight_mode = "none"`**（セル A と同一）。`load_config` による構文・型検証は実施済みである。

各セルでは §2 の **その他 `[model]` / `[run]` フラグはベースラインと同一**とする（`include_odds` / `include_expanded` のみ変更）。

### 1.4 メタ鎖（P4-5 T5-4 用）

各 Stage1 セルごとに次を同一 `test_end` で実行する（`future-work-track.md` §5.2 R 表）。

1. Stage1: `profitability_runner` → `predictions.csv`
2. R2: `build_meta_dataset`（入力キーが Stage1 と一致すること）
3. R3: `meta-model-run`（`[feature_control]` は**セル別**に管理し、存在しない列を drop に含めない）

### 1.5 Target Encoding（記録事項）

`compute_target_encoding` は現行実装で `get_target_encoding_keys(expanded=False)` 固定である。`include_expanded` は主として**静的拡張列**の増減として解釈し、TE 拡張を変える改修をした場合は本書 rev を上げ `feature-selection-protocol.md` §4.3 と同期する。

### 1.6 テキスト列（P4-4 並行）

格子 **A〜D** の第一段階では、構造化コメントを **本番と同一**（`structured_comment_ablation = "sc_only"`、§3 の実効列）に固定する。列単位 ablation は §3 の母集団に対し **段階 1（単列）**から着手する（`methodology-and-metrics.md` §5.3）。

---

## 2. P4-5 T5-2 ベースライン固定

### 2.1 Stage1（本番相当）

| 項目                                        | 値                                                 |
| ------------------------------------------- | -------------------------------------------------- |
| 設定ファイル                                | `configs/backtest/unified_opt_best_t67_fsd21.toml` |
| `run.seed`                                  | `42`                                               |
| `[period].test_end`                         | `2026-04-05`                                       |
| `[period].fold_size_days`                   | `21`                                               |
| `[model].include_odds`                      | `true`                                             |
| `[model].include_expanded`                  | `true`                                             |
| `[model].tier2`                             | `true`                                             |
| `[model].include_structured_comment`        | `true`                                             |
| `[model].structured_comment_ablation`       | `sc_only`                                          |
| `[model].include_cross`                     | `true`                                             |
| `[model].include_sire_stats`                | `false`                                            |
| `[model].include_mining`                    | `false`                                            |
| `[model].include_burden`                    | `false`                                            |
| `[model].roi_proxy_weight_mode`             | `none`                                             |
| `[model].calibration_method`                | `none`                                             |
| `[run].include_structured_comment_features` | `true`                                             |
| `[run].include_expanded_stats`              | `true`                                             |
| `[run].include_mining_predictions`          | `true`                                             |

### 2.2 メタ（週次 primary 例）

| 項目                | 値                                                                            |
| ------------------- | ----------------------------------------------------------------------------- |
| 設定ファイル        | `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml` |
| `[data].input_path` | TOML 記載の `artifacts/meta_dataset/...`（Stage1 再生成後に整合）             |
| `[period].test_end` | Stage1 のカレンダー端と矛盾しないこと                                         |
| `[feature_control]` | 現行は `drop_prefixes` / `drop_columns` 空（TOML 正本どおり）                 |

### 2.3 確定オッズ（記録用）

execution-backlog 記載の正本例: `artifacts/confirmed_odds/full_confirmed_odds_t67_run_20260407_test_end_20260405.csv`（`predictions.csv` に対し `--strict`）。

---

## 3. P4-4 T4-1 列候補正本（モデル特徴名）

### 3.1 DB 棚卸し CSV との関係

`artifacts/feature_exploration/feature_column_inventory.csv` および `feature_column_inventory_shortlist.csv` は **テーブル列**の候補スコープ用である。P4-4 の列単位 ablation では、学習に入る**派生特徴名**を正本とする。

### 3.2 実装正本（コード）

`src/vanguard/analysis/features.py` の次の定数が、構造化コメント関連の**論理上の全集**である。

- `include_structured_comment=True` かつ `include_structured_comment_split=False` のとき: `_STRUCTURED_COMMENT_COLS`（`sc_*` / `ta_*` / `gap_confidence_vs_training`）
- 分離版: `_KB_STRUCTURED_COMMENT_COLS`、`_NK_STRUCTURED_COMMENT_COLS`

### 3.3 本番ベースラインでの実効列（`sc_only`）

`_apply_structured_comment_ablation`（`profitability_runner.py`）により、`structured_comment_ablation = "sc_only"` のとき **`sc_` 接頭辞のみ**が残り、`ta_*` と `gap_confidence_vs_training` は落ちる。

**段階 1 単列スクリーニングの第一母集団（固定 v1）** — 次の **11** 列（コード正本: `src/vanguard/analysis/structured_comment_ablation_toml.py` の `STRUCTURED_COMMENT_SC_ONLY_BASELINE`。`features.py` の `_STRUCTURED_COMMENT_COLS` 内 `sc_*` と一致）:

1. `sc_confidence`
2. `sc_prev_excuse`
3. `sc_prev_excuse_type_ord`
4. `sc_improvement`
5. `sc_fit_mention_ord`
6. `sc_equipment_change`
7. `sc_temperament_concern`
8. `sc_rest_context_ord`
9. `sc_gate_concern`
10. `sc_health_concern`
11. `sc_body_mention_ord`

### 3.4 `mode = "all"` 時の追加候補（段階 2 以降）

`sc_only` で落ちているが、`structured_comment_ablation = "all"`（または別モード）で検証する候補:

- `ta_overall_score`
- `ta_fitness_trend_ord`
- `ta_intensity_ord`
- `ta_movement_score`
- `ta_workmate_result_ord`
- `ta_workmate_level_ord`
- `ta_response_ord`
- `ta_body_condition_ord`
- `ta_temperament_ord`
- `gap_confidence_vs_training`

### 3.5 列単位操作の設定

- TOML: `structured_comment_ablation = "custom"` と `structured_comment_keep_features = [ ... ]` で allowlist を指定可能（既存実装）。
- 母集団の変更（コードに列追加）時は本書 **rev を上げ**、`features.py` と同期する。

---

## 4. T5-3 Stage1 実行

### 4.1 完了した作業

- セル B/C/D 用 TOML を `configs/backtest/unified_opt_best_t67_fsd21_p45_cell_*.toml` に追加した。
- `vanguard.analysis.profitability_runner.load_config` で 4 セルすべて読み込み検証済みである。

### 4.2 実行コマンド（各セル）

`artifacts/backtest/` 配下に `run.name` / タイムスタンプのディレクトリが作成される。DB 接続が必要であり **長時間**となる。

```bash
# セル A（ベースライン）
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/unified_opt_best_t67_fsd21.toml

# セル B
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/unified_opt_best_t67_fsd21_p45_cell_b_expanded_off.toml

# セル C
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/unified_opt_best_t67_fsd21_p45_cell_c_odds_off.toml

# セル D
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off.toml
```

### 4.3 実行後に本表へ追記すること

| セル | 完了日 (UTC 目安) | `predictions.csv` パス（`artifacts/backtest/...`）                                            |
| ---- | ----------------- | --------------------------------------------------------------------------------------------- |
| A    | 2026-04-07        | `unified_opt_best_t67_fsd21/20260407-194420/predictions.csv`                                  |
| B    | 2026-04-07        | `unified_opt_best_t67_fsd21_p45_cell_b_expanded_off/20260407-233244/predictions.csv`          |
| C    | 2026-04-08        | `unified_opt_best_t67_fsd21_p45_cell_c_odds_off/20260408-073745/predictions.csv`              |
| D    | 2026-04-08        | `unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off/20260408-074736/predictions.csv` |

prev_k ON 4 本のパスは `p45_stage1_grid_results_20260408.md` §2 および `artifacts/p45_runs/latest_predictions_manifest.csv` を正とする。

---

## 5. T5-0 DB 棚卸し（`feature_column_inventory` 系）

### 5.1 コマンド

```bash
uv run task analysis:report-feature-inventory-loader-gap
```

### 5.2 成果物（`artifacts/feature_exploration/`）

| ファイル                                           | 内容                                                                                         |
| -------------------------------------------------- | -------------------------------------------------------------------------------------------- |
| `p45_race_entry_stats_inventory_vs_loader_res.csv` | `race_entry_stats` の各物理列が `data_loader.py` 内で `res.<列名>` として参照されるか        |
| `p45_loader_output_vs_get_feature_columns.csv`     | ローダ最終 SELECT 列が `get_feature_columns`（全オプション ON）+ TE に含まれるか             |
| `p45_loader_columns_not_in_model_allowlist.csv`    | ローダ出力だがモデルホワイトリストに無い列（`race_id` 等のキー・生カウントは正常に含まれる） |

### 5.3 コード正本

- ローダ SQL の**列名リスト**（手動同期）: `src/vanguard/analysis/loader_merged_column_sets.py`
- 突き合わせロジック: `src/vanguard/analysis/inventory_loader_reference.py`

詳細は `docs/spec/feature-selection-protocol.md` §2.1 を参照する。

---

## 6. 次アクション（残り）

1. **T5-0（継続）**: §5 のコマンドを SQL 変更のたびに再実行し、`referenced_as_res_column=false` の列から追加候補を優先度付けする。
2. **T5-3（Stage1 格子 + prev_k）**: **完了**（証跡: `p45_stage1_grid_results_20260408.md`、再開ログ `artifacts/p45_runs/p45_resume_20260407T223743Z.log`）。
3. **T5-4（メタ鎖）**: **完了**（`uv run python scripts/p45_run_step3_meta_chain.py --scenarios all`、出力 `artifacts/meta_model/p45_chain/`）。格子のみ再実行する場合は `uv run task analysis:p45-meta-from-latest-grid`（`--scenarios grid`）。
4. **Step 4 / T5-5 採否**: `p45_step4_adoption_checklist.md` に従い、§3.1 第一級指標で対照する。**中間集計**: `uv run task analysis:p45-t5-collect-metrics` → `docs/analysis/evidence/p45_t5_metrics_20260408.md`。
5. **P4-4 段階 1 実行**: `uv run task analysis:generate-p44-structured-comment-ablation-configs` 後、`manifest.csv` の各 TOML に `profitability_runner` を掛け、証跡に要約する（`methodology-and-metrics.md` §5.3.1）。

---

## 7. 改訂

| 日付       | 内容                                                                                                                             |
| ---------- | -------------------------------------------------------------------------------------------------------------------------------- |
| 2026-04-07 | 初版（T5-1 / T5-2 / T4-1 ブロック完了）                                                                                          |
| 2026-04-07 | T5-3: セル B/C/D 用 TOML 追加・`load_config` 検証・§4 実行手順を追記                                                             |
| 2026-04-07 | T5-0: 棚卸しスクリプト・`loader_merged_column_sets.py`・§5 を追加                                                                |
| 2026-04-07 | P4-4: §5.3.1・`structured_comment_ablation_toml.py`・`analysis:generate-p44-structured-comment-ablation-configs`                 |
| 2026-04-08 | T5-3/T5-4 完了を反映: §4.3 に `predictions.csv` 相対パス、§6 次アクション更新、証跡 `p45_stage1_grid_results_20260408.md` を参照 |
| 2026-04-08 | T5-5 中間: `analysis:p45-t5-collect-metrics`・`p45_t5_metrics_20260408.md` を §6 に追記                                          |
| 2026-04-08 | T5-5: `daily_summary` 由来の日次・ISO 週次 n_bets 分位、メタ `scenario_summary` 最大 n_bets を集計スクリプトに追加               |
