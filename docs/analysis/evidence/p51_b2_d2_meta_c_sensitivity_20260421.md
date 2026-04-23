# P5-1 B2: D2 スパインでの `ensemble_diverse_meta_c` 感度（1.0 / 0.5 / 0.1）

**状態**: **実走完了**（2026-04-21）。同一母型・期間・戦略は [`diverse_d2_ridge_et_mlp.toml`](../../../configs/backtest/diverse_ensemble/diverse_d2_ridge_et_mlp.toml)。

## 1. 仮説とパラメータ意味

[`p51_p5_1_forward_plan_20260421.md`](p51_p5_1_forward_plan_20260421.md) の **B2** に従い、**Layer2 `LogisticRegression` の正則化強度だけを変えても運用プロキシ（1×1 ROI・件数）や logloss が改善するか**を見る。

実装では `ensemble_diverse_meta_c` が **`LogisticRegression(C=...)` にそのまま渡る**（[`model.py`](../../../src/vanguard/analysis/model.py) の `_fit_diverse_oof_stack_logistic` 経由）。**`C` が小さいほどメタの L2 正則化が強い**（sklearn の慣例）。

## 2. 対照（b3 との役割分担）

**TabNet 脚付き b3** についての `meta_c` 感度は既に [`p51_b3_tabnet_meta_c_sensitivity_20260419.md`](p51_b3_tabnet_meta_c_sensitivity_20260419.md) で完走済み（`future-work-track.md` §8 の T6-9）。本メモは **D2（ridge + extra_trees + mlp のみ）** で同じ 3 点 `1.0 / 0.5 / 0.1` のうち、**ベース 1.0 は正本 Run の数値を転記**し、**0.5 / 0.1 を新規実走**する。

## 3. 加重 `mean_logloss_calibrated` の定義

各 Run の `fold_summary.csv` の `logloss_calibrated` を **`n_test` で加重平均**（B1 証跡と同一）。

## 4. 結果表

| `ensemble_diverse_meta_c` | `run_dir`                                                     | 加重 logloss | Δ vs D2（`meta_c=1.0`・同加重） | 1×1 `best_roi` / `n_bets` | `decision` |
| ------------------------- | ------------------------------------------------------------- | ------------ | ------------------------------- | ------------------------- | ---------- |
| **1.0**（D2 正本）        | `artifacts/backtest/diverse_d2_ridge_et_mlp/20260421-075047/` | **0.213736** | —                               | **0.581** / **84**        | FAIL       |
| **0.5**                   | `artifacts/backtest/p51_b2_d2_meta_c_0p5/20260421-152042/`    | **0.21379**  | +0.00005                        | **0.610** / **81**        | FAIL       |
| **0.1**                   | `artifacts/backtest/p51_b2_d2_meta_c_0p1/20260421-162528/`    | **0.214129** | +0.00039                        | **0.732** / **88**        | FAIL       |

Walk-Forward ログの折平均 `mean_logloss_calibrated`（例: 0.5 Run で **0.2137**）は上表の加重値と小数桁でわずかに異なる。

## 5. 結論

1. **logloss**: `meta_c` を下げる（メタを強く正則化する）と **わずかに悪化**する方向（0.1 で +4e-4 台）。**予測品質の改善にはつながらない**。
2. **1×1 プロキシ**: `meta_c` を下げるほど ROI は **D2 より高い値に寄る**（0.732 まで）が、**いずれも受入ゲート未達**（ROI・件数 150 未満）。
3. **ワークストリーム B2 の「D2 スパイン」部分は完了**。b3 側の感度（T6-9）と合わせ、**メタ `C` だけを動かしても本スパインでは採用に届かない**と判断する。

## 6. 再現コマンド

```bash
uv run python -m vanguard.analysis.profitability_runner --config \
  configs/backtest/diverse_ensemble/experiments/p51_b2_d2_meta_c_0p5.toml

uv run python -m vanguard.analysis.profitability_runner --config \
  configs/backtest/diverse_ensemble/experiments/p51_b2_d2_meta_c_0p1.toml
```

## 7. 改訂履歴

| 日付       | 内容                                    |
| ---------- | --------------------------------------- |
| 2026-04-21 | 初版（D2 の meta_c 0.5/0.1 実走・結論） |
