# P5-1 Phase A — T6-1: GBDT 脚間の Walk-Forward 予測相関（スパイン A）

## 1. 目的

[`ensemble_leg_isolation_plan_20260419.md`](ensemble_leg_isolation_plan_20260419.md) のスパイン A で完走した **A0（LGBM のみ）** と **A2（LGBM + CatBoost + XGBoost）** の `predictions.csv` を、`race_id` × `horse_number` で整合させ、第 1 段の確率（キャリブ後 `pred_proba`・生 `pred_proba_raw`）の **Pearson / Spearman 相関**を算出する。GBDT 族を足しても予測がほぼ同一であること（多様性不足）を **数値で裏付ける**。

## 2. 入力（正本パス）

| レーン | Run ディレクトリ                                                                |
| ------ | ------------------------------------------------------------------------------- |
| A0     | `artifacts/backtest/leg_isolation_a0_lgbm_only/20260419-013850/`                |
| A1     | `artifacts/backtest/leg_isolation_a1_lgbm_cat/20260419-015146/`（任意・参照用） |
| A2     | `artifacts/backtest/leg_isolation_a2_lgbm_cat_xgb/20260419-022305/`             |

各 `predictions.csv` の行数は **129,523**（整合後も同一）。

## 3. 結果

### 3.1 Pearson 相関（確率値）

| 比較     | `pred_proba` | `pred_proba_raw` |
| -------- | -----------: | ---------------: |
| A0 vs A1 |     0.999902 |         0.999902 |
| A0 vs A2 |     0.999636 |         0.999636 |
| A1 vs A2 |     0.999661 |         0.999661 |

### 3.2 Spearman 相関（`pred_proba`）

| 比較     |        ρ |
| -------- | -------: |
| A0 vs A1 | 0.999895 |
| A0 vs A2 | 0.999777 |
| A1 vs A2 | 0.999750 |

## 4. 解釈

- **0.9996 台**は実務上「同一モデルに近い」レベルであり、[`future-work-track.md`](../../spec/future-work-track.md) §8.4 の「GBDT 族は帰納バイアスが同じで相関が極めて高い」という前提と整合する。
- T6-1 の **目安（脚間 OOF 相関 0.85 以下）**は本測定対象（ブレンド後の walk-forward テスト期間予測）では満たさない。**異種モデル（線形・バギング木・NN）を Layer 1 に足す動機**が強化される。

## 5. 再現コマンド

```bash
cd /path/to/vanguard
uv run python scripts/compute_gbdt_leg_prediction_correlation.py
```

（既定で上表と同一の Run パスを参照する。）

## 6. 改訂履歴

| 日付       | 内容                        |
| ---------- | --------------------------- |
| 2026-04-19 | 初版（T6-1 完了・数値転記） |
