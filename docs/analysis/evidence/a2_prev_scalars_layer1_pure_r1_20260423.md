# A2: 前走スカラー結合 ON（Layer1 純粋・本番近似 DataFrame）— R1 証跡（2026-04-23）

## 1. 仮説（1 行）

`include_previous_features=true` で **`prev_position` / `prev_last_3f` / `prev_speed_nishida`**（および既存ホワイトリストの **`interval_days`**）を結合すると、**同一 `[period]`・`layer1_pure`** のまま **`mean_logloss_calibrated` が改善する**。

## 2. リーク境界の正本

[`feature-selection-protocol.md` §11](../../spec/feature-selection-protocol.md#11-リーク境界と前走データ)（前走の定義・§11.3）・前走の `post_*` は対象レースより前の確定情報としてリークではない（§11.3）。

## 3. 設定

| 項目                      | 値                                                                                                                                                                                                            |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| TOML                      | `configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on.toml`                                                                                                                                |
| ベースとの差分            | [`layer1_pure_lane_reference_prefer_full_dataset.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset.toml) と同一だが **`include_previous_features=true`**、`[run].name` のみ変更 |
| `layer1_pure` / 禁止 JSON | 変更なし（`configs/layer1_pure/banned_feature_columns.json`）                                                                                                                                                 |
| 学習列                    | `get_feature_columns` 既定の `_PREV_AND_INTERVAL_COLS`（前走 3 列 + `interval_days`）および観測フラグ等                                                                                                       |

## 4. スモーク R1（期間 CLI 短縮・`p51` §3.3 と同帯）

```bash
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on.toml \
  --output-root artifacts/backtest \
  --run-name-suffix _r1_smoke_prev_on_20260423 \
  --train-start 2024-01-01 --train-end 2024-08-31 \
  --test-start 2024-09-01 --test-end 2025-03-31
```

| 指標                        | 値                                                                                                              |
| --------------------------- | --------------------------------------------------------------------------------------------------------------- |
| DataFrame                   | **122** 列・59133 行（前走ロード `rows=53097`）                                                                 |
| `build_features`            | `n_features=89`、`null_rate=3.5%`                                                                               |
| WF                          | `n_folds=5`、`total_predictions=45083`                                                                          |
| **mean_logloss_calibrated** | **≈0.2348**                                                                                                     |
| `run_dir`                   | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_r1_smoke_prev_on_20260423/20260423-204400/` |
| 欠損特徴ログ                | **なし**（`prev_*` が結合されている）                                                                           |

## 5. フル期間 R1（TOML 正本 `[period]`）

```bash
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on.toml \
  --output-root artifacts/backtest \
  --run-name-suffix _r1_fullperiod_prev_on_20260423
```

| 指標                        | 値                                                                                                                   |
| --------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| DataFrame                   | **122** 列・94288 行                                                                                                 |
| `build_features`            | `n_features=89`、`null_rate=3.5%`                                                                                    |
| WF                          | `n_folds=9`、`n_static=54`、`n_features`（fold 内）=**56**、`total_predictions=80517`                                |
| **mean_logloss_calibrated** | **≈0.2314**（`mean_logloss_raw≈0.2305`）                                                                             |
| `run_dir`                   | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_r1_fullperiod_prev_on_20260423/20260423-205210/` |
| `decision`                  | **FAIL**（`run_meta.json`: ROI 不足 **≈0.755**）                                                                     |

## 6. 対照（前走オフ・同一本番近似スパイン）

| Run                                                                                                             | `include_previous_features` | DataFrame 列 | mean_logloss_calibrated | ROI（`run_meta` 要約） |
| --------------------------------------------------------------------------------------------------------------- | --------------------------- | ------------ | ----------------------- | ---------------------- |
| [`p51_workstream_a_ops_rerun_20260423.md`](p51_workstream_a_ops_rerun_20260423.md) §3.4.2（loader decouple 後） | false                       | 73           | **≈0.2369**             | ≈0.726                 |
| **本証跡 §5**                                                                                                   | true                        | 122          | **≈0.2314**             | ≈0.755                 |

- **logloss**: 前走スカラー結合で **約 0.0055 改善**（同一期間・同一戦略格子の前提で比較）。
- **ROI プロキシ**: 依然 **`min_roi` 未達**だが、対照 Run より **約 +2.9pp**（0.726 → 0.755）。採否は [`feature-selection-protocol.md`](../../spec/feature-selection-protocol.md) と `[acceptance]` に従う。
- **`top_features`（`run_meta.json`）**: `prev_position`・`prev_speed_nishida` が上位に入る。

## 7. メタ鎖（R2 + R3）

### 7.1 短窓プローブ（t6 **strict** inner join・同一確定オッズ）

`--partial-predictions-odds-fallback` **なし**で `--odds-snapshot t6` とすると、80517 行のうち **t6 が付く行のみ**が残る。本スパインでは **`output_rows=12381`**（`race_date` **2025-01-05〜2025-03-30**・ユニーク日数 28）。`dropped_missing_t30=68136`。確定オッズ: **`artifacts/confirmed_odds/full_confirmed_odds_p0a_2026w16_test_end_20260419.csv`**、`confirmed_missing=0`。

**解釈**: §7.2〜§7.5 は **本番 `meta_model_t67_*` の代理ではない**（極短窓・`[text_embedding]` **OFF**）。鎖通過と ON/OFF 相対差の記録が目的である。

### 7.2 R2 コマンド（前走 ON）

```bash
uv run python -m vanguard.analysis.build_meta_dataset \
  --predictions-path artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_r1_fullperiod_prev_on_20260423/20260423-205210/predictions.csv \
  --output-path artifacts/meta_dataset/layer1_pure_prev_on/meta_dataset_layer1_pure_prev_on_r1_20260423.csv \
  --config configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on.toml \
  --confirmed-odds-source artifacts/confirmed_odds/full_confirmed_odds_p0a_2026w16_test_end_20260419.csv \
  --odds-snapshot t6
```

- **成果物**: 上記 `output-path`、`artifacts/meta_dataset/layer1_pure_prev_on/meta_dataset_layer1_pure_prev_on_r1_20260423.summary.json`。

### 7.3 R2 コマンド（前走オフ・対照）

[`p51_workstream_a_ops_rerun_20260423.md`](p51_workstream_a_ops_rerun_20260423.md) §3.4.2 の R1 `predictions.csv` を入力に、`--config` は **前走オフ**の `layer1_pure_lane_reference_prefer_full_dataset.toml`。

```bash
uv run python -m vanguard.analysis.build_meta_dataset \
  --predictions-path artifacts/backtest/layer1_pure_lane_reference_full_dataset_r1_fullperiod_loader_decouple_20260424/20260423-201159/predictions.csv \
  --output-path artifacts/meta_dataset/layer1_pure_prev_on/meta_dataset_layer1_pure_prev_off_r1_loader_decouple.csv \
  --config configs/backtest/layer1_pure_lane_reference_prefer_full_dataset.toml \
  --confirmed-odds-source artifacts/confirmed_odds/full_confirmed_odds_p0a_2026w16_test_end_20260419.csv \
  --odds-snapshot t6
```

- **成果物**: `artifacts/meta_dataset/layer1_pure_prev_on/meta_dataset_layer1_pure_prev_off_r1_loader_decouple.csv`（**行数 12381**・ON 側と同一キー集合）。

### 7.4 R3 メタ runner（同一プローブ TOML系）

| 鎖       | TOML                                                                                                                                               | `run_dir`                                                                                    |
| -------- | -------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------- |
| 前走 ON  | [`meta_model_layer1_pure_prev_on_chain_probe_20260423.toml`](../../../configs/backtest/meta_model_layer1_pure_prev_on_chain_probe_20260423.toml)   | `artifacts/meta_model/meta_model_layer1_pure_prev_on_chain_probe_20260423/20260423-211258/`  |
| 前走オフ | [`meta_model_layer1_pure_prev_off_chain_probe_20260423.toml`](../../../configs/backtest/meta_model_layer1_pure_prev_off_chain_probe_20260423.toml) | `artifacts/meta_model/meta_model_layer1_pure_prev_off_chain_probe_20260423/20260423-211737/` |

```bash
uv run task analysis:meta-model-run -- --config configs/backtest/meta_model_layer1_pure_prev_on_chain_probe_20260423.toml
uv run task analysis:meta-model-run -- --config configs/backtest/meta_model_layer1_pure_prev_off_chain_probe_20260423.toml
```

プローブ共通: `[period]` `train_start=2025-01-01` / `test_end=2025-03-31` / `fold_size_days=7` / `min_train_days=14`、`[text_embedding].enabled=false`（入力 CSV に `kb_training_brief` 無しのため）。

### 7.5 R3 指標対照（`run_meta.json`）

| 鎖       | `rows_scoped` | `mean_mae` | `mean_pr_auc` | `best_scenario.n_bets` | `best_scenario.roi` |
| -------- | ------------: | ---------: | ------------: | ---------------------: | ------------------: |
| 前走 ON  |         12381 |     ≈0.545 |    **≈0.277** |                     55 |              ≈0.698 |
| 前走オフ |         12381 |     ≈0.546 |        ≈0.265 |                     95 |              ≈0.953 |

- **PR-AUC**: 前走 ON 側がやや高い（同一窓・同一 runner 設定）。
- **ベストシナリオ ROI**: 閾値・ガードレールは **未最適化のプローブ値**（`thresholds=[-0.5]`）のため、**絶対値は解釈しない**。相対では前走 ON の方が **`n_bets` が少なく ROI は低め**に出ている（閾値感度の影響が大きい）。

### 7.6 長窓（`--partial-predictions-odds-fallback`・**80517 行**）

t6 欠損行に **`predictions.odds`** を補完する（CLI ヘルプどおり **T-30 優先・欠損のみ代用**）。**`dropped_missing_t30=0`**・`used_predictions_odds_fallback=true`・`confirmed_missing=0`。`race_date` は **2023-07-15〜2025-03-30**（ユニーク日数 185）。

**注意**: `odds_t30` の一部が **発走前オッズ（`predictions.odds`）由来**になる。Split Odds（特徴=t30 系・決済=確定）の解釈は [`meta_market_column_boundary_20260423.md`](meta_market_column_boundary_20260423.md) と整合させること。

#### R2（前走 ON）

```bash
uv run python -m vanguard.analysis.build_meta_dataset \
  --predictions-path artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_r1_fullperiod_prev_on_20260423/20260423-205210/predictions.csv \
  --output-path artifacts/meta_dataset/layer1_pure_prev_on/meta_dataset_layer1_pure_prev_on_r1_partial_t6_fb.csv \
  --config configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on.toml \
  --confirmed-odds-source artifacts/confirmed_odds/full_confirmed_odds_p0a_2026w16_test_end_20260419.csv \
  --odds-snapshot t6 \
  --partial-predictions-odds-fallback
```

#### R2（前走オフ）

```bash
uv run python -m vanguard.analysis.build_meta_dataset \
  --predictions-path artifacts/backtest/layer1_pure_lane_reference_full_dataset_r1_fullperiod_loader_decouple_20260424/20260423-201159/predictions.csv \
  --output-path artifacts/meta_dataset/layer1_pure_prev_on/meta_dataset_layer1_pure_prev_off_r1_partial_t6_fb.csv \
  --config configs/backtest/layer1_pure_lane_reference_prefer_full_dataset.toml \
  --confirmed-odds-source artifacts/confirmed_odds/full_confirmed_odds_p0a_2026w16_test_end_20260419.csv \
  --odds-snapshot t6 \
  --partial-predictions-odds-fallback
```

#### R3（Stage1 WF に揃えた `[period]`・`fold_size_days=21`・`min_train_days=120`）

| 鎖       | TOML                                                                                                                                                           | `run_dir`                                                                                          |
| -------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| 前走 ON  | [`meta_model_layer1_pure_prev_on_longwf_partial_t6_20260423.toml`](../../../configs/backtest/meta_model_layer1_pure_prev_on_longwf_partial_t6_20260423.toml)   | `artifacts/meta_model/meta_model_layer1_pure_prev_on_longwf_partial_t6_20260423/20260423-213334/`  |
| 前走オフ | [`meta_model_layer1_pure_prev_off_longwf_partial_t6_20260423.toml`](../../../configs/backtest/meta_model_layer1_pure_prev_off_longwf_partial_t6_20260423.toml) | `artifacts/meta_model/meta_model_layer1_pure_prev_off_longwf_partial_t6_20260423/20260423-213339/` |

```bash
uv run task analysis:meta-model-run -- --config configs/backtest/meta_model_layer1_pure_prev_on_longwf_partial_t6_20260423.toml
uv run task analysis:meta-model-run -- --config configs/backtest/meta_model_layer1_pure_prev_off_longwf_partial_t6_20260423.toml
```

共通: `[text_embedding].enabled=false`（同一理由）。`thresholds=[-0.5]` は **未最適化**。

#### R3 指標対照（80517 行スコープ）

| 鎖       | `rows_scoped` | `mean_mae` | `mean_pr_auc` | `best_scenario.roi`（参考） |
| -------- | ------------: | ---------: | ------------: | --------------------------: |
| 前走 ON  |         80517 |    ≈0.5491 |        ≈0.290 |                      ≈0.772 |
| 前走オフ |         80517 |    ≈0.5491 |    **≈0.306** |                      ≈0.683 |

- **解釈**: 同一メタ runner 設定・同一行数では、**`mean_pr_auc` は前走オフがやや高い**。Stage1 では logloss が前走 ON 優位（§6）であり、**第1段と第2段で信号が入れ替わる**可能性がある。閾値・特徴ドロップ・本番 `meta_model_t67_*` 系への接続は別作業とする。

### 7.7 本番形メタ TOML クローン（`meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13` 相当）

[`meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml`](../../../configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml) の **`[model]` / `[strategy]` / `[period]` / `[text_embedding]` / `[feature_control]`** を転記し、**`[data].input_path` と `[run].name` のみ** §7.6 の partial t6 メタ CSV に差し替えた研究用 TOMLを追加した。

| 鎖       | TOML                                                                                                                                                                             | `run_dir`                                                                                                   |
| -------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| 前走 ON  | [`meta_model_t67_layer1_pure_prev_on_partial_t6_v1w13_clone_20260423.toml`](../../../configs/backtest/meta_model_t67_layer1_pure_prev_on_partial_t6_v1w13_clone_20260423.toml)   | `artifacts/meta_model/meta_model_t67_layer1_pure_prev_on_partial_t6_v1w13_clone_20260423/20260423-214257/`  |
| 前走オフ | [`meta_model_t67_layer1_pure_prev_off_partial_t6_v1w13_clone_20260423.toml`](../../../configs/backtest/meta_model_t67_layer1_pure_prev_off_partial_t6_v1w13_clone_20260423.toml) | `artifacts/meta_model/meta_model_t67_layer1_pure_prev_off_partial_t6_v1w13_clone_20260423/20260423-214303/` |

**本番 `v1_w13` との意図的差分（1 点）**: `[operations].auto_apply_weekly_recommendation=false`（オフライン研究で `progress.json` を触らないため）。

```bash
uv run task analysis:meta-model-run -- --config configs/backtest/meta_model_t67_layer1_pure_prev_on_partial_t6_v1w13_clone_20260423.toml
uv run task analysis:meta-model-run -- --config configs/backtest/meta_model_t67_layer1_pure_prev_off_partial_t6_v1w13_clone_20260423.toml
```

**事実ログ**: `[period]`（`train_start=2025-01-01`・`test_end=2026-04-19`）とメタ CSV の交差は **ユニーク日数 28・`rows_scoped=12381`** のみ。`min_train_days=120` は **`effective=27`** に調整される（本番メタ CSV のような長窓でない限り、**同一ハイパラでも WF 挙動は本番と一致しない**）。`text_embedding.enabled=true` は **DB `race_comments_embeddings` から結合**され、ログ上 **`coverage=100%`**（`n_embeddings=12492`）。

#### `run_meta.json` 要約（参考）

| 鎖       | `n_features` | `mean_mae` | `mean_pr_auc` | `best_scenario.n_bets` |
| -------- | -----------: | ---------: | ------------: | ---------------------: |
| 前走 ON  |           53 |    ≈0.6213 |        ≈0.310 |                      0 |
| 前走オフ |           53 |    ≈0.6212 |    **≈0.319** |                      1 |

- **解釈**: 本クローンは **「本番メタ設定をメタ runner に食わせる」**ところまでの接続確認である。`[strategy].min_odds=5.0` 等は **本番どおり**だが、**データが 28 日しかない**ためベストシナリオの賭け数はほぼ出ない。**本番比較**は、c02 正本メタ CSV のような **長い `race_date` 軸**で同じ `v1_w13` を回したうえで行う（[`execution-backlog.md`](../../guide/execution-backlog.md) primary 記載）。

### 7.8 本番主レーン c02 メタ CSV ベースライン（`v1_w13` 同一設定・オフライン）

[`meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml`](../../../configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml) と **同一の `[data]` / `[period]` / `[model]` / `[strategy]` / `[text_embedding]`** で、`[run].name` と **`[operations].auto_apply_weekly_recommendation=false`** のみ変えた比較用 TOML:

- [`meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13_offline_baseline_compare_20260423.toml`](../../../configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13_offline_baseline_compare_20260423.toml)
- **成果物**: `artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13_offline_baseline_compare_20260423/20260423-220732/`

```bash
uv run task analysis:meta-model-run -- --config configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13_offline_baseline_compare_20260423.toml
```

ログ: **`rows_scoped=62357`**、`embedding` **`coverage≈99.98%`**（`n_embeddings=62817`）。

#### §7.7〜§7.8 横並び（同一 runner 系・数値は `run_meta.json`）

| 入力                                                     | `rows_scoped` | `n_features` | `mean_mae` | `mean_pr_auc` |
| -------------------------------------------------------- | ------------: | -----------: | ---------: | ------------: |
| **c02 正本**（主レーン）                                 |         62357 |           60 | **≈0.572** |        ≈0.285 |
| **c02 正本を Layer1 strict 窓キーに inner join**（§7.9） |         12381 |           60 |     ≈0.623 |        ≈0.276 |
| Layer1 純粋・前走 **OFF**・partial t6（§7.7）            |         12381 |           53 |     ≈0.621 |    **≈0.319** |
| Layer1 純粋・前走 **ON**・partial t6（§7.7）             |         12381 |           53 |     ≈0.621 |        ≈0.310 |
| c02 列・Layer1 キー matched（§7.10・80517 行）           |         80517 |           60 |     ≈0.552 |        ≈0.302 |
| Layer1 partial t6 ネイティブ（§7.10・80517 行）          |         80517 |           53 |     ≈0.551 |        ≈0.296 |

- **注意**: 上表の **62357 vs 12381** 行は日付軸が異なる。**同一 `rows_scoped=12381`** では **c02 列（`n_features=60`）** と **Layer1 メタ列（53）** を比較できるが、**ターゲット分布・特徴セットが異なる**ため、MAE / PR-AUC は **ランキング指標としてのみ**参照する。
- **本番 `v1_w13.toml` は未変更**（本節の TOMLは比較専用）。

### 7.9 c02 メタを Layer1 strict 窓と同一キーに揃えた `v1_w13` オフライン

§7.1 の **strict t6** 窓（`race_date` **2025-01-01〜2025-03-31**・**12381** 行）について、`meta_dataset_layer1_pure_prev_on_r1_partial_t6_fb.csv` の **`(race_id, horse_number, race_date)`** をキーに、c02 正本メタ CSV（§7.8 と同一ファイル）へ **inner join** した。欠損キー **0**（c02 側に全行存在）。

**成果物**

- メタ CSV: `artifacts/meta_dataset/layer1_pure_prev_on/c02_meta_matched_layer1_keys_2025q1_20260423.csv`（**12381** 行・**54** 列＝c02 正本と同列集合）
- TOML: [`meta_model_t67_c02_matched_layer1_keys_2025q1_v1w13_offline_20260423.toml`](../../../configs/backtest/meta_model_t67_c02_matched_layer1_keys_2025q1_v1w13_offline_20260423.toml)
- `run_dir`: `artifacts/meta_model/meta_model_t67_c02_matched_layer1_keys_2025q1_v1w13_offline_20260423/20260423-221136/`

```bash
uv run task analysis:meta-model-run -- --config configs/backtest/meta_model_t67_c02_matched_layer1_keys_2025q1_v1w13_offline_20260423.toml
```

**事実ログ**: `rows_scoped=12381`（§7.7 と同一）、`n_features=60`、`min_train_days` **`effective=27`**（§7.7 と同様）、embedding **`coverage=100%`**。

#### `run_meta.json` 要約（§7.7 前走 ON と同一行スコープ）

| 入力                                | `n_features` | `mean_mae` | `mean_pr_auc` | `best_scenario.n_bets` |
| ----------------------------------- | -----------: | ---------: | ------------: | ---------------------: |
| c02・キー一致（本節）               |           60 |     ≈0.623 |        ≈0.276 |                      4 |
| Layer1・前走 ON・partial t6（§7.7） |           53 |     ≈0.621 |        ≈0.310 |                      0 |

- **解釈**: **MAE はほぼ同水準**だが、**PR-AUC は Layer1 メタ列の方が高い**（同一 runner・同一本番閾値格子・同一 28 日 WF 縮退の範囲）。**第2段メタの「本番列セット」が必ずしも短窓 PR-AUC では優位ではない**一方、賭け数・ROI は閾値・`min_odds` 感度が強い。**長期 c02 全期間**（§7.8）との整合は別次元である。

### 7.10 80517 行フル窓：`v1_w13` 同一設定で c02 列 vs Layer1 メタ列

§7.6 の partial t6 メタ（**80517** 行・`race_date` **2023-07-15〜2025-03-30**）について、c02 正本メタ CSV（§7.8 と同一ファイル）と **`(race_id, horse_number, race_date)` の inner join** を **全行**に実行した。**欠損キー 0**（[`layer1-decision-layer-spec.md`](../../spec/layer1-decision-layer-spec.md) §4.4）。

**成果物**

- メタ CSV: `artifacts/meta_dataset/layer1_pure_prev_on/c02_meta_matched_layer1_partial80517_20260423.csv`（**80517** 行・**54** 列）
- TOML（c02 列・キー=Layer1）: [`meta_model_t67_c02_matched_layer1_partial80517_v1w13_offline_20260423.toml`](../../../configs/backtest/meta_model_t67_c02_matched_layer1_partial80517_v1w13_offline_20260423.toml) → `artifacts/meta_model/meta_model_t67_c02_matched_layer1_partial80517_v1w13_offline_20260423/20260423-221701/`
- TOML（Layer1 メタ列・同一 `[period]`）: [`meta_model_t67_layer1_pure_prev_on_partial_t6_v1w13_fullwindow_offline_20260423.toml`](../../../configs/backtest/meta_model_t67_layer1_pure_prev_on_partial_t6_v1w13_fullwindow_offline_20260423.toml) → `artifacts/meta_model/meta_model_t67_layer1_pure_prev_on_partial_t6_v1w13_fullwindow_offline_20260423/20260423-221741/`

共通: **`[period]`** `train_start="2023-04-01"` / `test_end="2025-03-31"` / `fold_size_days=30` / `min_train_days=120`、**`[model]` / `[strategy]` / `[text_embedding]`** は本番 `v1_w13` と同一、`[operations].auto_apply_weekly_recommendation=false`。

```bash
uv run task analysis:meta-model-run -- --config configs/backtest/meta_model_t67_c02_matched_layer1_partial80517_v1w13_offline_20260423.toml
uv run task analysis:meta-model-run -- --config configs/backtest/meta_model_t67_layer1_pure_prev_on_partial_t6_v1w13_fullwindow_offline_20260423.toml
```

#### `run_meta.json` 要約（同一 `rows_scoped`）

| 入力                            | `rows_scoped` | `n_features` | `mean_mae` | `mean_pr_auc` |
| ------------------------------- | ------------: | -----------: | ---------: | ------------: |
| c02 列（Layer1 キーに matched） |         80517 |           60 |     ≈0.552 |    **≈0.302** |
| Layer1 partial t6 ネイティブ    |         80517 |           53 | **≈0.551** |        ≈0.296 |

- **Embedding**: 両ラン **`coverage=100%`**（ログ `n_embeddings=81249`）。
- **解釈**: **同一日付軸・同一 runner・同一本番閾値**では、**MAE は Layer1 メタ列がわずかに良い**、**PR-AUC は c02 列がわずかに良い**。§7.9（12381 行）では PR-AUC が Layer1 優位であったため、**指標・窓依存**がある。§7.6 の `longwf_partial_t6`（`[text_embedding]` OFF・別 `[model]`）とは **直接比較しない**。

### 7.11 本番近似 Stage1（c02）鎖の `build_meta_dataset` → `v1_w13`（同一 `[period]`・80517 キー）

**目的**: §9 の「本番鎖 `build_meta_dataset` 出力」を **Layer1 partial t6 と同一 `[period]`（`train_start=2023-04-01`・`test_end=2025-03-31`）**でオフライン完走させ、§7.10 の canonical c02 inner join 結果と **数値が一致するか**を確認する。

1. **R2**: `artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003/20260421-102151/predictions.csv` を入力に、[`unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003.toml`](../../../configs/backtest/p44_stage2_high_n_cell/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003.toml) で **`build_meta_dataset`**（`--odds-snapshot t6`・`--partial-predictions-odds-fallback`）。**成果物**: `artifacts/meta_dataset/layer1_pure_prev_on/meta_dataset_c02_stage1_predictions_partial_t6_fb_20260424.csv`（**130493** 行・`summary.json` 参照）、`race_date` **2023-07-15〜2025-03-30** 帯は **80517** 行で、Layer1 partial t6 メタと **キー 100% 一致**（欠損キー 0）。
2. **R3**: [`meta_model_t67_c02_stage1_predictions_partial_t6_v1w13_offline_20260424.toml`](../../../configs/backtest/meta_model_t67_c02_stage1_predictions_partial_t6_v1w13_offline_20260424.toml) → `artifacts/meta_model/meta_model_t67_c02_stage1_predictions_partial_t6_v1w13_offline_20260424/20260423-225402/`。

**`run_meta.json` 要約**: `rows_scoped=80517`、`n_features=60`、`mean_mae≈0.552`、`mean_pr_auc≈0.302`（§7.10 の **canonical c02 matched** と同一。**理由は §7.12・H1**）。

### 7.12 研究仮説と H1 検証（メタ行の恒等）

**仮説 H1〜H4** の定義・**H1 の CSV 突合**（80517 行・共通列の差分なし）: [`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](a2_prev_research_hypotheses_and_h1_verify_20260424.md)。

- **要点**: `c02_meta_matched_layer1_partial80517_20260423.csv` と `meta_dataset_c02_stage1_predictions_partial_t6_fb_20260424.csv`（同一日窓）は **列集合一致**かつ **数値列は実質同一**（`pred_proba` 等の差分 0）。したがって §7.10 と §7.11 の `v1_w13` 指標一致は **入力メタ行が恒等**であることの帰結である。

## 8. 単列 ablation（追加列を足す場合）

本証跡の Stage1 差分は、すでに **`prev_position` / `prev_last_3f` / `prev_speed_nishida` の 3 列ブロック**の有無に相当する（`interval_days` は両鎖で利用）。**さらに 1 列ずつ**足す研究は [`feature-selection-protocol.md` §11](../../spec/feature-selection-protocol.md#11-リーク境界と前走データ)・同 §8〜10 に従い、**別証跡 1 枚につき 1 列**とする。

### 8.1 実走（2026-04-24・§8.5 正本外）

実装: `get_feature_columns(..., include_prev_scalar_block=...)` / **`include_interval_days`**（既定 `true`）と **`include_prev_position` / `include_prev_last_3f` / `include_prev_speed_nishida`**（いずれも既定 `true`・`include_prev_scalar_block=true` のときのみ有効）および **`[model]`** の同名キー。単位は **(1) interval のみ**、**(2) `prev_k` パイロット列ブロック**（`prev1_position`〜等・**複数列**だが §8.1 優先 2 の実体として 1 本に集約）、**(3) 前走3列のみ**（`include_interval_days=false`・H8）、**(4) 1 列単位の除外**（H9〜H11: 各スカラー列を **1 本ずつ** off）、**(5) 負荷ブロック**（`include_burden=false`・**H12**）、**(6) Tier2 ブロック**（`tier2=false`・**H13**・`_TIER2_COLS` 除外）、**(7) クロスブロック追加**（`include_cross=true`・**H14**・`_CROSS_COLS` 追加）、**(8) 種牡馬 PiT 成績ブロック追加**（`include_sire_stats=true`・**H15**・`_SIRE_STATS_COLS` 追加）、**(9) 合成特徴ブロック**（`include_synthetic=true`・**H16**・`market_consensus` / `odds_deviation` は **Layer1 純粋＋禁止 JSON** で学習から **除外**されうる。実効は主に `weather_ord` / `running_style_ord` / `weight_per_distance` 等）、**(10) DM/TM マイニング**（`[run].include_mining_predictions=true` かつ `include_mining=true`・**H17**・`_MINING_COLS`。データ結合と学習列を **1 ablation** とみなす）、**(11) 条件マッチ拡張**（**H18**・`[model].include_expanded=true`・`_EXPANDED_STATS_COLS`・run 節の include_expanded_stats は母艦と同型）、**(12) interval のみ学習列に prev_k パイロットを追加**（**H19**・`include_prev_scalar_block=false`かつ`include_prev_k_pilot=true`・§8.1 行 14）、**(13) LambdaRank 補助ブレンド**（**H20**・`ranking_aux_mode=blend`・`ranking_aux_weight=0.15`・§8.1 行 15）、**(14) LambdaRank 補助ブレンドの weight 感度（低）**（**H21**・`ranking_aux_mode=blend`・`ranking_aux_weight=0.10`・§8.1 行 16）、**(15) LambdaRank 補助ブレンドの weight 感度（高）**（**H22**・`ranking_aux_mode=blend`・`ranking_aux_weight=0.20`・§8.1 行 17）、**(16) LambdaRank 補助ブレンドの weight 感度（最低）**（**H23**・`ranking_aux_mode=blend`・`ranking_aux_weight=0.05`・§8.1 行 18）、**(17) LambdaRank 補助ブレンドの weight 感度（H20–H22 補間）**（**H24**・`ranking_aux_mode=blend`・`ranking_aux_weight=0.175`・§8.1 行 19）、**(18) LambdaRank 補助ブレンドの weight 感度（H21–H20 補間）**（**H25**・`ranking_aux_mode=blend`・`ranking_aux_weight=0.125`・§8.1 行 20）、**(19) LambdaRank 補助ブレンドの weight 感度（H25–H20 中点）**（**H26**・`ranking_aux_mode=blend`・`ranking_aux_weight=0.1375`・§8.1 行 21）、**(20) ROI プロキシ重み linear**（**H27**・H20 と同型の`ranking_aux`のまま**`roi_proxy_weight_mode=linear`**・§8.1 行 22）、**(21) ROI プロキシ重み sqrt**（**H28**・H20 と同型の`ranking_aux`のまま**`roi_proxy_weight_mode=sqrt`**・§8.1 行 23）、**(22) Platt 校正**（**H29**・H20 と同型の特徴・`ranking_aux`のまま**`calibration_method=platt`**（H20は`isotonic`）・§8.1 行 24）、**(23) 校正なし**（**H30**・H20 と同型のまま**`calibration_method=none`**・§8.1 行 25）、**(24) GBDT アンサンブル**（**H31**・H20 と同型のまま**`ensemble=true`**（既定 LGBM/CatBoost ブレンド）・§8.1 行 26）、**(25) LGBM 重み 0.75**（**H32**・H31 と同型のまま**`ensemble_lgbm_weight=0.75`**（H31 既定 0.5）・§8.1 行 27）、**(26) LGBM 重み 0.85**（**H33**・H32 と同型のまま**`ensemble_lgbm_weight=0.85`**（H32=0.75）・§8.1 行 28）、**(27) 校正なし**（**H34**・H33 と同型のまま**`calibration_method=none`**（H33 は `isotonic`）・§8.1 行 29）、**(28) XGBoost 三脚**（**H35**・H34 と同型のまま**`ensemble_include_xgboost=true`**（P4-1）・§8.1 行 30）、**(29) 補助 LambdaRank なし**（**H36**・H35 と同型のまま**`ranking_aux_mode=none`**・§8.1 行 31）。

**共通スモーク窓**（§4 と同一 CLI）: `--train-start 2024-01-01` `--train-end 2024-08-31` `--test-start 2024-09-01` `--test-end 2025-03-31`。

| 優先 | 内容                                                                                                                                                  | TOML                                                                                                                                                                                                                                                                             | `run_dir`                                                                                                                                                                              | `mean_logloss_calibrated` | `decision` |
| ---: | ----------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------: | ---------- |
|    1 | **`interval_days` のみ**（`include_prev_scalar_block=false`・前走ロードは ON）                                                                        | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_interval_only_20260424.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_interval_only_20260424.toml)                                                                             | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_interval_only_smoke_20260424/20260423-223255/`                                                                     |               **≈0.2369** | FAIL       |
|    2 | **前走順位パイロット ON**（`include_prev_k_pilot=true`）                                                                                              | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_prev_k_pilot_20260424.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_prev_k_pilot_20260424.toml)                                                                               | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_prev_k_pilot_smoke_20260424/20260423-223909/`                                                                      |               **≈0.2339** | FAIL       |
|    3 | **前走3列のみ**（`include_prev_scalar_block=true`・`include_interval_days=false`・H8）                                                                | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_prev3_no_interval_days_20260424.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_prev3_no_interval_days_20260424.toml)                                                           | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_prev3_no_interval_days_smoke_h8_prev3_no_interval_20260424/20260424-003119/`                                       |               **≈0.2356** | FAIL       |
|    4 | **`prev_speed_nishida` のみ学習から除外**（H9・他3列＋`interval_days` は維持）                                                                        | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_drop_prev_speed_nishida_20260424.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_drop_prev_speed_nishida_20260424.toml)                                                         | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_drop_prev_speed_nishida_smoke_h9_drop_prev_speed_nishida_20260424/20260424-004545/`                                |               **≈0.2363** | FAIL       |
|    5 | **`prev_position` のみ学習から除外**（H10）                                                                                                           | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_drop_prev_position_20260424.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_drop_prev_position_20260424.toml)                                                                   | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_drop_prev_position_smoke_h10_drop_prev_position_20260424/20260424-005651/`                                         |               **≈0.2372** | FAIL       |
|    6 | **`prev_last_3f` のみ学習から除外**（H11）                                                                                                            | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_drop_prev_last_3f_20260424.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_drop_prev_last_3f_20260424.toml)                                                                     | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_drop_prev_last_3f_smoke_h11_drop_prev_last_3f_20260424/20260424-010243/`                                           |               **≈0.2352** | FAIL       |
|    7 | **負荷2列を学習から除外**（`include_burden=false`・H12）                                                                                              | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_drop_burden_20260423.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_drop_burden_20260423.toml)                                                                                 | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_drop_burden_smoke_h12_drop_burden_20260423/20260424-012326/`                                                       |               **≈0.2353** | FAIL       |
|    8 | **Tier2 ブロックを学習から除外**（`tier2=false`・H13）                                                                                                | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_tier2_false_20260423.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_tier2_false_20260423.toml)                                                                                 | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_tier2_false_smoke_h13_tier2_false_20260423/20260424-013523/`                                                       |               **≈0.2371** | FAIL       |
|    9 | **クロスブロックを学習に追加**（`include_cross=true`・H14）                                                                                           | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_cross_true_20260423.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_cross_true_20260423.toml)                                                                                   | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_cross_true_smoke_h14_cross_true_20260423/20260424-014517/`                                                         |               **≈0.2351** | FAIL       |
|   10 | **種牡馬 PiT 成績を学習に追加**（`include_sire_stats=true`・H15）                                                                                     | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_sire_stats_true_20260423.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_sire_stats_true_20260423.toml)                                                                         | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_sire_stats_true_smoke_h15_sire_stats_true_20260423/20260424-102408/`                                               |               **≈0.2347** | FAIL       |
|   11 | **合成特徴ブロックを学習列プールに追加**（`include_synthetic=true`・H16・市場系2列は禁止JSONで学習外）                                                | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_synthetic_true_20260424.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_synthetic_true_20260424.toml)                                                                           | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_synthetic_true_smoke_h16_synthetic_true_20260424/20260424-104220/`                                                 |               **≈0.2207** | PASS       |
|   12 | **DM/TM マイニング予測を結合し学習列に追加**（`include_mining_predictions`+`include_mining`・H17）                                                    | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_mining_true_20260424.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_mining_true_20260424.toml)                                                                                 | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_mining_true_smoke_h17_mining_true_20260424/20260424-105255/`                                                       |               **≈0.2282** | FAIL       |
|   13 | **条件マッチ拡張特徴を学習列に含める**（`include_expanded=true`・H18）                                                                                | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_expanded_true_20260424.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_expanded_true_20260424.toml)                                                                             | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_expanded_true_smoke_h18_expanded_true_20260424/20260424-110824/`                                                   |               **≈0.2352** | FAIL       |
|   14 | **`interval_days` のみ学習列 + `prev_k` パイロット ON**（`include_prev_scalar_block=false`・`include_prev_k_pilot=true`・H19）                        | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_interval_only_prev_k_pilot_true_20260424.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_interval_only_prev_k_pilot_true_20260424.toml)                                         | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_interval_only_prev_k_pilot_smoke_h19_interval_only_prev_k_pilot_20260424/20260424-171615/`                         |                **0.2348** | FAIL       |
|   15 | **LambdaRank 補助ブレンド**（`ranking_aux_mode=blend`・`ranking_aux_weight=0.15`・H20・母艦 `prev_on` と同型の前走・`ensemble=false`）                | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_20260424.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_20260424.toml)                                                                     | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_smoke_h20_ranking_aux_blend_20260424/20260424-173424/`                                           |                **0.2336** | FAIL       |
|   16 | **LambdaRank 補助ブレンド（weight 感度・低）**（`ranking_aux_mode=blend`・`ranking_aux_weight=0.10`・H21・他は行 15 と同型）                          | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w010_20260424.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w010_20260424.toml)                                                           | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w010_smoke_h21_ranking_aux_blend_w010_20260424/20260424-184757/`                                 |                **0.2340** | FAIL       |
|   17 | **LambdaRank 補助ブレンド（weight 感度・高）**（`ranking_aux_mode=blend`・`ranking_aux_weight=0.20`・H22・他は行 15 と同型）                          | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w020_20260424.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w020_20260424.toml)                                                           | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w020_smoke_h22_ranking_aux_blend_w020_20260424/20260424-190735/`                                 |                **0.2327** | FAIL       |
|   18 | **LambdaRank 補助ブレンド（weight 感度・最低）**（`ranking_aux_mode=blend`・`ranking_aux_weight=0.05`・H23・他は行 15 と同型）                        | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w005_20260424.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w005_20260424.toml)                                                           | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w005_smoke_h23_ranking_aux_blend_w005_20260424/20260424-194227/`                                 |                **0.2344** | FAIL       |
|   19 | **LambdaRank 補助ブレンド（weight 感度・H20–H22 補間）**（`ranking_aux_mode=blend`・`ranking_aux_weight=0.175`・H24・他は行 15 と同型）               | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0175_20260424.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0175_20260424.toml)                                                         | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w0175_smoke_h24_ranking_aux_blend_w0175_20260424/20260424-200603/`                               |                **0.2334** | FAIL       |
|   20 | **LambdaRank 補助ブレンド（weight 感度・H21–H20 補間）**（`ranking_aux_mode=blend`・`ranking_aux_weight=0.125`・H25・他は行 15 と同型）               | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0125_20260425.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0125_20260425.toml)                                                         | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w0125_smoke_h25_ranking_aux_blend_w0125_20260425/20260424-205930/`                               |                **0.2339** | FAIL       |
|   21 | **LambdaRank 補助ブレンド（weight 感度・H25–H20 中点）**（`ranking_aux_mode=blend`・`ranking_aux_weight=0.1375`・H26・他は行 15 と同型）              | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w01375_20260426.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w01375_20260426.toml)                                                       | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w01375_smoke_h26_ranking_aux_blend_w01375_20260426/20260425-011555/`                             |                **0.2338** | FAIL       |
|   22 | **ROI プロキシ重み linear**（H20 と同型の `ranking_aux` blend 0.15・**`roi_proxy_weight_mode=linear`**・H27）                                         | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_roi_proxy_linear_20260426.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_roi_proxy_linear_20260426.toml)                                   | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_roi_proxy_linear_smoke_h27_roi_proxy_linear_20260426/20260425-013328/`                           |                **0.2463** | FAIL       |
|   23 | **ROI プロキシ重み sqrt**（H20 と同型の `ranking_aux` blend 0.15・**`roi_proxy_weight_mode=sqrt`**・H28）                                             | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_roi_proxy_sqrt_20260426.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_roi_proxy_sqrt_20260426.toml)                                       | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_roi_proxy_sqrt_smoke_h28_roi_proxy_sqrt_20260426/20260425-014957/`                               |                **0.2403** | FAIL       |
|   24 | **Platt 校正**（H20 と同型の `ranking_aux` blend 0.15・**`calibration_method=platt`**・H29・`roi_proxy_weight_mode=none`）                            | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_calib_platt_20260426.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_calib_platt_20260426.toml)                                             | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_calib_platt_smoke_h29_calib_platt_20260426/20260425-023140/`                                     |                **0.2364** | FAIL       |
|   25 | **校正なし**（H20 と同型の `ranking_aux` blend 0.15・**`calibration_method=none`**・H30・`roi_proxy_weight_mode=none`）                               | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_calib_none_20260426.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_calib_none_20260426.toml)                                               | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_calib_none_smoke_h30_calib_none_20260426/20260425-033525/`                                       |                **0.2299** | FAIL       |
|   26 | **GBDT アンサンブル**（H20 と同型の `ranking_aux` blend 0.15・**`ensemble=true`**・H31・`calibration_method=isotonic`・`roi_proxy_weight_mode=none`） | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_20260426.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_20260426.toml)                                                   | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_smoke_h31_ensemble_20260426/20260425-072042/`                                           |                **0.2317** | FAIL       |
|   27 | **LGBM 重み 0.75**（H31 と同型の `ensemble`+`ranking_aux`・**`ensemble_lgbm_weight=0.75`**・H32・H31 既定 0.5 との対比）                              | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w075_20260426.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w075_20260426.toml)                               | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w075_smoke_h32_ensemble_lgbm_w075_20260426/20260425-074353/`                       |                **0.2324** | FAIL       |
|   28 | **LGBM 重み 0.85**（H32 同型の `ensemble`+`ranking_aux`・**`ensemble_lgbm_weight=0.85`**・H33・H32=0.75 との対比）                                    | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_20260426.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_20260426.toml)                               | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_smoke_h33_ensemble_lgbm_w085_20260426/20260426-143008/`                       |                **0.2298** | FAIL       |
|   29 | **校正なし**（H33 同型の `ensemble`+`ranking_aux`・**`calibration_method=none`**・H34・H33 は `isotonic`）                                            | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_none_20260426.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_none_20260426.toml)         | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_none_smoke_h34_ensemble_lgbm_w085_calib_none_20260426/20260426-144523/` |                **0.2276** | FAIL       |
|   30 | **XGBoost 三脚**（H34 同型の `ensemble`+`ranking_aux`+`calibration_method=none`・**`ensemble_include_xgboost=true`**・H35・P4-1）                     | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_none_xgb_20260426.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_none_xgb_20260426.toml) | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_none_xgb_smoke_h35_ensemble_xgb_20260426/20260427-003800/`              |                **0.2295** | FAIL       |
|   31 | **補助 LambdaRank なし**（H35 同型の三脚+`calibration_method=none` だが **`ranking_aux_mode=none`**・H36）                                            | [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ensemble_lgbm_w085_calib_none_xgb_no_ranking_aux_20260428.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ensemble_lgbm_w085_calib_none_xgb_no_ranking_aux_20260428.toml)       | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ensemble_lgbm_w085_calib_none_xgb_no_ranking_aux_smoke_h36_no_ranking_aux_20260428/20260427-024534/`               |                **0.2310** | FAIL       |

**対照（§4・同一窓・前走 3 列ブロック ON・パイロット無し）**: `mean_logloss_calibrated≈0.2348`（`layer1_pure_lane_reference_full_dataset_prev_on_r1_smoke_prev_on_20260423/20260423-204400/`）。

- **解釈**: **interval のみ**は対照より **悪化**（0.2348 → 0.2369）。**`prev_k` パイロット**は対照より **わずかに改善**（0.2348 → 0.2339）だが **`decision` はいずれも FAIL**。**H19（行 14）**は **interval のみに `prev_k` パイロットのみ追加**（3 列スカラーは学習外）で **0.2348**（行1 の 0.2369 より改善し **対照と同水準**・行2 の 0.2339 よりは劣る）— `run_meta.json` の `top_features` に **`prev1_position` / `prev2_position`** が現れ、パイロットが **3 列の一部の代替信号**として効いている読み。`decision` は **FAIL**（[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](a2_prev_research_hypotheses_and_h1_verify_20260424.md) §3.15）。**H20（行 15）**は **`ranking_aux_mode=blend`・weight=0.15** で **0.2336**（対照より改善・行2 の 0.2339 よりわずかに良い）だが **`decision` は FAIL**（同証跡 §3.16）。**H21（行 16）**は **weight=0.10** で **0.2340**（対照よりわずかに改善・H20 より劣る・行2 の 0.2339 とほぼ同水準）だが **`decision` は FAIL**（同証跡 §3.17）。**H22（行 17）**は **weight=0.20** で **0.2327**（H20・行2・対照のいずれより logloss は良い）だが **`decision` は FAIL**（同証跡 §3.18・ROI は H21 より悪化）。**H23（行 18）**は **weight=0.05** で **0.2344**（対照よりわずかに改善・H21・H20・行2 より劣る）だが **`decision` は FAIL**（同証跡 §3.19・ROI ≈0.681）。**H24（行 19）**は **weight=0.175** で **0.2334**（H20 より logloss 改善・H22 より劣る）だが **`decision` は FAIL**（同証跡 §3.20・ROI ≈0.596・H22 より悪化）。**H25（行 20）**は **weight=0.125** で **0.2339**（H21 の 0.2340 と H20 の 0.2336 の**間**）だが **`decision` は FAIL**（同証跡 §3.21・ROI ≈0.687・H21 の ≈0.725 より悪く H22 の ≈0.646 より良い）。**H26（行 21）**は **weight=0.1375**（H25 と H20 の**中点**）で **0.2338**（H25 より logloss 僅かに良く H20 よりは劣る）だが **`decision` は FAIL**（同証跡 §3.22・ROI ≈0.635・H25 より悪く H24 よりは良い）。**H27（行 22）**は **H20 と同一の `ranking_aux`（blend・0.15）**のまま **`roi_proxy_weight_mode=linear`** とし **0.2463**（H20 の **0.2336** より **明らかに悪化**）だが **`decision` は FAIL**（同証跡 §3.23・ROI ≈0.657）。**H28（行 23）**は同じ **`ranking_aux`** のまま **`roi_proxy_weight_mode=sqrt`** とし **0.2403**（H20 より悪化・**H27 より校正 logloss は改善**）だが **`decision` は FAIL**（同証跡 §3.24・`scenario_summary.csv` の best シナリオ ROI **≈0.858**）。**H29（行 24）**は **`calibration_method=platt`**（他は行 15 と同型・`isotonic` の H20 と対比）で **0.2364**（行 15 の **0.2336** より **校正 logloss は悪化**・`mean_logloss_raw=0.2315`）だが **`decision` は FAIL**（同証跡 §3.25・ROI **≈0.713**）。**H30（行 25）**は **`calibration_method=none`** で **0.2299**（**`none` では集約 `mean_logloss_calibrated` = `mean_logloss_raw`・素の葉確率 logloss**）— **行 15 の 0.2336（isotonic 後）とは定義が異なる**が、**H20 実走 `fold_summary` の素 logloss を `n_test` 加重**すると **≈0.2314**（`.../smoke_h20_.../20260424-173424/`）で **H30 の素（≈0.2298）はわずかに良い**一方、**ROI は H30（`scenario_summary` ≈0.569）が H20（`run_meta` ≈0.619）より悪い**（同証跡 §3.26）。**`decision` は FAIL**。**H31（行 26）**は **H20 と同型**のまま **`ensemble=true`**（既定 LGBM+CatBoost ブレンド）で **0.2317**（`mean_logloss_raw=0.2296`・**H20（0.2336）より校正 logloss は改善**）だが **`decision` は FAIL**（`run_meta` ROI 不足 **≈0.785**・H20 **≈0.619** より高いが **合格ライン未満**・同証跡 §3.27）。**H32（行 27）**は **H31 と同型**のまま **`ensemble_lgbm_weight=0.75`**（H31 **0.5** 既定）で **0.2324**（H31 より悪化・`mean_logloss_raw=0.2303`）— **`run_meta` ROI 不足 ≈0.693**（H31 **≈0.785** より**低い**）で **`decision` は FAIL**（同証跡 §3.28）。**H33（行 28）**は **H32 と同型**のまま **`ensemble_lgbm_weight=0.85`**（H32 **0.75**）で **0.2298**（H32・H31 より**校正 logloss は改善**・`mean_logloss_raw=0.2287`）— **`run_meta` ROI 不足 ≈0.741**（H32 **≈0.693** より**高い**が H31 **≈0.785** より**低い**）で **`decision` は FAIL**（同証跡 §3.29）。**`interval_days` を外して前走3列だけ**（H8）は対照より **わずかに悪化**（0.2348 → 0.2356）— `interval_days` は **3 列と冗長ではない**。**単列除外**（H9〜H11）はいずれも対照より **悪化**（H9: 0.2363、H10: 0.2372、H11: 0.2352・いずれも `n_features=55`）— **いずれの列も冗長ではない**読み（詳細は [`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](a2_prev_research_hypotheses_and_h1_verify_20260424.md) §3.5〜§3.7）。**負荷ブロック除外**（H12・`n_features=54`）も対照より **わずかに悪化**（0.2348 → 0.2353）— **前走スカラーと独立に寄与**する読み（[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](a2_prev_research_hypotheses_and_h1_verify_20260424.md) §3.8）。**Tier2 除外**（H13・`n_features=38`）は対照より **悪化**（0.2348 → 0.2371）— **Tier2 は冗長ではない**読み（同証跡 §3.9）。**クロス追加**（H14・`n_features=62`）は対照より **わずかに悪化**（0.2348 → 0.2351）— この窓では **校正 logloss の明確な改善は見られない**（同証跡 §3.10）。**種牡 PiT 成績追加**（H15・`n_features=63`）は対照より **わずかに改善**（0.2348 → 0.2347）が **差は極小**・`decision` は **FAIL**（同証跡 §3.11・§8.5）。**合成ブロック ON**（H16・`include_synthetic=true`・`n_features=59`、禁止下で市場系2列は学習外）は対照より **大きく改善**（0.2348 → 0.2207）し **同窓 `decision` は PASS**（同証跡 §3.12）。**正本への `include_synthetic` 採用**は §8.5（再検討トリガー・合議）と **フル期間追試**を待つ。**マイニング予測結合 + `include_mining`**（H17・`n_features=61`）は対照より **改善**（0.2348 → 0.2282）だが **`decision` は FAIL**（同証跡 §3.13）。正本の **`include_mining_predictions` / `include_mining` は当面変更しない**（データ経路・採否は §8.5）。**`include_expanded=true`**（H18・`n_features=67`）は対照より **わずかに悪化**（0.2348 → 0.2352）— 仕様コメント（逆効果の可能性）と整合（同証跡 §3.14）。**H35（行 30）**は **`ensemble_include_xgboost=true`**（H34 同型）で **0.2295**（H34 **0.2276** より logloss **悪化**）・**`run_meta` ROI ≈0.588**（H34 **≈0.714** より悪化）・`decision` **FAIL**（同証跡 §3.31）。**H36（行 31）**は **`ranking_aux_mode=none`**（H35 同型の**補助ランカー以外**）で **0.2310**（H35 **0.2295** より logloss 悪化）・**`run_meta` reasons 列の ROI プロキシ 0.560**（H35 **≈0.588** より悪化）・`decision` **FAIL**（同証跡 §3.32）。§8.5 どおり **前走を正本にマージする**判断は本表だけでは行わない。
- **注（H6/H7・2026-04-24）**: 同一窓で **`seed=43`**（§3.2）および **`seed=41`**（§3.3）の各 3 本再実走でも、校正 logloss は **prev_k が最小・3 列対照が中間・interval のみが最大**で順序が反転しない（数値は同証跡 §3.2〜§3.3）。§8.1 表の **`seed=42`** と合わせ **41・42・43 で安定**。
- **注（H20・2026-04-24）**: **`ranking_aux_mode=blend`**（行 15・**0.2336**・weight=0.15）は **行2（prev_k パイロット・0.2339）より良い**。したがって **「prev_k 最小・3 列中間・interval 最大」**の順序は **`ranking_aux=none` の表内比較**（H6/H7）として読み、**補助ランカー ON では一般化しない**。
- **注（H21・2026-04-24）**: **weight=0.10**（行 16・**0.2340**）は **行2（0.2339）とほぼ同水準**で、**H20（0.2336）より劣る**（[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](a2_prev_research_hypotheses_and_h1_verify_20260424.md) §3.17）。
- **注（H22・2026-04-24）**: **weight=0.20**（行 17・**0.2327**）は **H20/H21 および行2を上回る logloss** だが **ROI はいずれより悪い**（`run_meta.json` ≈0.646）。**blend 強度と ROI のトレードオフ**の一次示唆（同証跡 §3.18）。**H20 注**の「行2より良い」は **0.15 と 0.20** で成立し、**0.10** では行2と同程度。
- **注（H23・2026-04-24）**: **weight=0.05**（行 18・**0.2344**）は **H21（0.2340）より logloss が悪い**— 同一窓では **0.05→0.10→0.125（H25）→0.1375（H26）→0.15（H20）→0.175（H24）→0.20（H22）** の校正 logloss は **weight 増に伴い低下（良化）**（0.2344 → 0.2340 → **0.2339** → **0.2338** → 0.2336 → **0.2334** → 0.2327）に見える（[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](a2_prev_research_hypotheses_and_h1_verify_20260424.md) §3.19〜§3.22）。**ROI**（本注で数値を出した **0.05 / 0.10 / 0.125 / 0.20**）は **0.20（≈0.646）＜0.175（≈0.596）＜0.125（≈0.687）＜0.05（≈0.681）＜0.10（≈0.725）**で、**0.10 が最も高い**（H20・0.15 の ROIは `run_meta.json` で別途確認）。**H26（0.1375）**の ROI **≈0.635** は H25 より悪く H24 より良い（§3.22）。
- **注（H24・2026-04-24）**: **weight=0.175**（行 19・**0.2334**）は **H20（0.2336）より logloss は改善**し **H22（0.2327）よりは劣る**（[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](a2_prev_research_hypotheses_and_h1_verify_20260424.md) §3.20）。**ROI は ≈0.596** で **H22（≈0.646）より悪化**— **logloss と ROI が weight について単調に連動しない**一次示唆（0.175 は 0.20 より logloss 僅差だが ROI は大きく悪い）。
- **注（H25・2026-04-25）**: **weight=0.125**（行 20・**0.2339**）は **H21（0.2340）より logloss はわずかに改善**し **H20（0.2336）よりは劣る**（[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](a2_prev_research_hypotheses_and_h1_verify_20260424.md) §3.21）。**ROI ≈0.687** は **H21（≈0.725）より悪く**、**H22（≈0.646）よりは良い**（H24 の ROI 悪化とは異なる位置づけ）。
- **注（H26・2026-04-26）**: **weight=0.1375**（行 21・**0.2338**）は **H25（0.2339）より logloss はわずかに改善**し **H20（0.2336）よりは劣る**（同証跡 §3.22）。**ROI ≈0.635** は **H25（≈0.687）より悪く**、**H24（≈0.596）よりは良い**。**0.125〜0.15** の帯では校正 logloss が **H25→H26→H20** で単調に良化する傾向が続く。
- **注（H27・2026-04-26）**: **`roi_proxy_weight_mode=linear`**（行 22・**0.2463**）は **行 15（H20・`none`・0.2336）より校正 logloss が大きく悪化**（同証跡 §3.23）。**ROI ≈0.657** は H20 の `run_meta` 比で優位とは言えず **`decision` は FAIL** のまま— **logloss 主目的の研究窓では `linear` は採用しない**読み。
- **注（H28・2026-04-26）**: **`roi_proxy_weight_mode=sqrt`**（行 23・**0.2403**）は **行 15（H20・0.2336）より校正 logloss は依然悪化**だが **行 22（H27・0.2463）よりは改善**（同証跡 §3.24）。**ROI ≈0.858**（`scenario_summary.csv`）でも **`decision` は FAIL**— **H20 の `none` には届かず**、正本切替の根拠にはならない。
- **注（H29・2026-04-26）**: **`calibration_method=platt`**（行 24・**0.2364**）は **行 15（H20・`isotonic`・0.2336）より校正 logloss は悪化**（同証跡 §3.25）。**ROI ≈0.713** でも **`decision` は FAIL**— **Stage1 の `isotonic` 校正を正本どおり維持**する読み（正本 TOML の切替根拠にはならない）。
- **注（H30・2026-04-26）**: **`calibration_method=none`**（行 25・**0.2299**）は **集約列が素 logloss**（`mean_logloss_raw` と一致）。**素の加重 logloss** は H20 実走（§3.26 参照）よりわずかに良い可能性がある一方、**ROI は悪化**し **`decision` は FAIL**— **校正オフを正本にしない**（`isotonic` 維持・同証跡 §3.26）。
- **注（H31・2026-04-25）**: **`ensemble=true`**（行 26・**0.2317**）は **H20（0.2336）より校正 logloss は改善**し **`run_meta` の ROI プロキシ（≈0.785）も H20（≈0.619）より高い**が、**いずれも `min_roi` 未満**で **`decision` は FAIL**（同証跡 §3.27）。**学習コスト・本番鎖の複雑化**に対し **執行ゲート未達のまま**— **正本をアンサンブル化する**判断は本表だけでは行わない。
- **注（H32・2026-04-25）**: **`ensemble_lgbm_weight=0.75`**（行 27・**0.2324**）は **H31 より logloss も ROI も悪化**（同証跡 §3.28）。P4-1 により **副系> LGBM の 0.25 案は TOML 採用不可**（ローダ前却下）— ブレンド比は **H31 既定 0.5 付近**が本窓では相対的に良い一次示唆。
- **注（H33・2026-04-26）**: **`ensemble_lgbm_weight=0.85`**（行 28・**0.2298**）は **H32（0.75）より校正 logloss・ROI ともに改善**するが、**H31（0.5 既定）の ROI には届かず**、いずれも **`decision` は FAIL**（同証跡 §3.29）— **0.75→0.85** は H32 の**非優位**を**打ち消す**方向だが、**執行ゲート**は**未達**のままである。
- **注（H34・2026-04-26）**: **`calibration_method=none`**（行 29・**0.2276**）は **H33（isotonic・0.2298）より logloss は改善**する一方、**ROI は H33（≈0.741）より悪化**（≈0.714）し、**`decision` は FAIL**（同証跡 §3.30）— この条件では **校正オフは執行ゲート改善につながらない**一次示唆である。
- **注（H35・2026-04-27）**: **`ensemble_include_xgboost=true`**（行 30・H34 同型）を **2026-04-27** に **LAN PostgreSQL**（`.env`）へ接続してスモーク実走済み（**0.2295**・`mean_logloss_raw` と一致・ROI **`run_meta` ≈0.588**・`decision` **FAIL**・§3.31）。**H34（0.2276・ROI ≈0.714）と比較**すると **logloss・ROI の両方で劣化**する一次示唆である。TOML・`test_layer1_pure_h35_ensemble_xgb_calib_none_toml_loads` は従来どおり。**Cursor/CI シェル**で `DB_*` が **`127.0.0.1:5432` / `ci`** にエクスポートされていると **`.env` の LAN が無効**になり接続失敗するため、その場合は **`env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD uv run task analysis:a2-h35-layer1-smoke`** とする。
- **注（H36・2026-04-28）**: **`ranking_aux_mode=none`**（行 31・H35 同型）を **2026-04-28** に **LAN** でスモーク実走済み（**0.2310**・`run_meta` **reasons 列 0.560**・`decision` **FAIL**・§3.32・`task analysis:a2-h36-layer1-smoke` ・`test_layer1_pure_h36_ensemble_xgb_no_ranking_aux_calib_none_toml_loads`）。**H35 比で logloss・執行プロキシがともに悪化**する一次示唆（差分＝`ranking_aux` の有無）である。`DB_*` 上書きの注意は H35 注と同じく **`env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD` を前置**する。

