# P3-5 Step2 蒸留ベースライン実験（2026-03-31）

> 証跡区分: 研究トラック（P3-5 Step2）  
> 参照: `docs/analysis/evidence/p3-5-distillation-data-contract-20260331.md`

## 1. 目的

単一モデル（LGBM 回帰）で `pred_proba`（教師）を近似し、蒸留の実行可能性と保存形式を確認すること。

## 2. 実行コマンド

```bash
uv run python scripts/run_p3_5_distillation_baseline.py
```

## 3. 入力と設定

1. 入力データセット:
   - `artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds.csv`
2. 教師信号:
   - `pred_proba`
3. 分割:
   - `race_date` 末尾 20% を test、残りを train
4. モデル:
   - `lightgbm.LGBMRegressor`

## 4. 成果物

出力先:

- `artifacts/models/p3_5_distill_baseline/20260331-101110/`

主要ファイル:

1. `distill_lgbm.joblib`
2. `feature_columns.json`
3. `metrics.json`
4. `test_predictions.csv`

## 5. 結果（metrics.json）

1. `n_rows_train=103231`
2. `n_rows_test=24565`
3. `n_features=34`
4. `mae=0.025316`
5. `rmse=0.083204`
6. `r2=0.250993`
7. `top1_match_rate=0.976518`

## 6. 暫定判定

1. Step2 の目的（単一モデル学習、保存、推論再現用成果物生成）は達成である。
2. ただし本実験は「教師近似のベースライン」であり、運用採否の最終判定ではない。
3. `P3-5 Step3` で `roi_proxy_corrected` / `n_bets` / 下位分位 / `max_drawdown` の現行レーン比較を実施すること。
