# Decision 層 Shadow 評価結果（2026-04-24）

## 1. 目的

[`layer1-decision-layer-spec.md`](../../spec/layer1-decision-layer-spec.md) **§1.1** の主軸に従い、Layer1 純粋レーンの `predictions.csv` から Decision 層（LightGBM）を学習・評価した。本書は **Shadow スコアリングの定量結果**と、`simulate_window` へのプリフィルタ配線の根拠を記録する。

## 2. 入力データ

| 項目         | 値                                                                                                             |
| ------------ | -------------------------------------------------------------------------------------------------------------- |
| predictions  | `layer1_pure_lane_reference_full_dataset_r1_fullperiod_full_ds_20260423` (80,517 行)                           |
| Decision CSV | `artifacts/decision/decision_v1_layer1_pure_r1.csv`（DB なし）/ `decision_v1_layer1_pure_r1_t6.csv`（t6 結合） |
| 分割         | `group_race_id`（race_id 単位ホールドアウト 75:25）                                                            |
| 学習対象     | `realized_profit_units > 0`（単勝 100 円ベースで黒字か否かの二値分類）                                         |

## 3. 特徴量（7 列）

すべて **発走前に観測可能**（`layer1-decision-layer-spec.md` §3 タイムトラベル表に抵触しない）。

| 列名                      | 由来                                           |
| ------------------------- | ---------------------------------------------- |
| `layer1_p_win`            | Layer1 の `pred_proba`（キャリブ済み）         |
| `odds_pre_race`           | `predictions.csv` の `odds` または t6 スナップ |
| `minutes_before_snapshot` | t6 結合時のみ値あり（DB なし時は 0）           |
| `implied_prob_pre_race`   | `1 / odds_pre_race`                            |
| `confidence_gap`          | `layer1_p_win - implied_prob_pre_race`         |
| `expected_value`          | `layer1_p_win * odds_pre_race - 1`             |
| `n_runners`               | レース内出走頭数                               |

## 4. モデル性能

| 構成                     | log_loss | ROC-AUC |
| ------------------------ | -------- | ------- |
| ロジスティック回帰 3 列  | 0.215    | 0.829   |
| ロジスティック回帰 7 列  | 0.204    | 0.842   |
| LightGBM 7 列（DB なし） | 0.204    | 0.840   |
| LightGBM 7 列（t6 結合） | 0.204    | 0.840   |

## 5. Shadow 比較（EV>0.3 ルール vs Decision フィルタ）

### 5.1 4 象限分析（threshold=0.5）

| 象限                         | n_races | n_bets | profit (JPY) | ROI   |
| ---------------------------- | ------- | ------ | ------------ | ----- |
| 両方 BET                     | 550     | 3,727  | -200,770     | 0.461 |
| 両方 NO_BET                  | 17      | 0      | 0            | —     |
| ルール BET / Decision NO_BET | 5,330   | 35,445 | -1,236,700   | 0.651 |
| ルール NO_BET / Decision BET | 5       | 0      | 0            | —     |

### 5.2 閾値チューニング（EV>0.3 + Decision フィルタ）

| threshold         | n_bets    | hit_rate  | profit (JPY) | ROI       |
| ----------------- | --------- | --------- | ------------ | --------- |
| なし（全 39,172） | 39,172    | 0.018     | -1,437,470   | 0.633     |
| 0.01              | 18,183    | 0.037     | +226,780     | 1.125     |
| **0.03**          | **7,256** | **0.072** | **+454,580** | **1.627** |
| 0.05              | 3,215     | 0.107     | +337,640     | 2.050     |
| 0.10              | 731       | 0.178     | +197,730     | 3.705     |
| 0.15              | 227       | 0.286     | +126,970     | 6.593     |
| 0.25              | 85        | 0.388     | +90,150      | 11.606    |

### 5.3 Decision 単独（EV 閾値なし）

| threshold   | n_bets | profit (JPY) | ROI   |
| ----------- | ------ | ------------ | ----- |
| 全馬 80,517 | 80,517 | -2,273,150   | 0.718 |
| 0.25        | 6,018  | +18,480      | 1.031 |
| 0.30        | 3,302  | +26,370      | 1.080 |
| 0.40        | 1,463  | +16,160      | 1.111 |

## 6. DB 結合（t6 スナップ）との比較

t6 スナップ結合率は **15.4%**（12,381 / 80,517 行）。残りは `predictions.csv` の `odds` にフォールバック。

| threshold | DB なし ROI | DB あり ROI |
| --------- | ----------- | ----------- |
| 0.03      | **1.63**    | 1.42        |
| 0.05      | **2.05**    | 1.71        |
| 0.10      | **3.71**    | 2.55        |

**結論**: 現行データでは DB なしモデルが優位。t6 結合率が低いことが主因と推定される。

## 7. 特徴量重要度（gain、DB なしモデル）

| 特徴量                    | gain   |
| ------------------------- | ------ |
| `odds_pre_race`           | 46,316 |
| `implied_prob_pre_race`   | 29,025 |
| `confidence_gap`          | 2,112  |
| `expected_value`          | 2,167  |
| `layer1_p_win`            | 2,008  |
| `n_runners`               | 1,478  |
| `minutes_before_snapshot` | 0      |

## 8. 制約と次の検証事項

1. **walk-forward 未実施**: 現在の評価は `GroupShuffleSplit`（race_id 単位ランダム分割）であり、時間的リークの可能性がある。**期間ベースの分割**（例: 2023-07〜2024-10 学習 → 2025-01〜03 評価）で再検証が必要である
2. **単勝のみ**: ラベルは単勝の `realized_profit_units` に基づく。連系券種（ワイド・馬連等）の損益は未反映
3. **`simulate_window` 配線**: `decision_scores` / `decision_score_threshold` 引数を追加済みだが、`run_weekly_pipeline` からの実呼び出しは未実装（walk-forward 結果を待つ）
4. **推奨モデル**: `artifacts/decision/decision_lgbm_v1.pkl`（DB なし、603KB）

## 9. 成果物

| ファイル                                       | 内容                                           |
| ---------------------------------------------- | ---------------------------------------------- |
| `src/vanguard/analysis/decision_contract.py`   | 行スキーマ定数（7 列 + ラベル 2 列）           |
| `src/vanguard/analysis/decision_dataset.py`    | predictions → Decision CSV 変換                |
| `src/vanguard/analysis/decision_train.py`      | LightGBM 学習 + pickle 保存                    |
| `src/vanguard/analysis/decision_scorer.py`     | Shadow スコアリング・比較集計                  |
| `src/vanguard/analysis/portfolio_simulator.py` | `simulate_window` に Decision プリフィルタ追加 |
| `scripts/train_decision_lgbm.py`               | LightGBM CLI                                   |
| `artifacts/decision/decision_lgbm_v1.pkl`      | 推奨モデル（DB なし）                          |
| `artifacts/decision/decision_lgbm_v1_t6.pkl`   | t6 結合モデル（比較用）                        |

## 10. 関連ドキュメント

- 主軸仕様: [`layer1-decision-layer-spec.md`](../../spec/layer1-decision-layer-spec.md)
- Decision データ契約: [`layer1_decision_data_contract_outline_20260423.md`](layer1_decision_data_contract_outline_20260423.md)
- Meta 市場列境界: [`meta_market_column_boundary_20260423.md`](meta_market_column_boundary_20260423.md)
- 特徴量運用: [`feature-selection-protocol.md`](../../spec/feature-selection-protocol.md)
- 実行バックログ: [`execution-backlog.md`](../../guide/execution-backlog.md)