## 8.5 採否決定（推奨手続に基づく確定・2026-04-24）

本証跡の数値（§5〜§7.10）と [`feature-selection-protocol.md`](../../spec/feature-selection-protocol.md) §3.1・§8〜10、[`methodology-and-metrics.md`](../../spec/methodology-and-metrics.md) を前提に、**当面の正本・週次の扱い**を次のとおり **確定**する（合議の代理記録として本節を正本とする）。

| 項目                                                                                                                                                                   | 決定                                                                                                                                                                                                                                                                                                                                        | 根拠（要約）                                                                                                        |
| ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| **Stage1 本番近似 TOML** [`layer1_pure_lane_reference_prefer_full_dataset.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset.toml)        | **`include_previous_features` は `false` のまま維持**（前走スカラー ON を **マージしない**）                                                                                                                                                                                                                                                | logloss は改善（§6）するが **`decision` は FAIL** のまま。単一指標のみでの正本変更はプロトコル上避ける。            |
| **研究用 TOML** [`layer1_pure_lane_reference_prefer_full_dataset_prev_on.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on.toml) | **継続利用**（再検証・§8.1 ablation の母艦）                                                                                                                                                                                                                                                                                                | 正本と差分が 1 ファイルに閉じている。                                                                               |
| **メタ第2段・週次 `input_path`**                                                                                                                                       | **c02 正本メタ鎖（`v1_w13` + 既存 CSV）を維持**                                                                                                                                                                                                                                                                                             | Layer1 純粋派生メタは §7.9〜§7.10 で **契約比較に限り有効**。メタ指標は窓依存のため **Stage1 採否の代理としない**。 |
| **次の優先作業**                                                                                                                                                       | **(1) 新週到達後の P0**（[`execution-backlog.md`](../../guide/execution-backlog.md) P0-A / P0-B.1）**(2) §8.1 の追加 ablation**（**優先1〜3・H8〜H36** までスモーク実施済み・**H36** 行 31・**2026-04-28**・§3.32 参照。以降は **新仮説**ごとに 1 証跡 1 操作原則）**(3) メタ鎖の深掘り**（§7.12・H1〜H4 まで実施済み。追加は採否ゲート外） | 運用ゲートを先に満たし、特徴追加は ablation 手続の後にのみ正本へ載せる。                                            |

