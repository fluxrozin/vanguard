# ワークストリーム A（主軸）オペレーション再確認（2026-04-23）

## 1. 目的

新週データ待ちの間に、[`p51_p5_1_forward_plan_20260421.md`](p51_p5_1_forward_plan_20260421.md) §4.1 の **A4（P4-4 メタ鎖）** と **`feature-selection-protocol.md`** §2.1 手順 6（棚卸しコマンドの再実行記録）を満たすための軽量チェックである。**本番メタ CSV や主レーン TOMLは変更しない**（A1）。

**用語**: 本証跡タイトルの「主軸」は **P5-1 前進計画のワークストリーム A（特徴・本番近似メタ）** を指す。プロジェクト全体の **メインエンジニアリング軸** の正本は [`layer1-decision-layer-spec.md`](../../spec/layer1-decision-layer-spec.md) **§1.1** および [`execution-backlog.md`](../../guide/execution-backlog.md) の「メインエンジニアリング軸」節とする。

## 2. 実施内容

### 2.1 P4-4 メタ鎖（dry-run）

- **コマンド**: `uv run task analysis:p44-ablation-meta-chain -- --dry-run`
- **結果**: 終了コード 0。既定 manifest `configs/backtest/generated_p44_sc_ablation/manifest.csv` に対し、各単列 Run について `build_meta_dataset` → `meta_model_runner` のコマンド列が生成された（`n_jobs=11`）。

### 2.2 P4-4 メタ鎖（`--fair-compare` 本実行）

- **コマンド**: `uv run task analysis:p44-ablation-meta-chain -- --fair-compare`
- **結果**: 終了コード 0。ログ `p44 ablation meta chain 完了`・`dry_run=False`・`n_jobs=11`。ターミナル計測 `elapsed_ms=5827426`（**約 97.1 分**）。
- **成果物**: `artifacts/meta_dataset/p44_ablation_from_stage1/*_meta_dataset.csv`、`artifacts/p44_ablation_meta_generated/meta_p44_*_fair.toml`、および `artifacts/meta_model/p44_sc_ablation_chain/meta_p44_*_fair/20260423-*/`（各単列の最新 `run_dir`）。
- **解釈の正本**: 単列間の相対比較・`--fair-compare` の境界は従来どおり [`p44_sc_ablation_meta_proximate_20260411.md`](p44_sc_ablation_meta_proximate_20260411.md) と `methodology-and-metrics.md` §5.3.2。**本実行は鎖の再現性確認と成果物の時刻更新**であり、2026-04-11 証跡の採否結論をひっくり返すものではない。

### 2.3 P4-5 フェーズ 0（inventory vs loader）

- **コマンド**: `uv run task analysis:report-feature-inventory-loader-gap`
- **コミット**: `git rev-parse HEAD` → `2d4704a281fce994b5424ec82e53b69dd998d0ab`
- **行数サマリ**（ログ値）:

| 指標                              |  値 |
| --------------------------------- | --: |
| `all_tables_inventory_rows`       | 560 |
| `race_entry_stats_inventory_rows` | 330 |
| `loader_columns_not_in_allowlist` |  17 |

- **出力 CSV**（`artifacts/feature_exploration/`）: `p45_feature_inventory_vs_loader_all_tables.csv`、`p45_race_entry_stats_inventory_vs_loader_res.csv`、`p45_loader_output_vs_get_feature_columns.csv`、`p45_loader_columns_not_in_model_allowlist.csv`

解釈の正本は `feature-selection-protocol.md` §2.2 と [`p45-inventory-loader-gap-rerun-20260407.md`](p45-inventory-loader-gap-rerun-20260407.md) に従う。

### 2.4 P4-4 メタ鎖（A0 ベースライン同梱・dry-run）

`methodology-and-metrics.md` §5.3.2 および `scripts/p44_run_ablation_meta_chain.py` は、`--fair-compare` 時に **単列間の比較に A0（`unified_opt_best_t67_fsd21`）を同条件で足す**なら `--include-baseline` を使う。

