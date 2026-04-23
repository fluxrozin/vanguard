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

## 4. 次に進める場合（A2・特徴仮説）

新しい特徴仮説があるときは、[`p51_p5_1_forward_plan_20260421.md`](p51_p5_1_forward_plan_20260421.md) §4.1 A2 のとおり **投入箇所（`get_feature_columns` / WF / メタ鎖）を先に決めてから**短い格子を切る。鎖の版揃えは `feature-selection-protocol.md` §8〜10 と [`p45_step4_adoption_checklist.md`](p45_step4_adoption_checklist.md) §H。

## 5. 改訂履歴

| 日付       | 内容                                                                                                                 |
| ---------- | -------------------------------------------------------------------------------------------------------------------- |
| 2026-04-23 | 初版（A4 dry-run・フェーズ 0 再実行・コミット・行数サマリ）                                                          |
| 2026-04-23 | §2.2 追記: `p44-ablation-meta-chain -- --fair-compare` 本実行（約 97 分・`n_jobs=11`・終了コード 0）                 |
| 2026-04-23 | §2.4・§3 追記: `--include-baseline` dry-run（`n_jobs=12`）とバックログ (1)〜(4) の次手整理                           |
| 2026-04-23 | §3.1 追記: `check-weekly-operation-status`（2026w16）スナップショット・`overall_ok=true`                             |
| 2026-04-23 | §2.4 整理・**§2.5 新規**: `--fair-compare --include-baseline` 本走（`n_jobs=12`・約 100.7 分）                       |
| 2026-04-23 | **§3.2** 追記: 多週 shadow 軽量監査 `2026w06`〜`w14`・`20260423_2026w06_w14_judgment`                                |
| 2026-04-23 | §1 用語注: 証跡タイトルの「主軸」と Layer1/Decision 主軸仕様（`layer1-decision-layer-spec.md` §1.1）の使い分けを明示 |
