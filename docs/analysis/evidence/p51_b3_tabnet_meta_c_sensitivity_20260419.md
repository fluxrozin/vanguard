# P5-1: b3 TabNet メタ `C` 感度（1.0 / 0.5 / 0.1）並び・脚切除メモ

**関連**: 実装・成果物一覧・**次の一手（b2→b1）**は [`docs/guide/diverse-ensemble-diagnostics.md`](../../guide/diverse-ensemble-diagnostics.md)。Phase B 索引は [`p51_phase_b_run_order_and_toml_index_20260419.md`](p51_phase_b_run_order_and_toml_index_20260419.md)。トラック記述は [`future-work-track.md`](../../spec/future-work-track.md) §8.3。

実施日: **2026-04-19**。同一スパイン・同一 `[strategy]`／`[period]`（評価行は Walk-Forward の `predictions.csv` と一致）。

---

## 1. `meta_c = 0.1` ラン確認（完了済み）

成果物フォルダ:

`artifacts/backtest/diverse_b3_ridge_et_mlp_tabnet_meta_c_0p1/20260419-110159/`

確認したファイル:

| 種別                    | パス                                                                                              |
| ----------------------- | ------------------------------------------------------------------------------------------------- |
| メタ係数（折平均）      | `diverse_meta_coef_mean.json`                                                                     |
| （同上・`run_meta` 内） | `run_meta.json` の `diverse_meta_coef_mean`                                                       |
| Inner OOF 脚間相関      | `diverse_inner_oof_leg_correlation_pearson.csv`, `diverse_inner_oof_leg_correlation_spearman.csv` |

---

## 2. `meta_c = 0.5` 実行（今回完走）

コマンド:

```bash
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/diverse_ensemble/experiments/diverse_b3_tabnet_meta_c_0p5.toml \
  --output-root artifacts/backtest
```

成果物:

`artifacts/backtest/diverse_b3_ridge_et_mlp_tabnet_meta_c_0p5/20260419-134439/`

同様に `diverse_meta_coef_mean.json` と相関 CSV が出力されていることを確認済み。

---

## 3. `ensemble_diverse_meta_c` 別: `mean_logloss_calibrated` とメタ係数（TabNet）

`mean_logloss_calibrated` は各ランの `fold_summary.csv` の **`logloss_calibrated` の単純平均**（15 折）。

| meta_c  | ラン（タイムスタンプ付きフォルダ）                                     | mean_logloss_calibrated | `tabnet` 係数（折平均）※ |
| ------- | ---------------------------------------------------------------------- | ----------------------- | ------------------------ |
| **1.0** | `diverse_b3_ridge_et_mlp_tabnet/20260419-144623`（現行コードで再実行） | **0.214128**            | **-0.944**               |
| **0.5** | `diverse_b3_ridge_et_mlp_tabnet_meta_c_0p5/20260419-134439`            | **0.214006**            | **-0.800**               |
| **0.1** | `diverse_b3_ridge_et_mlp_tabnet_meta_c_0p1/20260419-110159`            | **0.214227**            | **-0.047**               |

※ `diverse_meta_coef_mean.json` の `meta_coef_mean_by_layer.tabnet` と整合。

解釈のメモ:

- いずれも **平均校正 logloss はほぼ同一**（メタ `C` は合成後の較正前脚 loglossより主にメタ係数・合成確率に効く）。
- TabNet 脚のメタ係数は **`C` を小さくするほどゼロに近づく**（強い正則化で TabNet 寄与が抑えられる）。

---

## 4. 第 2 段: ROI（`report.md` Summary と同順）

同一戦略格子（`win` / EV `0.30` / slippage `3%`）での **best シナリオ**（`report.md` の `- best_*` と一致）。

| meta_c  | best_roi | best_n_bets | best_selection_score | decision |
| ------- | -------- | ----------- | -------------------- | -------- |
| **1.0** | 0.424    | 99          | 0.1816               | FAIL     |
| **0.5** | 0.473    | 82          | 0.1762               | FAIL     |
| **0.1** | 0.648    | 149         | 0.1980               | FAIL     |

並び（ROI 高い順）: **0.1 > 0.5 > 1.0**。いずれも採用ゲート未達だが、**このグリッド上ではメタを強く正則化した方が（スタック後の）ROI 指標は高く出ている**。

---

## 5. 脚の切除: TabNet だけ外す（ベース `diverse_d2_ridge_et_mlp.toml`）

**D2（ridge + et + mlp）と B3（+ tabnet）の差分**が、そのまま「TabNet 脚追加」のパッチになる。

```diff
--- diverse_d2_ridge_et_mlp.toml
+++ diverse_b3_ridge_et_mlp_tabnet.toml
@@ [run]
-name = "diverse_d2_ridge_et_mlp"
+name = "diverse_b3_ridge_et_mlp_tabnet"
@@ [model]
-ensemble_diverse_models = ["ridge", "extra_trees", "mlp"]
+ensemble_diverse_models = ["ridge", "extra_trees", "mlp", "tabnet"]
 lgbm_params = { ... }
+tabnet_params = { n_steps = 4, step_dim = 64, dropout = 0.1, batch_size = 512, max_epochs_inner = 24, max_epochs_outer = 40 }
```

TabNet を外す操作は **上記の逆**（`ensemble_diverse_models` から `tabnet` を削除し、`tabnet_params` 行を削除）。正本 B3 の `[run].name` は用途に合わせて維持または D2 系名に変更する。

---

## 6. 補足（正本 `meta_c=1.0` の再実行）

**2026-04-19** に `diverse_b3_ridge_et_mlp_tabnet.toml` を現行コードで再実行し、診断一式を揃えた。**正本の参照フォルダ**は `artifacts/backtest/diverse_b3_ridge_et_mlp_tabnet/20260419-144623/`（旧タイムスタンプ `20260419-084441` は診断未出力世代のため参照のみ）。

```bash
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/diverse_ensemble/diverse_b3_ridge_et_mlp_tabnet.toml \
  --output-root artifacts/backtest
```