- **コマンド**: `uv run task analysis:p44-ablation-meta-chain -- --dry-run --fair-compare --include-baseline`
- **結果**: 終了コード 0。先頭に A0 用 `build_meta_dataset` → `meta_p44_baseline_unified_opt_best_t67_fsd21_fair.toml` の 2 コマンドが付き、**合計 `n_jobs=12`**（単列 11 + ベースライン 1）。**本走は §2.5**。

### 2.5 P4-4 メタ鎖（`--fair-compare` + `--include-baseline` 本実行）

- **コマンド**: `uv run task analysis:p44-ablation-meta-chain -- --fair-compare --include-baseline`
- **結果**: 終了コード 0。`p44 ablation meta chain 完了`・`dry_run=False`・`n_jobs=12`。ターミナル計測 `elapsed_ms=6039204`（**約 100.7 分**）。
- **A0 ベースライン Run 例**: `artifacts/meta_model/p44_sc_ablation_chain/meta_p44_baseline_unified_opt_best_t67_fsd21_fair/20260423-102753/`（先頭 1 本。続けて単列 11 本が同手順で完了）。
- **解釈**: 単列どうし、および A0 との**相対**比較に使う。既存 A0 本番採用メタ Run（`fair_compare` 非設定）の数値とは **直接比較しない**（`p44_sc_ablation_meta_proximate_20260411.md`・`methodology-and-metrics.md` §5.3.2）。

## 3. おすすめ着手順（`execution-backlog` との対応）と次の一歩

[`docs/guide/execution-backlog.md`](../../guide/execution-backlog.md) ワークストリーム A 節の (1)〜(4) に照らすと、**待機中にここまで実施したのは (3) 列単位本番近似（メタ鎖 `fair-compare` 11 本 + フェーズ 0）に加え、A0 同梱 12 本**（§2.5）**および (4) 多週 shadow の軽量監査 1 回**（§3.2）である。(1) は **新週（目安 2026w17）到達後の P0-A / P0-B.1**。(2) は **Stage1 またはメタ列を動かす変更が出たとき**。(4) のうち **ゲート込み（`--run-weekly-summary` 等）**は引き続き **必要時のみ**（`operations-guide.md` §3.6.3・P0-B.3）。

### 3.1 待機中の運用スナップショット（P1 相当・任意）

`execution-backlog.md` P1 はカレンダー週ごとに全項目必須ではないが、**最終到達週**の週次ヘルスを再採取するのは新週待ち中でも有効である。

- **コマンド**:

```bash
uv run task analysis:check-weekly-operation-status -- \
  --week-label "2026w16" \
  --output-json "artifacts/monitoring/mvp_weekly/status_snapshots/20260423_p0b_2026w16_check_weekly_operation_status.json" \
  --no-fail-on-check
```

- **結果（2026-04-23）**: 終了コード 0。ログ要約: `overall_ok=true`、`recommended_action=continue`、`rollback_reason=rollback_status_ok`、`n_bets=2`。
- **補足**: プレースホルダ週 **2026w17** は `progress.json` に行が付く前は `--week-label` 指定で失敗しうる。**到達前**は 2026w16 等の**確定週**で上記のようにスナップショットを取る、または週次パイプライン完走後に再実行する。

### 3.2 多週 shadow（バックログ (4)・軽量監査 `§3.6.1`）

`operations-guide.md` **§3.6.1**（既定 2026w06〜w14、**`--run-weekly-summary` なし**）に従い、primary / stepe shadow の週次比較と集約 `summary` を得る（`progress.json` は更新されない）。

- **コマンド**:

