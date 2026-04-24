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

## 8. Walk-Forward 検証（2026-04-24 追記）

### 8.1 分割設計

| 窓  | 学習期間     | テスト期間        | 学習行数 | テスト行数 |
| --- | ------------ | ----------------- | -------- | ---------- |
| WF1 | 〜2024-06-30 | 2024-07-01〜09-30 | 46,085   | 10,656     |
| WF2 | 〜2024-09-30 | 2024-10-01〜12-31 | 56,741   | 11,395     |
| WF3 | 〜2024-10-31 | 2025-01-01〜03-31 | 60,400   | 12,381     |

### 8.2 モデル性能（walk-forward）

| 窓  | log_loss | ROC-AUC |
| --- | -------- | ------- |
| WF1 | 0.2119   | 0.8364  |
| WF2 | 0.2054   | 0.8418  |
| WF3 | 0.1995   | 0.8402  |

ROC-AUC は **0.836〜0.842** で安定しており、ランダム分割（0.840）と遜色ない。**識別能力自体は時間依存していない**。

### 8.3 ROI（EV>0.3 + Decision フィルタ、walk-forward）

| 窓  | ルールのみ ROI | +Decision>=0.03 ROI | +Decision>=0.05 ROI | +Decision>=0.10 ROI |
| --- | -------------- | ------------------- | ------------------- | ------------------- |
| WF1 | 0.617          | 0.889               | 0.796               | 0.602               |
| WF2 | 0.656          | 0.562               | 0.700               | 0.723               |
| WF3 | 0.717          | 0.796               | 0.682               | 0.716               |

### 8.4 解釈

1. **ROI はすべて 1.0 未満**。ランダム分割での ROI 1.63（§5.2）は **時間的リークによる過大評価**であった
2. ROC-AUC は安定しているため、**馬の勝ちやすさの識別能力**は確かにある。しかし「勝つ確率が高い ≠ 賭けて儲かる」であり、**オッズとの見合いで利益を出す能力**（= ROI > 1）は現行の 7 列では不足している
3. ルールのみ（EV>0.3）も walk-forward では ROI 0.62〜0.72。Decision フィルタを掛けても改善しないか、むしろ悪化する窓がある
4. **結論**: 現行 Decision モデルを **本番の買い判定に組み込む根拠はまだない**。`simulate_window` への配線は残すが、`decision_score_threshold > 0` での運用は walk-forward ROI > 1.0 を確認してからとする

### 8.5 追試（2026-04-24 追加実験・オフラインスクリプト）

`predictions.csv` から直接 15 列（人気・曜日・場コード・キャリブ差等）を構成し、§8.1 と同じ 3 窓 walk-forward、ROI 連帰（21 日窓×21 fold）、複勝・複合ラベルを実施した。生データは次の JSON である。

| ファイル                                              | 内容                                    |
| ----------------------------------------------------- | --------------------------------------- |
| `artifacts/decision/walk_forward_v2_experiments.json` | 7 列 vs 15 列・単勝二値の窓別メトリクス |
| `artifacts/decision/walk_forward_regression_21d.json` | ROI 回帰・21 日窓の折毎集計             |
| `artifacts/decision/walk_forward_multi_label.json`    | 複勝・複合ラベルの窓別メトリクス        |

**要約**:

1. **15 列 + 単勝二値**: AUC は §8.2 と同等。walk-forward で ROI>1 は **WF2 の t=0.10 のみ 1.04**（128 ベット）で、再現性は乏しい
2. **ROI 連続値回帰**（LightGBMRegressor）: EV+回帰の集約 ROI は **0.29〜0.49** と分類より悪化
3. **21 日窓×21 fold**: ルール集約 ROI 0.635 に対し、Decision 併用は **0.28〜0.49** で改善なし
4. **複勝・複合ラベル**: AUC は **0.81 前後**に低下。ルール ROI も 1.0 未満のまま

### 8.6 実施方針（優先順位の確定）

1. **主軸は Layer1**（`execution-backlog.md` のメインエンジニアリング軸・`feature-selection-protocol.md` §6 の新仮説 ablation、`layer1_pure` 検証）に戻す。Decision は **本番 `decision_score_threshold > 0` を入れない**（`simulate_window` の引数は将来用に温存）
2. **Decision の次の着手条件**: Layer1 の `predictions` に **DB 由来の追加列**（馬場・コース・血統・騎手統計等）を **発走前契約で** 同梱できるようになったとき、または walk-forward で ROI>1 が再現可能な特徴セットが見つかったとき。着手前は [`meta_market_column_boundary_20260423.md`](meta_market_column_boundary_20260423.md) と §3 タイムトラベル表で合議する。**設計のたたき台**は [`layer1_predictions_db_columns_bundle_outline_20260424.md`](layer1_predictions_db_columns_bundle_outline_20260424.md) を参照する

## 9. 制約事項

1. **単勝のみ**: ラベルは単勝の `realized_profit_units` に基づく。連系券種の損益は未反映
2. **`simulate_window` 配線**: `decision_scores` / `decision_score_threshold` 引数を追加済みだが、walk-forward で ROI > 1.0 が確認されるまで `threshold > 0` での運用は保留
3. **推奨モデル**: walk-forward ROI が 1.0 未満のため、**本番投入は保留**。Shadow 観測用として `artifacts/decision/decision_lgbm_v1.pkl` を維持する

## 10. 成果物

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

## 11. 関連ドキュメント

- 主軸仕様: [`layer1-decision-layer-spec.md`](../../spec/layer1-decision-layer-spec.md)
- Decision データ契約: [`layer1_decision_data_contract_outline_20260423.md`](layer1_decision_data_contract_outline_20260423.md)
- Meta 市場列境界: [`meta_market_column_boundary_20260423.md`](meta_market_column_boundary_20260423.md)
- 特徴量運用: [`feature-selection-protocol.md`](../../spec/feature-selection-protocol.md)
- 実行バックログ: [`execution-backlog.md`](../../guide/execution-backlog.md)
