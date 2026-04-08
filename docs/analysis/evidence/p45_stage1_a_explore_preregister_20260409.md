# P4-5: A ベース設定探索の事前登録（EV 閾値グリッド）

`p45_t5_acceptance_criteria.md` §5.2 の精神に従い、**結果を見る前**に試行内容を固定する。本ファイルは雛形 `p45_stage1_a_explore_preregister_template.md` から派生した**実行登録**である。

**ベースライン A**: `configs/backtest/unified_opt_best_t67_fsd21.toml` — `ev_thresholds = [0.30, 0.32, 0.34, 0.36, 0.38, 0.40]`。

---

## 1. 登録メタ情報

| 項目         | 内容                                                                                    |
| ------------ | --------------------------------------------------------------------------------------- |
| 登録日       | 2026-04-09                                                                              |
| 目的（1 行） | EV 閾値グリッドを **同一幅で上方シフト**し、件数と確定合成のトレードオフを A と比較する |
| 試行の上限   | **2 本**（E1・E2）。追加シフトは **別紙で事前登録**してから実行する                     |

---

## 2. 固定する条件（ベース A と同一にするもの）

| 項目                              | 内容                                                                                                   |
| --------------------------------- | ------------------------------------------------------------------------------------------------------ |
| `[period]`                        | `train_start` / `train_end` / `test_start` / `test_end` — **A と同一**                                 |
| `[model]` / `[run]`（特徴・seed） | **A と同一**（`include_expanded=true` 等は変えない）                                                   |
| `[strategy]`（EV 以外）           | `odds_slippage_rates`・`min_odds` / `max_odds`・`max_bets_per_race` — **A と同一**                     |
| 確定オッズ突合                    | `artifacts/confirmed_odds/full_confirmed_odds_t67_run_20260407_test_end_20260405.csv`（T5 と同じ正本） |

---

## 3. 変更する軸

- **`[strategy].ev_thresholds` のみ**: 要素数 **6** を維持し、セル A の各要素に **+0.02**（E1）または **+0.04**（E2）する。

---

## 4. Run 一覧（事前登録）

| ID  | `[run].name`                                 | 設定ファイル                                                       | `ev_thresholds`（変更後）                                           |
| --- | -------------------------------------------- | ------------------------------------------------------------------ | ------------------------------------------------------------------- |
| A0  | `unified_opt_best_t67_fsd21`                 | `configs/backtest/unified_opt_best_t67_fsd21.toml`                 | [0.30, …, 0.40]（比較用・再実行しない場合は既存成果物を §5 に記す） |
| E1  | `unified_opt_best_t67_fsd21_explore_ev_p002` | `configs/backtest/unified_opt_best_t67_fsd21_explore_ev_p002.toml` | [0.32, 0.34, 0.36, 0.38, 0.40, 0.42]                                |
| E2  | `unified_opt_best_t67_fsd21_explore_ev_p004` | `configs/backtest/unified_opt_best_t67_fsd21_explore_ev_p004.toml` | [0.34, 0.36, 0.38, 0.40, 0.42, 0.44]                                |

---

## 5. 実行コマンド

```bash
# E1（DB 要・長時間）
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/unified_opt_best_t67_fsd21_explore_ev_p002.toml \
  --output-root artifacts/backtest

# E2
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/unified_opt_best_t67_fsd21_explore_ev_p004.toml \
  --output-root artifacts/backtest
```

完了後、各 run の `artifacts/backtest/<run.name>/<timestamp>/` を §6 の表に転記する。

---

## 6. 集約・比較（完了後に記入）

既定の 8 本 CSV を上書きしないよう、**別出力**で探索行だけを足して集約する例:

```bash
uv run python scripts/p45_collect_t5_decision_metrics.py \
  --extra-stage1-run-names "unified_opt_best_t67_fsd21_explore_ev_p002,unified_opt_best_t67_fsd21_explore_ev_p004" \
  --output-stage1-csv artifacts/p45_runs/t5_stage1_confirmed_roi_summary_explore_A_ev_20260409.csv \
  --output-meta-csv artifacts/p45_runs/t5_meta_roi_summary_explore_A_ev_20260409.csv
```

**解釈**: `return_multiple_confirmed_div7_synth` と `n_bets` を **A0（既存 `p45_t5_metrics_20260408.md` §3 の A 行）**と比較する。単一指標のみで採用確定しない（`feature-selection-protocol.md` §3.1）。

### 6.1 結果メモ（2026-04-08〜09 実行）

集約 CSV: `artifacts/p45_runs/t5_stage1_confirmed_roi_summary_explore_A_ev_20260409.csv`（上記コマンド済み）。

| 比較項目                               | A0（ベース）                                                    | E1（+0.02）                                                                     | E2（+0.04）                                                                     |
| -------------------------------------- | --------------------------------------------------------------- | ------------------------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| 成果物パス                             | `artifacts/backtest/unified_opt_best_t67_fsd21/20260407-194420` | `artifacts/backtest/unified_opt_best_t67_fsd21_explore_ev_p002/20260408-234135` | `artifacts/backtest/unified_opt_best_t67_fsd21_explore_ev_p004/20260408-235726` |
| `best_ev_threshold`（best 行）         | 0.38                                                            | 0.42                                                                            | 0.44                                                                            |
| `n_bets`                               | 173                                                             | 91                                                                              | 80                                                                              |
| `return_multiple_confirmed_div7_synth` | 1.154                                                           | 1.224                                                                           | 1.392                                                                           |
| `run_meta`                             | PASS（`p45_stage1_grid_results_20260408.md` §1）                | **FAIL**（件数不足: 91 < 150）                                                  | **FAIL**（件数不足: 80 < 150）                                                  |
| ISO 週 `n_bets` 合計・中央値           | min/p10/median いずれも 1.0 / 1.0 / **3.0**（CSV 列）           | 1.0 / 1.0 / **2.0**                                                             | 1.0 / 1.0 / **2.0**                                                             |

### 6.2 解釈（採用判断の材料）

- **確定合成**は E1・E2 とも **A0 より高い**（期待どおり、選別が厳しくなった分）。**E2** が最大（約 **1.39**）。
- 一方 **`n_bets` は 173 → 91 → 80** と減少し、いずれも **`[acceptance].min_bets=150` を下回る**ため `run_meta` は **FAIL**。B セル（101 件）と同様、**自動採用ゲート**とは別物として解釈する（`p45_t5_task_queue_20260409.md` §1.5 の精神）。
- **採用に向けた整理**: **本番の運用厚みを優先**するなら **A0（セル A 純粋）を第一候補のまま**とし、E1/E2 は **「EV 上方シフトで ROI は上がるが件数が薄い」**という対照実験結果として記録するのが妥当である。**E2 の TOML を本番候補にする**場合は、件数・週次中央値 **2.0**・`run_meta` FAIL を **採用理由に明示**し、`min_bets` や戦略の扱いを **別途合意**する。

**採用 TOML を差し替える場合**: `p45_step4_adoption_checklist.md` §5.1 を **選んだ `[run].name` と TOML パス**に更新し、T5-6 で本番整合させる。

---

## 7. 改訂履歴

| 日付       | 内容                                                                                                |
| ---------- | --------------------------------------------------------------------------------------------------- |
| 2026-04-09 | E1/E2・TOML 2 本・集約コマンド例を登録                                                              |
| 2026-04-09 | E1/E2 バックテスト完了・`t5_stage1_confirmed_roi_summary_explore_A_ev_20260409.csv` 反映・§6.2 解釈 |