```bash
uv run task analysis:run-weekly-shadow-batch -- \
  --run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml" \
  --shadow-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml" \
  --confirmed-odds-source "artifacts/confirmed_odds/full_confirmed_odds_t67_run_20260407_test_end_20260405.csv" \
  --comparison-output-dir "artifacts/monitoring/mvp_weekly/shadow_comparison/runs/20260423_2026w06_w14_judgment"
```

- **結果（2026-04-23）**: 終了コード 0。`n_weeks=9`、`elapsed_ms` おおよそ **5.1 万**（再計測はターミナルログに依存）。**正本**: 同ディレクトリの `summary.md` / `summary.csv` / `detail_all_weeks.csv`。
- **集約 1 行**（`summary.md`）: stepe バリアントは **9 週中 8 週で ROI 悪化なし**（`roi_not_worse_rate` ≈ **0.89**）、**`decision` = 候補(維持可)**。

### 3.3 Layer1 純粋レーン R1 → Decision v0（推奨順 (1)・2026-04-23）

`.env` で PostgreSQL 接続を有効化したうえで、[`layer1_pure_lane_reference.toml`](../../../configs/backtest/layer1_pure_lane_reference.toml) の **`layer1_pure` / 禁止 JSON** を維持したまま `profitability_runner` を実行し、続けて Decision 鎖を通す。**§3.3** は証跡用の **期間 CLI 短縮**。**§3.4** は **TOML 正本の `[period]` のみ**（追加の期間上書きなし）。

**R1（Walk-Forward）**

- **コマンド**:

```bash
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/layer1_pure_lane_reference.toml \
  --output-root artifacts/backtest \
  --run-name-suffix _r1_smoke_20260423 \
  --train-start 2024-01-01 --train-end 2024-08-31 \
  --test-start 2024-09-01 --test-end 2025-03-31
```

- **結果**: 終了コード 0。`n_folds=5`・`total_predictions=45083`・`mean_logloss_calibrated≈0.2487`。`predictions.csv` 正本（再実行例・タイムスタンプは Run ごとに変わる）: `artifacts/backtest/layer1_pure_lane_reference_r1_smoke_20260423/20260423-185429/predictions.csv`。
- **受入ゲート**: ログ上 `decision=FAIL`（`[acceptance]` の閾値未達）。WF 自体は完了しており、本節の目的（主軸 R1 成果物＋ Decision 鎖）には支障しない。
- **注意**: `[period]` を数か月に絞みすぎると `n_dates < 30` となり **`Walk-Forward の結果が空である`** で落ちる（`MIN_TRAIN_DAYS` 前提）。期間は上記程度以上を確保する。

**Decision v0（`predictions.odds` のみ）**

```bash
uv run python scripts/build_decision_dataset.py \
  --predictions-path artifacts/backtest/layer1_pure_lane_reference_r1_smoke_20260423/20260423-185429/predictions.csv \
  --output-path artifacts/decision/layer1_pure_lane_r1_smoke_20260423_decision_v0.csv \
  --odds-snapshot-id layer1_pure_r1_smoke_predictions_odds
```

- 終了コード 0、`rows=45083`。

**Decision v0（`--join-odds-snapshot t6`）**

```bash
uv run python scripts/build_decision_dataset.py \
  --predictions-path artifacts/backtest/layer1_pure_lane_reference_r1_smoke_20260423/20260423-185429/predictions.csv \
  --output-path artifacts/decision/layer1_pure_lane_r1_smoke_20260423_decision_v0_t6.csv \
  --join-odds-snapshot t6 \
  --db-statement-timeout-ms 120000
```

- 終了コード 0。スナップショット `rows=12381`（ログ要約）、出力 `rows=45083`。

**学習スタブ（t6 版 CSV）**

```bash
uv run task analysis:train-decision-stub -- \
  --dataset-path artifacts/decision/layer1_pure_lane_r1_smoke_20260423_decision_v0_t6.csv \
  --metrics-path artifacts/decision/layer1_pure_lane_r1_smoke_20260423_stub_metrics.json
```

