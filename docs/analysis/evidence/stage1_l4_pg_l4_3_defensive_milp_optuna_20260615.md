# Stage1 L4 PG-L4-3 — 別券種 MILP 80 trial 本番探索 — 2026-06-15

## 要点（v1 正本 · `l4_defensive_milp_v1` · 完走）

- **v1 · 80 trial 完走**（4961 レース · scoring_mode=hard）
- **hard 三条件合格: 0/80** — ROI+通年を満たす解は **G-CORR 未達**（標準とほぼ同じ買い目）
- **G-CORR 合格: 33/80** · **G-ROI+G-YEAR: 9/80** · 三条件同時 **0**
- Optuna best **#69**: ROI **139%** · 2025 **141%** · PR **1.5%** · overlap **96%** · G-CORR ❌
- warm-start **#17**: ROI **84.8%** · 2025 **80.8%** · PR **11.5%** · **G-CORR ✅**
- **結論**: 直交化と黒字回収の同時達成不可 · **Tier C** · PG-7 #17 維持
- **本番 TOML 自動反映禁止**

## v1 実行結果

| 項目            | 値                                                     |
| --------------- | ------------------------------------------------------ |
| hard 合格       | **0 / 80**                                             |
| G-CORR 合格     | **33 / 80**                                            |
| G-ROI + G-YEAR  | **9 / 80**                                             |
| Optuna best     | **#69**（hard 未達 · overlap 96%）                     |
| best ROI / 2025 | **139% / 141%** · PR **1.5%**                          |
| warm-start #17  | ROI **84.8%** · 2025 **80.8%** · G-CORR ✅ · G-YEAR ❌ |

ログ: `run_20260615.log`

## v1 設計

| 項目   | 内容                                                          |
| ------ | ------------------------------------------------------------- |
| G-ROI  | 全窓回収 ≥ **100%**                                           |
| G-YEAR | 2025 通年 ≥ **100%**                                          |
| G-CORR | \|corr\| < **0.4** · 重複 < **40%**                           |
| 参戦帯 | **5–12%**（L4 参照 · 減点/ボーナス）                          |
| 探索   | PG-7 decouple ノブ（MILP base · wide policy · race gates 等） |
| 禁止   | 標準ワイド除外コピー · 標準 MILP 同時変更                     |

再現:

```bash
uv run task analysis:stage1-l4-defensive-milp-optuna -- --trials 80 --max-races 0 --scoring-mode hard
```

ログ: `run_20260615.log`  
JSON: `artifacts/monitoring/stage1_l4_defensive_milp_redesign/stage1_l4_defensive_milp_optuna.json`

## ベースライン（PG-7 #17 · FPA009）

| 指標              | 値                                      |
| ----------------- | --------------------------------------- |
| FPA009 2025 通年  | **77.0%**                               |
| PG-7 #17 全窓 ROI | **84.8%**                               |
| PG-7 #17 G-CORR   | ✅（corr **0.028** · overlap **2.1%**） |
