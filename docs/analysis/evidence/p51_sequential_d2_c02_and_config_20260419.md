# P5-1 順次実施（2026-04-19）: D2・c02・設定・コード

## 1. コード変更（メタ正則化・欠損・脚縮小の入口）

| 項目           | 内容                                                                                                                          |
| -------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| **欠損**       | `_impute_missing_as_train_mean`: `SimpleImputer(strategy="mean")` を訓練行列で fit（旧手計算の列平均と同等だが sklearn 正本） |
| **メタ正則化** | `ModelConfig` / `run_walk_forward`: `ensemble_diverse_meta_c`（Layer2 `LogisticRegression` の `C`、既定 1.0）                 |
| **Ridge 脚**   | `ensemble_diverse_ridge_c`（Layer1 線形脚の `C`、既定 1.0）                                                                   |
| **脚縮小**     | TOML で `ensemble_diverse_models` を短くする（例: `["extra_trees"]` のみ → `diverse_d1_extra_trees_only.toml`）               |

## 2. D2（+MLP）実走

| 項目                      | 値                                                                                                             |
| ------------------------- | -------------------------------------------------------------------------------------------------------------- |
| 設定                      | `configs/backtest/diverse_ensemble/diverse_d2_ridge_et_mlp.toml`                                               |
| Run                       | `artifacts/backtest/diverse_d2_ridge_et_mlp/20260419-072840/`（2026-04-19・診断拡張前）                        |
| 診断付き正本（任意）      | `artifacts/backtest/diverse_d2_ridge_et_mlp/20260421-075047/`（脚別 logloss・inner OOF 相関・`pred_leg_*` 等） |
| `mean_logloss_calibrated` | **0.2137**（**0.213661** 折平均・再実行と整合）                                                                |
| 1×1 `best_roi` / `n_bets` | **0.581** / **84**                                                                                             |
| `decision`                | **FAIL**                                                                                                       |

**対照**: D1（Ridge+ET のみ・旧 Run）は logloss **0.2134**・ROI **0.586**。MLP 追加でも **logloss・ROI はおおむね同等で改善せず**。

## 3. c02 母型での異種 D1（メタ `C=0.5`）

| 項目                      | 値                                                                                                                                    |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| 設定                      | `configs/backtest/diverse_ensemble/diverse_c02_d1_ridge_et.toml`（`structured_comment_ablation = "custom"`・B0 と同一 keep_features） |
| Run                       | `artifacts/backtest/diverse_c02_d1_ridge_et/20260419-075753/`                                                                         |
| `mean_logloss_calibrated` | **0.2134**                                                                                                                            |
| 1×1 `best_roi` / `n_bets` | **0.881** / **32**                                                                                                                    |
| `decision`                | **FAIL**                                                                                                                              |

**対照（LGBM のみ）**: 脚切り B0 は `mean_logloss_cal` **~0.2057**・`best_roi` **1.135**・PASS（[`ensemble_leg_isolation_plan_20260419.md`](ensemble_leg_isolation_plan_20260419.md) §10）。異種スタック＋メタ強め（`meta_c=0.5`）でも **logloss は悪いまま**・ROI は **1.135 から大きく低下**。

## 4. 暫定結論

1. **D2**: MLP 脚を足しても **予測品質・戦略プロキシは D1 と同水準に留まる**（Phase B の NN 高度化に進む前に、Layer1 設計の見直しが妥当）。
2. **c02**: 本番列では LGBM 単体が既に強く、**異種スタックは有害に近い**（ROI 低下）。当面は **c02 主レーンを異種スタックで置き換えない**判断が妥当。
3. **脚のみ（ET）**: ~~未実走~~ **2026-04-19 実走済み**（下記 §3.1）。

### 3.1 脚縮小（LGBM + ExtraTrees のみ・Ridge なし）

| 項目                      | 値                                                                   |
| ------------------------- | -------------------------------------------------------------------- |
| 設定                      | `configs/backtest/diverse_ensemble/diverse_d1_extra_trees_only.toml` |
| Run                       | `artifacts/backtest/diverse_d1_extra_trees_only/20260419-081356/`    |
| `mean_logloss_calibrated` | **0.2135**                                                           |
| 1×1 `best_roi` / `n_bets` | **0.357** / **46**                                                   |
| `decision`                | **FAIL**                                                             |

**対照**: 同一 sc_only 母型の D1（Ridge+ET）は logloss **0.2134**・ROI **0.586**・`n_bets` **84**（本書 §2 周辺・[`p51_t6_6_diverse_d1_backtest_20260419.md`](p51_t6_6_diverse_d1_backtest_20260419.md)）。ET のみでは **logloss はほぼ不変だが ROI・件数が大きく悪化**するため、現スパインでは **Ridge 脚は有害ではなく、スタックの校正・賭け方に効いている**可能性が高い（問題の本質は「脚の有無」より **LGBM 単体基準での logloss ギャップとメタ設計**側）。

## 5. 改訂履歴

| 日付       | 内容                                     |
| ---------- | ---------------------------------------- |
| 2026-04-19 | 初版（D2・c02 数値・コード項目・対照表） |
| 2026-04-19 | §3.1 追加（ET-only 実走・対照・解釈）    |