- 終了コード 0。`status=ok`、`split_mode=group_race_id`、`roc_auc≈0.829`（正本 JSON 同パス）。

接続の正本はリポジトリルートの `.env`（`DB_*` または `DATABASE_URL` / `VANGUARD_DATABASE_URL`。`.env.example` 参照）および `src/vanguard/config.py` の `DatabaseSettings` である。

### 3.4 Layer1 純粋レーン R1（TOML 正本 `[period]`）→ Decision v0（2026-04-23）

**R1（期間上書きなし）**

```bash
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/layer1_pure_lane_reference.toml \
  --output-root artifacts/backtest \
  --run-name-suffix _r1_fullperiod_20260423
```

- **結果**: 終了コード 0。`n_folds=9`・`total_predictions=80517`・`mean_logloss_calibrated≈0.2467`。`predictions.csv` 正本: `artifacts/backtest/layer1_pure_lane_reference_r1_fullperiod_20260423/20260423-185710/predictions.csv`。
- **受入**: ログおよび `run_meta.json` で `decision=FAIL`。`reasons` 例: `ROI不足: 0.755 < 1.030`、`3%劣化時ROI不足: 0.755 < 1.000`（`[acceptance]` の `min_roi` / `min_roi_under_slippage_3pct` 未達）。最良シナリオの `roi` は `scenario_summary.csv` で **約 0.755**（`win` / `slippage=0.03` / `ev_threshold=0.3`）。
- **データ**: 当 Run も `[run].prefer_minimal_dataset=true` のため軽量 DataFrame 経路（ログに `軽量フォールバック`）。本番近似 DataFrame との対照は **§3.4.1**。

**Decision v0 → スタブ（t6）**

- `artifacts/decision/layer1_pure_lane_r1_fullperiod_20260423_decision_v0.csv`（80517 行）
- `artifacts/decision/layer1_pure_lane_r1_fullperiod_20260423_decision_v0_t6.csv`（`--join-odds-snapshot t6`）
- `artifacts/decision/layer1_pure_lane_r1_fullperiod_20260423_stub_metrics.json`（`status=ok`、`roc_auc≈0.830`）

#### 3.4.1 比較: `prefer_minimal_dataset=false`（同一 `[period]`）

