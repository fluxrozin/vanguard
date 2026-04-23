# P5-1 ワークストリーム B3: D2 スパインでの `ensemble_diverse_ridge_c` 感度

**状態**: **実走完了**（2026-04-21）。**注意**: 本書の **B3** は [`p51_p5_1_forward_plan_20260421.md`](p51_p5_1_forward_plan_20260421.md) §5.1 のワークストリーム ID である。**Phase B の TabNet 脚 `diverse_b3_ridge_et_mlp_tabnet.toml`**（T6-8/T6-9）とは無関係。

## 1. 仮説

Ridge 線形脚の **`LogisticRegression(C=ensemble_diverse_ridge_c)`** だけを動かし、**脚の周辺 logloss またはメタ合成後の加重 logloss・1×1 プロキシ**が動くかを見る（[`model.py`](../../../src/vanguard/analysis/model.py)）。**`C` が小さいほど Ridge 脚の L2 正則化が強い**（sklearn の慣例）。

## 2. ベースライン（D2）

| 項目                                                       | 値                                                                                                        |
| ---------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| TOML                                                       | [`diverse_d2_ridge_et_mlp.toml`](../../../configs/backtest/diverse_ensemble/diverse_d2_ridge_et_mlp.toml) |
| 正本 Run                                                   | `artifacts/backtest/diverse_d2_ridge_et_mlp/20260421-075047/`                                             |
| `ensemble_diverse_ridge_c`                                 | **1.0**                                                                                                   |
| 加重 `mean_logloss_calibrated`（`fold_summary`・`n_test`） | **0.213736**                                                                                              |
| 1×1 `best_roi` / `n_bets`                                  | **0.581** / **84**                                                                                        |

## 3. 実験設定（ベースから 1 段ずつ）

母型は D2 と同一。差分は `[run].name` と `ensemble_diverse_ridge_c` のみ。

| `ridge_c` | TOML                                                                                                              | `run_dir`                                                   |
| --------: | ----------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------- |
|       0.5 | [`p51_b3_d2_ridge_c_0p5.toml`](../../../configs/backtest/diverse_ensemble/experiments/p51_b3_d2_ridge_c_0p5.toml) | `artifacts/backtest/p51_b3_d2_ridge_c_0p5/20260421-170122/` |
|       2.0 | [`p51_b3_d2_ridge_c_2p0.toml`](../../../configs/backtest/diverse_ensemble/experiments/p51_b3_d2_ridge_c_2p0.toml) | `artifacts/backtest/p51_b3_d2_ridge_c_2p0/20260421-173524/` |

## 4. 結果

|     `ridge_c` | 加重 logloss |  Δ vs 1.0 | 1×1 `best_roi` / `n_bets` | `decision` |
| ------------: | -----------: | --------: | ------------------------- | ---------- |
| **1.0**（D2） |     0.213736 |         — | 0.581 / 84                | FAIL       |
|       **0.5** | **0.213737** | +0.000001 | **0.581** / **84**        | FAIL       |
|       **2.0** | **0.213737** | +0.000001 | **0.588** / **83**        | FAIL       |

- `ridge_c=0.5` は **加重 logloss・ROI・件数ともベースと同一**（丸め桁内）。
- `ridge_c=2.0` も **logloss は誤差レベル**で、ROI は B1-a（Ridge 除去）に近い微差に留まる。**受入には届かない**。

## 5. 結論

**ワークストリーム B3（D2 の `ridge_c` 0.5 / 2.0）を完了とする。** 本スパインでは Ridge 脚の `C` を動かしても **予測品質は実質不変**で、**採否に効く改善は見られない**。P5-1 の小さな格子（B1〜B3）はここまで揃ったため、前進計画 §5.2 のとおり **b4 は事前ゲート付きの任意**、主軸は **§4 ワークストリーム A** に戻るのが妥当。

## 6. 再現コマンド

```bash
uv run python -m vanguard.analysis.profitability_runner --config \
  configs/backtest/diverse_ensemble/experiments/p51_b3_d2_ridge_c_0p5.toml

uv run python -m vanguard.analysis.profitability_runner --config \
  configs/backtest/diverse_ensemble/experiments/p51_b3_d2_ridge_c_2p0.toml
```

## 7. 改訂履歴

| 日付       | 内容                                 |
| ---------- | ------------------------------------ |
| 2026-04-21 | 初版（`ridge_c` 0.5/2.0 実走・結論） |
