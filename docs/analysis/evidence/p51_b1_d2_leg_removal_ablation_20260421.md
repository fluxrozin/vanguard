# P5-1 B1: D2 の単脚切除（Ridge または ExtraTrees を 1 本だけ外す）

**状態**: **実走完了**（2026-04-21）。同一スパイン・D2 母型。

## 1. 仮説（1 行）

[`p51_p5_1_forward_plan_20260421.md`](p51_p5_1_forward_plan_20260421.md) のワークストリーム B・**B1** に従い、**高い脚間相関の D2 に対して「Tree 系か線形か」の一方を落とすとメタが安定し、`mean_logloss_calibrated` または賭けプロキシが動くか**を見る。

## 2. ベースライン（対照）

| Run（診断付き）                                                                                   | `mean_logloss_calibrated`（`n_test` 加重・`fold_summary.csv`） | 1×1 `best_roi` / `n_bets` |
| ------------------------------------------------------------------------------------------------- | -------------------------------------------------------------- | ------------------------- |
| D2（ridge + extra_trees + mlp）正本 `artifacts/backtest/diverse_d2_ridge_et_mlp/20260421-075047/` | **0.213736**                                                   | **0.581** / **84**        |

加重定義は §6 と同一。索引表の **0.213661**（[`p51_phase_b_run_order_and_toml_index_20260419.md`](p51_phase_b_run_order_and_toml_index_20260419.md) §5）は Walk-Forward ログの折平均表記で、本メモの数値とは定義がわずかに異なる。

## 3. 既にスパイン上にある「単脚除去」対照（索引）

D2 から **MLP のみ除去**した構成は **`diverse_d1_ridge_et.toml`**（ridge + extra_trees）。数値は [`p51_sequential_d2_c02_and_config_20260419.md`](p51_sequential_d2_c02_and_config_20260419.md) §2。

D2 から **Ridge と ExtraTrees を落として MLP のみ**はせず、**ExtraTrees のみ**は `diverse_d1_extra_trees_only.toml`（§3.1 同ファイル）。

## 4. 本メモで追加した設定（D2 の残り 2 パターン）

母型・期間・戦略格子は **`configs/backtest/diverse_ensemble/diverse_d2_ridge_et_mlp.toml`** と同一。`ensemble_diverse_models` のみ変更。

| ID   | 除去した脚 | `ensemble_diverse_models` | TOML                                                                                                                                                                    |
| ---- | ---------- | ------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| B1-a | Ridge      | `["extra_trees", "mlp"]`  | [`configs/backtest/diverse_ensemble/experiments/p51_b1_d2_extra_trees_mlp.toml`](../../../configs/backtest/diverse_ensemble/experiments/p51_b1_d2_extra_trees_mlp.toml) |
| B1-b | ExtraTrees | `["ridge", "mlp"]`        | [`configs/backtest/diverse_ensemble/experiments/p51_b1_d2_ridge_mlp.toml`](../../../configs/backtest/diverse_ensemble/experiments/p51_b1_d2_ridge_mlp.toml)             |

## 5. 再現コマンド

```bash
uv run python -m vanguard.analysis.profitability_runner --config \
  configs/backtest/diverse_ensemble/experiments/p51_b1_d2_extra_trees_mlp.toml

uv run python -m vanguard.analysis.profitability_runner --config \
  configs/backtest/diverse_ensemble/experiments/p51_b1_d2_ridge_mlp.toml
```

成果物の読み方・差分の見る順は [`diverse-ensemble-diagnostics.md`](../../guide/diverse-ensemble-diagnostics.md) §4〜§6。

## 6. 実走結果

`mean_logloss_calibrated` は各 Run の `fold_summary.csv` の **`logloss_calibrated` を `n_test` で加重平均**した値（Walk-Forward ログの折平均と一致）。

| 設定 | `run_dir`                                                       | `mean_logloss_calibrated` | Δ vs D2（§2 加重） | 1×1 `best_roi` / `n_bets` | `decision` |
| ---- | --------------------------------------------------------------- | ------------------------- | ------------------ | ------------------------- | ---------- |
| B1-a | `artifacts/backtest/p51_b1_d2_extra_trees_mlp/20260421-111650/` | **0.213769**              | +0.00003           | **0.588** / **83**        | FAIL       |
| B1-b | `artifacts/backtest/p51_b1_d2_ridge_mlp/20260421-114229/`       | **0.214417**              | +0.00068           | **0.675** / **139**       | FAIL       |

- B1-a の `run_meta.json` 理由: ROI 不足・3% 劣化 ROI 不足・件数 83（`min_bets` 150 未満）。
- B1-b の `run_meta.json` 理由: ROI 不足・3% 劣化 ROI 不足・件数 139（`min_bets` 150 未満）。

## 7. 結論

1. **Ridge だけ外す（B1-a）**: logloss は D2（加重）と**ほぼ同一**（+3e-5）。ROI・件数も D2 と同帯（0.588 / 83 vs 0.581 / 84）。**仮説どおりの改善は見えない**。
2. **ExtraTrees だけ外す（B1-b）**: logloss は D2 より**わずかに悪化**（+0.00068）。ROI は D2 より高いが **いずれも受入ゲート未達**（件数も 150 未満）。
3. **ワークストリーム B1 は完了**とする。以後の P5-1 は前進計画どおり **仮説付きの小さな差分**または **b4 の事前ゲート付き**に限定し、本スパインでの単脚切除の追加列挙は優先しない。

## 8. 改訂履歴

| 日付       | 内容                                                       |
| ---------- | ---------------------------------------------------------- |
| 2026-04-21 | 初版（B1 TOML 追加・対照表・コマンド索引）                 |
| 2026-04-21 | 実走 2 本・加重 logloss・結論・B1 トラック完了として正本化 |