[`layer1_pure_lane_reference_prefer_full_dataset.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset.toml)（`[run].name` のみ `layer1_pure_lane_reference_full_dataset`）で **本番近似の DataFrame 構築**（94288 行・`n_features=69` 学習前、`n_features=49` fold 内）を走らせた。

```bash
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/layer1_pure_lane_reference_prefer_full_dataset.toml \
  --output-root artifacts/backtest \
  --run-name-suffix _r1_fullperiod_full_ds_20260423
```

- **結果**: 終了コード 0。`n_folds=9`・`total_predictions=80517`・`mean_logloss_calibrated≈0.2369`（軽量レーン §3.4 主節の **≈0.2467** より改善）。`predictions.csv`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_r1_fullperiod_full_ds_20260423/20260423-185930/predictions.csv`。
- **受入**: 依然 `decision=FAIL`。`run_meta.json` の `reasons` 例: **ROI 約 0.736**（軽量レーンの約 0.755 より悪化）対 `min_roi` / `min_roi_under_slippage_3pct`。
- **解釈メモ**: 本比較では **logloss は本番近似側が良いが、同一 `[strategy]` グリッドのプロキシ ROI は悪化**している。受入改善は **戦略閾値・特徴選別・別期間**のトラックで切る（§3.5）。
- **Decision 鎖**: `artifacts/decision/layer1_pure_lane_r1_fullperiod_full_ds_20260423_decision_v0(_t6).csv`、`artifacts/decision/layer1_pure_lane_r1_fullperiod_full_ds_20260423_stub_metrics.json`（`roc_auc≈0.829`、`log_loss≈0.215`）。
- **補足（2026-04-24）**: 当時の `build_backtest_dataframe` は **`include_optional_joins=false` のとき**、`include_expanded_stats` 等が true でも **拡張統計・血統・コース等の merge がスキップされ得た**（経路の正本: [`a2_optional_joins_and_missing_cols_trace_20260424.md`](a2_optional_joins_and_missing_cols_trace_20260424.md) §1〜§2）。**列構成の正本**と修正後フル期間 R1 は **§3.4.2** を参照する。

#### 3.4.2 `data_loader` / `features` 修正後のフル期間 R1（本番近似・列 73）

`include_optional_joins` を談話・構造化コメントのみに限定し、拡張統計・血統・コース・採掘予測を **各専用フラグのみ**で結合する変更（`data_loader.py`）および、拡張統計の「欠損特徴量」ログ整合（`features.py`）を反映したうえでの再採である。詳細・原因表は [`a2_optional_joins_and_missing_cols_trace_20260424.md`](a2_optional_joins_and_missing_cols_trace_20260424.md)。

```bash
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/layer1_pure_lane_reference_prefer_full_dataset.toml \
  --output-root artifacts/backtest \
  --run-name-suffix _r1_fullperiod_loader_decouple_20260424
```

- **結果**: 終了コード 0。`n_folds=9`・`total_predictions=80517`・**`mean_logloss_calibrated≈0.2369`**（§3.4.1 の数値と小数第 4 位まで一致）。`predictions.csv`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_r1_fullperiod_loader_decouple_20260424/20260423-201159/predictions.csv`。
- **DataFrame**: ログ上 **73 列**・94288 行（修正前の同一系設定では **約 59 列**だったログと対比可能、上記 a2 証跡 §2.1）。
- **`build_features`**: `n_features=80`・欠損ログは **`prev_*` のみ**（TOML で `include_previous_features=false` のときどおり）。
- **受入**: `decision=FAIL`。`run_meta.json` の `reasons` 例: **ROI 約 0.726**（§3.4.1 の約 0.736 と同帯）。
- **解釈**: 結合経路の欠落修正は **主指標 logloss を大きく動かさなかった**一方、DataFrame 幅と欠損ログの**契約上の正しさ**を満たす。以降の本番近似 R1 は **本節の Run を列構成の参照先**とする。

#### 3.4.3 前走スカラー ON（`include_previous_features=true`・同一 `[period]`）

研究用 TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on.toml)（`prefer_full_dataset` の姉妹・**前走のみ差分**）。リーク境界は [`feature-selection-protocol.md` §11](../../spec/feature-selection-protocol.md#11-リーク境界と前走データ)。証跡の正本: [`a2_prev_scalars_layer1_pure_r1_20260423.md`](a2_prev_scalars_layer1_pure_r1_20260423.md)。

- **フル期間 R1 要約**: **`mean_logloss_calibrated≈0.2314`**（§3.4.2 の前走オフ **≈0.2369** より改善）、DataFrame **122** 列、`run_meta` の ROI 要約 **≈0.755**（§3.4.2 の ≈0.726 より上がるが **`decision` は FAIL のまま**）。
- **成果物**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_r1_fullperiod_prev_on_20260423/20260423-205210/`。
- **メタ鎖（R2+R3）**: [`a2_prev_scalars_layer1_pure_r1_20260423.md`](a2_prev_scalars_layer1_pure_r1_20260423.md) **§7** — 短窓 strict t6（`chain_probe`）、長窓 partial t6（`longwf_partial_t6`）、**`v1_w13` クローン**（§7.7）、**c02 正本ベースライン**（§7.8・`v1_w13_offline_baseline_compare`）、**c02 を Layer1 strict キーに合わせた同一行比較**（§7.9）、**80517 行同一窓で c02 列 vs Layer1 メタ列**（§7.10）、**c02 Stage1 `build_meta_dataset` 直鎖**（§7.11）、**仮説 H1 検証**（§7.12・[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](a2_prev_research_hypotheses_and_h1_verify_20260424.md)）。**Stage1 ablation**: **§8.1**。**採否**: **§8.5**。

#### 3.4.4 A2 研究の横断同期（P0 外・2026-04-24）

[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](a2_prev_research_hypotheses_and_h1_verify_20260424.md) に **H1〜H18** を集約した（H5: `has_prev_scalar` 除去は logloss 悪化で非採用。H6/H7: §8.1 スモーク窓で `seed=43` / `41` も **prev_k 最良・interval のみ最悪**の順序が再現。H8: **`include_interval_days=false`** は対照より logloss わずかに悪化。H9〜H11: 前走スカラー **`prev_speed_nishida` / `prev_position` / `prev_last_3f` の単独除外**はいずれも対照より悪化。**H12**: **`include_burden=false`** も対照より logloss **わずかに悪化**（§8.1 行 7）。**H13**: **`tier2=false`** は対照より logloss **悪化**（§8.1 行 8）。**H14**: **`include_cross=true`** は対照より logloss **わずかに悪化**（§8.1 行 9）。**H15**: **`include_sire_stats=true`** は対照より logloss **わずかに改善**（§8.1 行 10・`decision` **FAIL**）。**H16**: **`include_synthetic=true`**（禁止列下の実効3列）は対照より logloss **大改善**（§8.1 行 11・`decision` **PASS**）。**H17**: **マイニング**は対照より logloss **改善**（§8.1 行 12・`decision` **FAIL**）。**H18**: **`include_expanded=true`** は対照より logloss **わずかに悪化**（§8.1 行 13・`decision` **FAIL**））。**追加シード掃引は打ち切り**。仕様・履歴・バックログとの索引は [`execution-backlog.md`](../../guide/execution-backlog.md) **「P0 以外の前進キュー」**、[`layer1-decision-layer-spec.md`](../../spec/layer1-decision-layer-spec.md) §4.4、[`feature-selection-protocol.md`](../../spec/feature-selection-protocol.md) §8 項 5、[`strategy-and-roadmap.md`](../../guide/strategy-and-roadmap.md) 戦略方針、`results-history.md` §6.15。

### 3.5 `decision=FAIL` の見方（WF との切り分け）

`profitability_runner` の **`decision` は Walk-Forward の成功失敗ではない**。`run_meta.json` の `reasons` と `scenario_summary.csv` が正本である。閾値は TOML `[acceptance]`（例: `min_roi=1.03`）。ROI 改善の作業は **戦略・閾値・特徴／データ経路**の別トラックとし、本証跡 §3.3〜§3.4（§3.4.1 含む）の目的（純粋レーン R1 の成果物と Decision 鎖の通過）は **終了コード 0 で満たせる**。

### 3.6 補足（オフライン時の代替スモーク）

DB 未接続の環境では、**任意の既存 `predictions.csv`** に対し §3.3 と同じ `build_decision_dataset` → `train-decision-stub` だけ通して列契約を確認できる（純粋レーン R1 の代替）。例: `artifacts/backtest/p51_pair_d2_mlp_only/20260423-011710/predictions.csv` → `artifacts/decision/_smoke_p51_mlp_only_decision_v0.csv`（当時の記録）。

## 4. 次に進める場合（A2・特徴仮説）

新しい特徴仮説があるときは、[`p51_p5_1_forward_plan_20260421.md`](p51_p5_1_forward_plan_20260421.md) §4.1 A2 のとおり **投入箇所（`get_feature_columns` / WF / メタ鎖）を先に決めてから**短い格子を切る。鎖の版揃えは `feature-selection-protocol.md` §8〜10 と [`p45_step4_adoption_checklist.md`](p45_step4_adoption_checklist.md) §H。

### 4.1 主軸（Layer1 / Decision）道具との関係

A2 の特徴投入とは**別経路**だが、市場境界の正本は [`layer1-decision-layer-spec.md`](../../spec/layer1-decision-layer-spec.md) §1.1 と [`layer1_decision_data_contract_outline_20260423.md`](layer1_decision_data_contract_outline_20260423.md) を参照する。R1 後に **メタ鎖に載せず** Decision v0 CSV を切りたい場合は `scripts/build_decision_dataset.py`（`--join-odds-snapshot` 任意。列は `decision_contract.py`）。ベースライン学習の JSON は `uv run task analysis:train-decision-stub -- --dataset-path …`（`decision_stub_train.py`）。

## 5. 改訂履歴

| 日付       | 内容                                                                                                                                                                                                                                                                                                                                |
| ---------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-04-23 | 初版（A4 dry-run・フェーズ 0 再実行・コミット・行数サマリ）                                                                                                                                                                                                                                                                         |
| 2026-04-23 | §2.2 追記: `p44-ablation-meta-chain -- --fair-compare` 本実行（約 97 分・`n_jobs=11`・終了コード 0）                                                                                                                                                                                                                                |
| 2026-04-23 | §2.4・§3 追記: `--include-baseline` dry-run（`n_jobs=12`）とバックログ (1)〜(4) の次手整理                                                                                                                                                                                                                                          |
| 2026-04-23 | §3.1 追記: `check-weekly-operation-status`（2026w16）スナップショット・`overall_ok=true`                                                                                                                                                                                                                                            |
| 2026-04-23 | §2.4 整理・**§2.5 新規**: `--fair-compare --include-baseline` 本走（`n_jobs=12`・約 100.7 分）                                                                                                                                                                                                                                      |
| 2026-04-23 | **§3.2** 追記: 多週 shadow 軽量監査 `2026w06`〜`w14`・`20260423_2026w06_w14_judgment`                                                                                                                                                                                                                                               |
| 2026-04-23 | §1 用語注: 証跡タイトルの「主軸」と Layer1/Decision 主軸仕様（`layer1-decision-layer-spec.md` §1.1）の使い分けを明示                                                                                                                                                                                                                |
| 2026-04-23 | **§4.1** 新規: Layer1/Decision 道具と A2 の関係（`build_decision_dataset` へのポインタ）                                                                                                                                                                                                                                            |
| 2026-04-23 | §4.1: `analysis:train-decision-stub` への一言追加                                                                                                                                                                                                                                                                                   |
| 2026-04-23 | **§3.3** 新規: DB 未設定時の Decision v0 鎖スモーク（既存 `predictions`・成果物パス）と R1 本走の差し替え手順                                                                                                                                                                                                                       |
| 2026-04-23 | §3.3: DB 接続の正本を `.env` / `DatabaseSettings` に修正（URL 変数対応はコード側）                                                                                                                                                                                                                                                  |
| 2026-04-23 | **§3.3 置換**: Layer1 純粋レーン R1（期間 CLI 短縮）→ Decision v0（通常・t6）→ スタブの本実行記録。旧オフライン代替は後続で **§3.6** に番号付け                                                                                                                                                                                     |
| 2026-04-23 | §3.3: R1 / `build_decision_dataset` の例示パスを再実行 Run（`20260423-185429`）に更新                                                                                                                                                                                                                                               |
| 2026-04-23 | **§3.4** 新規: TOML 正本 `[period]` の R1 全折＋ Decision 鎖。**§3.5** 新規: `decision=FAIL` と WF の切り分け。旧 §3.4 オフライン補足は **§3.6** に繰り下げ                                                                                                                                                                         |
| 2026-04-23 | **§3.4.1** 追記: `layer1_pure_lane_reference_prefer_full_dataset.toml` による `prefer_minimal_dataset=false` 比較 Run＋ Decision 鎖。参照 TOML ヘッダに姉妹設定へのリンク                                                                                                                                                           |
| 2026-04-24 | **§3.4.1 補足**・**§3.4.2 新規**: `optional_joins` 巻き込み経路の是正後フル期間 R1（`loader_decouple` Run・列 73・[`a2_optional_joins_and_missing_cols_trace_20260424.md`](a2_optional_joins_and_missing_cols_trace_20260424.md) への参照）                                                                                         |
| 2026-04-23 | **§3.4.3 新規**: 前走スカラー ON フル R1・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](a2_prev_scalars_layer1_pure_r1_20260423.md)。追記: メタ鎖 §7（`v1w13_clone`）・§7.8（c02 ベースライン）・§7.9（同一キー c02）                                                                                                              |
| 2026-04-24 | §3.4.3: A2 に **§7.10**〜**§7.12**・**§8.1**（`include_prev_scalar_block`・prev_k スモーク）・**§8.5** を追記。[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](a2_prev_research_hypotheses_and_h1_verify_20260424.md) を索引。[`layer1-decision-layer-spec.md`](../../spec/layer1-decision-layer-spec.md) §4.4 と相互参照 |
| 2026-04-24 | **§3.4.4** 新規: A2 **H1〜H11** の横断同期（P0 外）。`execution-backlog`「P0 以外の前進キュー」・`results-history` §6.15 へリンク                                                                                                                                                                                                   |
| 2026-04-24 | §3.4.4: **H8**（`include_interval_days`）を追記                                                                                                                                                                                                                                                                                     |
| 2026-04-24 | §3.4.4: **H9**（`include_prev_speed_nishida` 単独除外）・§8.1 行 4・`get_feature_columns` 1 列スイッチ                                                                                                                                                                                                                              |
| 2026-04-24 | §3.4.4: **H10** / **H11**（`prev_position` / `prev_last_3f` 単独除外）・§8.1 行 5〜6                                                                                                                                                                                                                                                |
| 2026-04-24 | §3.4.4 注: [`execution-backlog.md`](../../guide/execution-backlog.md)「P0 以外の前進キュー」**仕様横断**行を **棚卸し完了（2026-04-24）** に更新（当時 **H11** までの索引整合）                                                                                                                                                     |
| 2026-04-24 | §3.4.4 注: 上記の **H11** は中間区切り。**H1〜H18** への拡張は同 **「2026-04-24 一括前進」**・**P0 以外の前進キュー** 表を正本                                                                                                                                                                                                      |
| 2026-04-23 | §3.4.4: **H12**（`include_burden=false`）・§8.1 行 7。横断索引 **H1〜H12**                                                                                                                                                                                                                                                          |
| 2026-04-23 | §3.4.4: **H13**（`tier2=false`）・§8.1 行 8。横断索引 **H1〜H13**                                                                                                                                                                                                                                                                   |
| 2026-04-23 | §3.4.4: **H14**（`include_cross=true`）・§8.1 行 9。横断索引 **H1〜H14**                                                                                                                                                                                                                                                            |
| 2026-04-24 | §3.4.4: **H15**（`include_sire_stats=true`）・§8.1 行 10。横断索引 **H1〜H15**                                                                                                                                                                                                                                                      |
| 2026-04-24 | §3.4.4: **H16**（`include_synthetic=true`）・§8.1 行 11。横断索引 **H1〜H16**                                                                                                                                                                                                                                                       |
| 2026-04-24 | §3.4.4: **H17**（マイニング）・§8.1 行 12。横断索引 **H1〜H17**                                                                                                                                                                                                                                                                     |
| 2026-04-24 | §3.4.4: **H18**（`include_expanded=true`）・§8.1 行 13。横断索引 **H1〜H18**（§3.4.4 本文集約を同期）                                                                                                                                                                                                                               |
| 2026-04-24 | 同節に **進行順チェックリスト（1→2→3）** を追加。`future-work-track` §9 項 5 から正本参照                                                                                                                                                                                                                                           |
