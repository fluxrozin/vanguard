# P4-5: 確定オッズ突合 CSV と test_end（感度集約の揃え方）

## 1. 問題の整理

`p45_aggregate_sensitivity_metrics.py` は `--confirmed-odds-csv` で div7 確定オッズを読み、`bets_detail` と `(race_id, horse_number)` で突合して `return_multiple_confirmed_div7_synth` を計算する。

- **既定**の正本は `artifacts/confirmed_odds/full_confirmed_odds_t67_run_20260407_test_end_20260405.csv`（ベース Stage1 の `predictions.csv` に対し `export-confirmed-odds-for-predictions --strict` で生成）。
- **`test_end` だけを短縮した FS**（例: tem28）では学習・WF は変わるが、**突合 CSV を変えない**と、BET 集合と DB オッズの組み合わせがベース窓と同型になり、**集計上の std/range が一致**しうる（`p45_t5_fs_preregister_tem28_20260409.md` §4）。

## 2. 窓に揃えた突合を行う手順（正本）

1. **参照 run を 1 本決める**（例: 別窓 FS の `seed42` 最新タイムスタンプ）。
2. その run の `predictions.csv` を `--predictions-path` に指定し、`analysis:export-confirmed-odds-for-predictions --strict` で CSV を出力する。
3. `p45_aggregate_sensitivity_metrics.py` に **`--confirmed-odds-csv`** でそのパスを渡し、対象感度 run のみを `--run-name-substring` で絞って集約する。

### 2.1 例（tem28・参照 seed42・2026-04-08 実施）

```bash
# 1) 突合 CSV（predictions キー 124759 行・strict で missing_keys=0）
uv run task analysis:export-confirmed-odds-for-predictions -- \
  --predictions-path artifacts/backtest/unified_opt_best_t67_fsd21_p45sens_fs_tem28_seed42/20260408-210343/predictions.csv \
  --output-path artifacts/confirmed_odds/full_confirmed_odds_p45_fs_tem28_ref_seed42_20260408.csv \
  --strict

# 2) 窓揃え再集約（tem28 の 12 本のみ）
uv run task analysis:p45-aggregate-sensitivity-fs-tem28-window-aligned
```

- 出力: `artifacts/p45_runs/p45_baseline_sensitivity_fs_tem28_window_aligned_summary.csv`
- **2026-04-08 実測**: 本再集約の **std / range は**、既定 CSV による `p45_baseline_sensitivity_fs_tem28_summary.csv` **と同一**であった。参照 `predictions` のキー集合がベース正本と同型で、各 seed の BET がその集合に収まっているためと解釈する。

## 3. 注意（seed 間で BET 集合が大きくずれる場合）

参照 run 1 本の `predictions` だけで strict export すると、**他 seed の BET にキーが無い**行が出うる（左結合で欠損）。厳密に 12 本すべてをカバーするには、**複数 run の `bets_detail` または `predictions` から `(race_id, horse_number)` の和集合**を作ってから export する、といった手順を別途事前登録してから行う。

## 4. 改訂

| 日付       | 内容                          |
| ---------- | ----------------------------- |
| 2026-04-08 | 初版（§5.1 補足・tem28 実測） |
