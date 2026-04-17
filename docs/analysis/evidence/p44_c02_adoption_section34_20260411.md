# P4-4 c02 採用 — `feature-selection-protocol.md` §3.4 進行記録（2026-04-11）

**採用候補**: Stage1 は **`configs/backtest/p44_stage2_high_n_cell/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003.toml`**（`structured_comment_keep_features` から **`sc_prev_excuse`・`sc_prev_excuse_type_ord` を除外**）。戦略は **1x1** `ev_thresholds = [0.30]`・`odds_slippage_rates = [0.03]`。**`min_bets = 150` 維持**。

**根拠の数値比較**: [`p44_stage2_baseline_portfolio_20260411.md`](p44_stage2_baseline_portfolio_20260411.md) **§4**・**§4.4**。

## A. 着手前

- [x] **合格ライン**: §3.1（ROI 代理・DD・`n_bets` 等）および P4-4 正本ポリシー（`methodology-and-metrics.md` §5.3.2・§5.3.4 項 5）。単一指標のみでの最終採否は行わない。
- [x] **比較期間・seed・Stage1 TOML**: `[period]` は `train_start=2023-04-01`・`test_end=2026-04-05`・`fold_size_days=21`・`seed=42`（採用 TOML どおり）。
- [x] **本番に載せるシナリオ**: Stage1 は **c02 正本 TOML**、戦略セルは **EV 0.30・スリッページ 3%**（週次・推奨側の整合は **E/F** で別途合議）。

## B. コード・ローダ・TOML

- [x] **`[model]` と列集合**: `custom` ablation + keep リストは `profitability_runner` 契約どおり（`load_config` は `tests/unit/test_p45_profitability_toml_load.py` の `test_p44_stage2_high_n_cell_profitability_toml_loads` で担保）。
- [x] **ローダ変更**: 本採用では **SQL / loader 変更なし**（該当なし）。
- [x] **Stage1 TOML 正本**: 上記 `p44_stage2_high_n_cell` パス。
- [x] **`[period]`**: メタ TOML の `fold_size_days` 等は Stage1 と**別パラメータ**である（混同しない）。

## C. Stage1 学習成果物

- [x] **`profitability_runner` 完走**: `artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003/20260411-052200/`（`predictions.csv`・`run_meta.json`・`report.md`）。
- [ ] **Stage1 エクスポート TOML**: 本番コンテナ用に `unified_opt_*_stage1_export.toml` を切り出す場合は **`operations-guide.md` §5.1**（**E** と同時に実施）。

## D. メタ鎖（データセット → 学習）

**コマンド**（`--include-baseline` で A0 対照・`--fair-compare` で週次推奨オフ）:

```bash
uv run python scripts/p44_run_ablation_meta_chain.py \
  --manifest configs/backtest/p44_c02_adoption_meta_manifest.csv \
  --include-baseline \
  --fair-compare \
  --meta-dataset-dir artifacts/meta_dataset/p44_c02_adoption \
  --meta-generated-dir artifacts/p44_c02_adoption_meta_generated \
  --meta-output-root artifacts/meta_model/p44_c02_adoption_chain
```

**実行**: **2026-04-11** 完走（所要 **約 17 分**・exit 0）。baseline の Stage1 入力は `artifacts/backtest/unified_opt_best_t67_fsd21/20260407-194420/predictions.csv`（当時最新タイムスタンプ。§4 表の `20260407-194411` とは 1 Run 差し替わり）。

- [x] **`build_meta_dataset`**: 下表。
- [x] **`meta_model_runner`**: 下表。
- [x] **`[feature_control]`**: 両 Run とも `drop_prefixes` / `drop_columns` は空（`run_meta.json` の `feature_control`）。
- [x] **`test_end` と週次 week-label**: c02 の `predictions.csv` に対し **F** の strict エクスポートを実施（`missing_keys=0`）。**新週到達後の P0-A** は従来どおり `execution-backlog.md`。

### D.1 成果物パス

| 鍵                | `build_meta_dataset` 出力 CSV                                                                                                       | 生成メタ TOML                                                                                                                           | `meta_model_runner` の `run_dir`                                                                                                                      |
| ----------------- | ----------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| baseline（A0）    | `artifacts/meta_dataset/p44_c02_adoption/unified_opt_best_t67_fsd21_meta_dataset.csv`                                               | `artifacts/p44_c02_adoption_meta_generated/meta_p44_baseline_unified_opt_best_t67_fsd21_fair.toml`                                      | `artifacts/meta_model/p44_c02_adoption_chain/meta_p44_baseline_unified_opt_best_t67_fsd21_fair/20260411-091935/`                                      |
| c02 `high_n_cell` | `artifacts/meta_dataset/p44_c02_adoption/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003_meta_dataset.csv` | `artifacts/p44_c02_adoption_meta_generated/meta_p44_unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003_fair.toml` | `artifacts/meta_model/p44_c02_adoption_chain/meta_p44_unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003_fair/20260411-092750/` |

### D.2 メタ要約（`run_meta.json`・`fair_compare=true`）

`rows_scoped` はいずれも **60342**。`best_scenario` はメタ層の閾値探索の 1 点であり **Stage1 の `best_n_bets` とは別物**である。

| 鍵                | `n_features` | `mean_mae` | `mean_pr_auc` | `best_roi_proxy_corrected`（`best_scenario`） |
| ----------------- | -----------: | ---------: | ------------: | --------------------------------------------: |
| baseline（A0）    |           58 |   0.562292 |      0.291369 |                                         0.618 |
| c02 `high_n_cell` |           60 |   0.562351 |  **0.293747** |                                     **0.756** |

