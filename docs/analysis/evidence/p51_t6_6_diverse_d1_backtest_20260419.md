# P5-1 Phase A — T6-6: 異種スタック D1（Ridge + ExtraTrees）オフライン実走

## 1. 設定

| 項目     | 値                                                                                                          |
| -------- | ----------------------------------------------------------------------------------------------------------- |
| TOML     | `configs/backtest/diverse_ensemble/diverse_d1_ridge_et.toml`                                                |
| Layer 1  | LightGBM + `LogisticRegression`(L2, Ridge 相当) + `ExtraTreesClassifier`                                    |
| Layer 2  | inner 日付ブロック OOF → `LogisticRegression` メタ（`ensemble_diverse_stacking=true`）                      |
| 母型     | 脚切り分けスパイン A（`sc_only`）と同一 `[period]` / `[strategy]` 1×1（EV 0.30・スリッページ 3%・単勝のみ） |
| コマンド | `uv run python -m vanguard.analysis.profitability_runner --config <上記> --output-root artifacts/backtest`  |

## 2. 成果物（Run ディレクトリ）

`artifacts/backtest/diverse_d1_ridge_et/20260419-070441/`

- `predictions.csv`（129,523 行）
- `report.md` / `scenario_summary.csv` / `run_meta.json`

## 3. 主要指標

### 3.1 Stage1（Walk-Forward）

| 指標                      |  D1 本 Run |
| ------------------------- | ---------: |
| `mean_logloss_calibrated` | **0.2134** |
| `mean_logloss_raw`        |     0.2134 |
| `n_folds`                 |         15 |

比較（同一 `sc_only`・近似期間の脚切り分け A0・[`ensemble_leg_isolation_plan_20260419.md`](ensemble_leg_isolation_plan_20260419.md) §9）: A0 の `mean_logloss_cal` は **約 0.2056**。D1 は **logloss が悪化**（+約 0.008）。

### 3.2 戦略 1×1（単勝・EV 0.30・スリッページ 3%）

| 指標              | D1 本 Run |
| ----------------- | --------: |
| `best_roi`        | **0.586** |
| `roi_slippage_3%` |     0.586 |
| `best_n_bets`     |        43 |
| `best_sharpe`     |    −6.036 |
| `decision`        |  **FAIL** |

参照: A0 は ROI 1.007・n_bets 235（いずれもゲート未達だが、D1 は **ROI・件数ともに大幅悪化**）。

### 3.4 ゲート失敗理由（`report.md` 転記）

- ROI 不足（< 1.03）
- 3% 劣化時 ROI 不足（< 1.00）
- 件数不足（43 < 150）

## 4. 実装上の修正（初回実行時の障害）

第 1 回実行では、Ridge 脚の `LogisticRegression` が **特徴行列の NaN** で失敗した（LGBM は欠損を扱えるが線形系は不可）。

**対応**: `model._impute_missing_as_train_mean`（`SimpleImputer(strategy="mean")` を inner / outer の訓練行列で fit）で異種脚用行列を有限化してから Ridge / ET / MLP に渡す（`model.py`）。

## 5. 暫定所見（T6-7 草案）

- **同一特徴・同一戦略セル**でも、D1 の **確率品質（logloss）と運用プロキシ（ROI / 件数）が LGBM 単体（A0）より悪化**した。
- **Phase A の次アクション**: (a) メタ正則化・脚の線形縮小、(b) D2（MLP 追加）は計算コストが高いため **仮説が立つまで棚上げ**、(c) 特徴スケール・欠損処理のさらに厳密なパイプライン（`SimpleImputer` 等）の検討、のいずれかを合議してから再実走が妥当。

## 6. 改訂履歴

| 日付       | 内容                                      |
| ---------- | ----------------------------------------- |
| 2026-04-19 | 初版（D1 完走・数値・NaN 対応メモ・所見） |