**再検討トリガー**: Stage1 で **`decision` 合格ライン**に到達した再計測が証跡に記録されたとき、または別途合議で本節を明示的に差し替えるとき。

## 9. 次手（残り・本番寄せ）

1. **本番主レーンとの横並び**: §7.8〜§7.11 は **実施済み**（§7.11: c02 Stage1 由来 `build_meta_dataset` partial t6 → `v1_w13`）。残りは **別契約の明示固定**や **新仮説の ablation**（[`layer1-decision-layer-spec.md`](../../spec/layer1-decision-layer-spec.md) §4.4・§8.1）。
2. **採否**: §8.5 に従い、**正本 TOML は当面変更しない**。メタ・執行は引き続き **別ゲート**（[`methodology-and-metrics.md`](../../spec/methodology-and-metrics.md)）。
3. **正本マージ**: §8.5の再検討トリガー満たすまで、**§8.5 の表を上回る変更は行わない**（研究用 `_prev_on` は維持）。

## 10. 改訂履歴

| 日付       | 内容                                                                                                                                                                                                           |
| ---------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-04-24 | §7.12: 研究仮説 H1〜H4 と H1 CSV 突合（[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](a2_prev_research_hypotheses_and_h1_verify_20260424.md)）                                                      |
| 2026-04-24 | §7.11・§8.1 実走（`include_prev_scalar_block`・c02 Stage1 メタ鎖・スモーク ablation）。`features.py` / `model.py` / `profitability_runner` にフラグ追加                                                        |
| 2026-04-24 | **§8.5 採否決定**: 正本 `prefer_full_dataset` は前走 OFF 維持・週次メタは c02 維持・優先順位を固定。§9 を整合                                                                                                  |
| 2026-04-24 | §7.10: 80517 行で c02 vs Layer1 メタ列の `v1_w13` 同一窓比較。§7.8 表・§8.1 キュー・§9。`layer1-decision-layer-spec` §4.4 と相互参照                                                                           |
| 2026-04-24 | §8.1 行 3（H8・`include_interval_days=false`）・§8.5「次の優先作業」を **既定 ablation プール完了** に更新                                                                                                     |
| 2026-04-24 | §8.1 行 4（H9・`include_prev_speed_nishida=false`）・`get_feature_columns` 1 列単位スイッチ（`features.py` / `model.py` / `profitability_runner`）                                                             |
| 2026-04-24 | §8.1 行 5〜6（H10・`include_prev_position=false` / H11・`include_prev_last_3f=false`）・§8.5「次の優先作業」                                                                                                   |
| 2026-04-24 | `execution-backlog`「P0 以外の前進キュー」**棚卸し**（仕様横断。初回メモは H11 区切り・同日一括前進で **H18** まで拡張）をバックログに記録                                                                     |
| 2026-04-23 | §8.1 行 7（**H12**・`include_burden=false`）・§8.5「次の優先作業」。仮説表は [`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](a2_prev_research_hypotheses_and_h1_verify_20260424.md)                  |
| 2026-04-23 | §8.1 行 8（**H13**・`tier2=false`）・§8.5「次の優先作業」                                                                                                                                                      |
| 2026-04-23 | §8.1 行 9（**H14**・`include_cross=true`）・§8.5「次の優先作業」                                                                                                                                               |
| 2026-04-24 | §8.1 行 10（**H15**・`include_sire_stats=true`）・§8.5「次の優先作業」                                                                                                                                         |
| 2026-04-24 | §8.1 行 11（**H16**・`include_synthetic=true`）・§8.5「次の優先作業」                                                                                                                                          |
| 2026-04-24 | §8.1 行 12（**H17**・マイニング結合+`include_mining`）・§8.5「次の優先作業」                                                                                                                                   |
| 2026-04-24 | §8.1 行 13（**H18**・`include_expanded=true`）・§8.5「次の優先作業」                                                                                                                                           |
| 2026-04-24 | §8.1 行 14（**H19**・`interval_days` のみ + `include_prev_k_pilot=true`）・§8.5「次の優先作業」・実装段落 (12)                                                                                                 |
| 2026-04-24 | §8.1 行 15（**H20**・`ranking_aux` blend 0.15）・§8.5「次の優先作業」・実装段落 (13)・H6/H7 注の適用範囲注記（H20）                                                                                            |
| 2026-04-24 | §8.1 行 16（**H21**・`ranking_aux` blend 0.10）・§8.5「次の優先作業」・実装段落 (14)・H21 注                                                                                                                   |
| 2026-04-24 | §8.1 行 17（**H22**・`ranking_aux` blend 0.20）・§8.5「次の優先作業」・実装段落 (15)・H22 注・H21 注の補足（トレードオフ）                                                                                     |
| 2026-04-24 | §8.1 行 18（**H23**・`ranking_aux` blend 0.05）・§8.5「次の優先作業」・実装段落 (16)・H23 注（weight 掃引の要約）                                                                                              |
| 2026-04-24 | §8.1 行 19（**H24**・`ranking_aux` blend 0.175）・§8.5「次の優先作業」・実装段落 (17)・H24 注（logloss と ROI の非単調性）                                                                                     |
| 2026-04-25 | §8.1 行 20（**H25**・`ranking_aux` blend 0.125）・§8.5「次の優先作業」・実装段落 (18)・H23 注（weight 掃引列に H25/H24 を反映）・H25 注                                                                        |
| 2026-04-26 | §8.1 行 21（**H26**・`ranking_aux` blend 0.1375）・§8.5「次の優先作業」・実装段落 (19)・H23 注（H26 を列挙）・H26 注                                                                                           |
| 2026-04-26 | §8.1 行 22（**H27**・`roi_proxy_weight_mode=linear`）・§8.5「次の優先作業」・実装段落 (20)・H27 注                                                                                                             |
| 2026-04-26 | §8.1 行 23（**H28**・`roi_proxy_weight_mode=sqrt`）・§8.5「次の優先作業」・実装段落 (21)・H28 注                                                                                                               |
| 2026-04-26 | §8.1 行 24（**H29**・`calibration_method=platt`）・§8.5「次の優先作業」・実装段落 (22)・H29 注                                                                                                                 |
| 2026-04-26 | §8.1 行 25（**H30**・`calibration_method=none`）・§8.5「次の優先作業」・実装段落 (23)・H30 注                                                                                                                  |
| 2026-04-25 | §8.1 行 26（**H31**・`ensemble=true`）・§8.5「次の優先作業」・実装段落 (24)・H31 注                                                                                                                            |
| 2026-04-25 | §8.1 行 27（**H32**・`ensemble_lgbm_weight=0.75`）・§8.5「次の優先作業」・実装段落 (25)・H32 注                                                                                                                |
| 2026-04-26 | §8.1 行 28（**H33**・`ensemble_lgbm_weight=0.85`）・§8.5「次の優先作業」・実装段落 (26)・H33 注                                                                                                                |
| 2026-04-26 | §8.1 行 29（**H34**・`calibration_method=none`）・§8.5「次の優先作業」・実装段落 (27)・H34 注                                                                                                                  |
| 2026-04-26 | §8.1 行 30（**H35**・`ensemble_include_xgboost=true`・H34 同型）・実装段落 (28)・H35 注・§8.5「次の優先作業」（TOML + load テストまで）                                                                        |
| 2026-04-27 | H35 行 30・§3.31 と `task analysis:a2-h35-layer1-smoke` を整合（初回はローカル `DB_*` で拒否）。**LAN + `env -u DB_*`** でスモーク完走（**0.2295**）・H35 注・§8.5「次の優先作業」                             |
| 2026-04-28 | §8.1 行 31（**H36**・`ranking_aux_mode=none`・H35 同型）・TOML ・`task analysis:a2-h36-layer1-smoke` ・H36 注 ・`test_layer1_pure_h36_..._toml_loads` ・スモーク **0.2310** ・§8.5「次の優先作業」 **H8〜H36** |
| 2026-04-23 | §7.9: c02 メタを Layer1 strict 窓キーに inner join し `rows_scoped=12381` で `v1_w13` オフライン。§7.8 表・§9 次手を更新                                                                                       |
| 2026-04-23 | §7.8: 本番 c02 メタ CSV ベースライン（`v1_w13_offline_baseline_compare`）と §7.7 横並び表を追記                                                                                                                |
| 2026-04-23 | §7.7: `meta_model_t67_*_v1w13_clone`（本番 `v1_w13` 相当・embedding ON）を追記                                                                                                                                 |
| 2026-04-23 | §7.6: partial t6 補完で 80517 行の R2/R3（`meta_model_layer1_pure_prev_{on,off}_longwf_partial_t6`）を追記。§9 次手を更新                                                                                      |
| 2026-04-23 | §7〜§9: R2/R3 メタ鎖プローブ・単列 ablation の位置づけ・次手を追記                                                                                                                                             |
| 2026-04-23 | 初版（TOML・スモーク・フル期間 R1・対照表）                                                                                                                                                                    |
