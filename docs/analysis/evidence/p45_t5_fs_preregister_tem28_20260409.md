# P4-5: シナリオ固定 seed 別窓試行の事前登録（test_end −28 日）

`p45_t5_acceptance_criteria.md` §5.2 に従い、**結果を見る前**に試行内容を固定する。

## 1. 固定した条件（試行 1 本・2026-04-09 登録）

| 項目               | 内容                                                                                                                          |
| ------------------ | ----------------------------------------------------------------------------------------------------------------------------- |
| 変更する軸         | **`[period].test_end` を TOML から **28 日短縮**した窓**のみ\*\*（他はベースラインと同一）                                    |
| ベース TOML        | `configs/backtest/unified_opt_best_t67_fsd21.toml`                                                                            |
| シナリオ           | **シナリオ固定**（`--fixed-scenario-from-latest-canonical-run`）。ev/slippage は canonical の `scenario_summary` 最良行に従う |
| seed               | スクリプト既定 `_DEFAULT_SEEDS` の **12 本**（変更しない）                                                                    |
| 期間感度の別ジョブ | **行わない**（`--skip-period`）。seed 付き `test_end` シフトのみ                                                              |
| 試行の上限         | 本ファイルは **tem28（−28 日）1 条件のみ**を事前登録する。+14 日など別シフトを試す場合は **別紙で事前登録**してから実行する   |

## 2. 実行コマンド

```bash
# リポジトリルート。DB・所要はベース FS 12 本と同程度（約 2 時間前後を想定）
uv run python scripts/p45_run_baseline_sensitivity.py \
  --skip-period \
  --fixed-scenario-from-latest-canonical-run \
  --seed-test-end-shift-days -28
```

出力 run 名は `*_p45sens_fs_tem28_seed*` 形式（`artifacts/backtest/` 配下）。

## 3. 集約（完了後）

```bash
uv run task analysis:p45-aggregate-sensitivity-fs-tem28
```

正本 CSV: `artifacts/p45_runs/p45_baseline_sensitivity_fs_tem28_summary.csv`

**運用判断用ゲート**（`p45_t5_acceptance_criteria.md` §5.1）: `return_multiple_confirmed_div7_synth` の **std < 0.06** または **range < 0.20** のいずれか。試行後に閾値だけを変えて合わせない。

## 4. 実施結果（2026-04-08 実行）

| 項目                     | 内容                                                                                                                                                                         |
| ------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 実行                     | `uv run python scripts/p45_run_baseline_sensitivity.py --skip-period --fixed-scenario-from-latest-canonical-run --seed-test-end-shift-days -28`（**12 ジョブ完了**・exit 0） |
| 所要                     | 約 **2 時間 10 分**（ログ `p45 感度ジョブ完了 n_jobs=12`）                                                                                                                   |
| canonical                | `artifacts/backtest/unified_opt_best_t67_fsd21/20260407-194420`（ev=0.38, slippage=0.01）                                                                                    |
| 上書き `test_end`        | **2026-03-08**（TOML の `test_end` から −28 日）                                                                                                                             |
| 集約                     | `uv run task analysis:p45-aggregate-sensitivity-fs-tem28` → `artifacts/p45_runs/p45_baseline_sensitivity_fs_tem28_summary.csv`                                               |
| 標本標準偏差             | **≈ 0.0492**（集約ログ `stdev`）                                                                                                                                             |
| 最大最小差               | **≈ 0.166**（集約ログ `range`）                                                                                                                                              |
| 運用判断用ゲート（§5.1） | **充足**（std < 0.06 かつ range < 0.20）                                                                                                                                     |

**解釈メモ**: 本試行の `return_multiple_confirmed_div7_synth` の 12 値は、ベース窓の FS 集約（`p45_baseline_sensitivity_fs_summary.csv`）と**数値上一致**した。集約は既定の確定オッズ CSV（`p45_aggregate_sensitivity_metrics.py` の `--confirmed-odds-csv`）で BET を突合するため、**学習・WF は test_end により変わるが、確定合成倍率の参照が同一 BET 集合に収まった**と考えられる。別窓の「感度」を確定合成だけで見る場合は、**突合用 CSV を窓に合わせて切り替える**か、指標定義を証跡に明示する必要がある。

**追試（窓揃え）**: `p45_t5_confirmed_odds_window_alignment.md` に従い、tem28 の参照 run（seed42）から strict export し `p45-aggregate-sensitivity-fs-tem28-window-aligned` で再集約した。**std/range は既定突合と同一**であった（手順の正本化と実測記録）。

## 5. 改訂

| 日付       | 内容                                         |
| ---------- | -------------------------------------------- |
| 2026-04-08 | §4 に実施結果・解釈メモを追記                |
| 2026-04-09 | 初版（§5.2 に基づく tem28 1 条件の事前登録） |