**読み方**: **公平比較（`fair_compare`）**の範囲では **c02 の `mean_pr_auc` が baseline よりわずかに高い**。`best_roi_proxy_corrected` も c02 側が高いが、**`n_bets` が極小（9〜11）**のシナリオに依存するため、**本番採否は §3.1 の複合判断・週次 P0-A**に委ねる。Stage1 側の比較は引き続き [`p44_stage2_baseline_portfolio_20260411.md`](p44_stage2_baseline_portfolio_20260411.md) **§4** を正とする。

## E. 推論バンドル（本番コンテナ・API）

- [x] **`artifacts/models` への `stage1_*` 同期**: c02 Run の `models/` を **`artifacts/models/`** に上書きコピー（`cp -a`）。時刻: **2026-04-11**（`stage1_model.joblib` 等が **20260411-052200** 由来）。
- [x] **API キャッシュ破棄**: リポジトリ直下で **`docker compose restart api`** を実行（**2026-04-11**・exit 0）。別ホストでは同相当の再起動または `invalidate_cache()` を実施すること。
- [x] **主レーン メタの再学習（本番用・`fair_compare=false`）**: `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml` の **`[data] input_path`** を c02 メタ CSV に更新し、  
       `uv run python -m vanguard.analysis.meta_model_runner --config configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml --output-root artifacts/meta_model`  
       を実行。**Run**: `artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260411-121819/`（`predictions_meta.csv`・`run_meta.json`）。`mean_pr_auc=0.293747`・`n_features=60`・`fair_compare=false`。

## F. 運用ゲート（strict 確定オッズ）

- [x] **c02 `predictions` キー整合**:  
       `uv run python scripts/export_confirmed_odds_for_predictions.py --predictions-path artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003/20260411-052200/predictions.csv --output-path artifacts/confirmed_odds/full_confirmed_odds_c02_p44_adoption_20260411_test_end_20260405.csv --strict`  
       → **`missing_keys=0`**（**2026-04-11**）。
- [x] **P0-A（新週到達後）**: **2026w15** を `execution-backlog.md` の「P0-A 実施記録（2026w15）」に記録（2026-04-16）。

## G. 文書・変更管理

- [x] **`methodology-and-metrics.md` §4.3**・**`operations-guide.md` §5.4.2**・本証跡・`results-history.md` §6.7・`execution-backlog.md`・`feature-selection-protocol.md` 改訂履歴を同期（**2026-04-11**）。**§H（shadow 再整合）**を追記したうえで **§G を再同期**した。

## H. shadow レーン（stepe）の再生成・再学習（2026-04-11）

**位置づけ**: shadow は **第1段 `unified_opt_p24_stepe_catboost_blend_w098_w13`**（CatBoost 系 stepe）由来のメタ CSV を用い、主レーン（c02 LGBM）と**別系統の第1段**で比較する。主レーンを c02 に載せ替えたあとも、**stepe 第1段の `predictions.csv` は既存 Run を再利用**し、メタ入力 CSV と第2段学習のみ頭から取り直した。

### H.1 `build_meta_dataset`（stepe）

```bash
uv run python -m vanguard.analysis.build_meta_dataset \
  --predictions-path artifacts/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13/20260407-055939/predictions.csv \
  --config configs/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13.toml \
  --output-path artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds_stepe_w098_w13.csv \
  --odds-snapshot t6 \
  --partial-predictions-odds-fallback \
  --confirmed-odds-source artifacts/confirmed_odds/full_confirmed_odds_t67_run_20260407_test_end_20260405.csv \
  --return-clip-max 20.0
```

- **成果物**: `artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds_stepe_w098_w13.csv`（**output_rows=128478**・`confirmed_missing=0`・`summary.json` 同ディレクトリ）。

### H.2 `meta_model_runner`（shadow）

```bash
uv run python -m vanguard.analysis.meta_model_runner \
  --config configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml \
  --output-root artifacts/meta_model
```

- **Run**: `artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13/20260411-123511/`（`predictions_meta.csv`・`run_meta.json`）。
- **要約**（`run_meta.json`）: `rows_scoped=60342`・`n_features=58`・`mean_pr_auc≈0.29375`・`fair_compare=false`。

**読み方**: メタ入力 CSV の行数は stepe 側で 128478 だが、メタ学習の **スコープは 60342**（主レーンと同窓）。週次 `run-weekly-pipeline` の `--shadow-config-path` は従来どおり本 TOML を用いる。

## 改訂履歴

| 日付       | 内容                                                                                                                                                                                  |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-04-11 | 初版（A〜D・公平比較メタ鎖）                                                                                                                                                          |
| 2026-04-11 | **E〜G**: `artifacts/models` 同期・主レーン `meta_model_runner`・strict 確定オッズ・正本 spec / backlog / results-history 更新                                                        |
| 2026-04-11 | **追記**: `docker compose restart api`・`operations-guide.md` §5.4.1（`predictions_meta` 明示例）・`unified_opt_best_t67_fsd21.toml` 先頭コメント（`build_meta_dataset` は c02 TOML） |
| 2026-04-11 | **§H**: shadow（stepe）`build_meta_dataset` 再生成・`meta_model_runner` 再学習・`meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml` 先頭コメント                  |
